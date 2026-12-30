using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Chat
{
    /// <summary>
    /// Relay del chat del metaverso. Escucha WebSocket en todas las interfaces para
    /// que el anfitrión pueda atender tanto al túnel público como a la LAN.
    /// El servidor implementa el handshake y las tramas básicas de RFC 6455 para no
    /// depender de HttpListener (que exigiría reservar la URL con permisos de admin).
    /// </summary>
    public sealed class ChatRelayServer : IDisposable
    {
        private const string WsGuid = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";
        private const int MaxCabeceraHttp = 16 * 1024;

        private readonly object _gate = new();
        private readonly List<Cliente> _clientes = new();
        private TcpListener? _listener;
        private CancellationTokenSource? _cts;
        private int _siguienteId = 1;
        private bool _disposed;

        public int Port { get; private set; }
        public bool IsRunning { get { lock (_gate) return _listener != null; } }
        public int ClientCount { get { lock (_gate) return _clientes.Count; } }

        public event Action<string>? Log;

        public bool Start(int puertoPreferido = -1, int intentos = -1)
        {
            if (puertoPreferido <= 0) puertoPreferido = Visor3D.RedP2P.ConfigRed.PuertoChatInstancia;
            if (intentos <= 0) intentos = Visor3D.RedP2P.ConfigRed.RangoChat;
            lock (_gate)
            {
                if (_disposed || _listener != null) return _listener != null;

                for (int p = puertoPreferido; p < puertoPreferido + intentos; p++)
                {
                    try
                    {
                        var listener = new TcpListener(IPAddress.Any, p);
                        listener.Start(32);
                        _listener = listener;
                        Port = p;
                        _cts = new CancellationTokenSource();
                        _ = Task.Run(() => BucleAceptacionAsync(listener, _cts.Token));
                        Log?.Invoke($"Chat: relay escuchando en 0.0.0.0:{p}");
                        return true;
                    }
                    catch (SocketException) { /* intencional: puerto ocupado; se prueba el siguiente */ }
                }

                Log?.Invoke("Chat: no se pudo abrir ningún puerto para el relay (8920-8929).");
                return false;
            }
        }

        public void Stop()
        {
            CancellationTokenSource? cts;
            TcpListener? listener;
            Cliente[] clientes;
            lock (_gate)
            {
                cts = _cts;
                listener = _listener;
                clientes = _clientes.ToArray();
                _clientes.Clear();
                _cts = null;
                _listener = null;
            }

            try { cts?.Cancel(); } catch { /* intencional: cancelación best-effort del token */ }
            try { listener?.Stop(); } catch { /* intencional: parada best-effort del listener */ }
            foreach (var c in clientes)
            {
                try { c.Tcp.Close(); } catch { /* intencional: cierre defensivo del socket del cliente */ }
            }
            cts?.Dispose();
        }

        private async Task BucleAceptacionAsync(TcpListener listener, CancellationToken ct)
        {
            while (!ct.IsCancellationRequested)
            {
                TcpClient tcp;
                try { tcp = await listener.AcceptTcpClientAsync(ct); }
                catch (OperationCanceledException) { break; }
                catch (ObjectDisposedException) { break; }
                catch (SocketException) { break; }
                catch { continue; }

                _ = Task.Run(() => AtenderClienteAsync(tcp, ct), ct);
            }
        }

        private async Task AtenderClienteAsync(TcpClient tcp, CancellationToken ct)
        {
            Cliente? cliente = null;
            try
            {
                tcp.NoDelay = true;
                using (tcp)
                using (var stream = tcp.GetStream())
                {
                    string? cabecera = await LeerCabeceraHttpAsync(stream, ct);
                    if (cabecera == null) return;

                    lock (_gate)
                    {
                        if (_clientes.Count >= ChatProtocol.MaxClients)
                        {
                            _ = ResponderHttpAsync(stream, "503 Service Unavailable", ct);
                            return;
                        }
                    }

                    if (!Handshake(stream, cabecera, out string? error))
                    {
                        await ResponderHttpAsync(stream, error ?? "400 Bad Request", ct);
                        return;
                    }

                    lock (_gate)
                    {
                        cliente = new Cliente
                        {
                            Id = _siguienteId++,
                            Tcp = tcp,
                            Stream = stream
                        };
                        _clientes.Add(cliente);
                    }

                    await BucleClienteAsync(cliente, ct);
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[ChatRelay] Cliente: {ex.Message}");
            }
            finally
            {
                if (cliente != null)
                    await QuitarClienteAsync(cliente, ct);
            }
        }

        private async Task BucleClienteAsync(Cliente c, CancellationToken ct)
        {
            MemoryStream? fragmentado = null;
            int opcodeFragmentado = 0;

            while (!ct.IsCancellationRequested)
            {
                Marco? marco = await LeerMarcoAsync(c.Stream, ct);
                if (marco == null) return;

                switch (marco.Opcode)
                {
                    case 0x8: // close
                        await EnviarFrameAsync(c, 0x8, ReadOnlyMemory<byte>.Empty, ct);
                        return;

                    case 0x9: // ping
                        await EnviarFrameAsync(c, 0xA, marco.Payload, ct);
                        continue;

                    case 0xA: // pong
                        continue;

                    case 0x0: // continuación
                        if (fragmentado == null || opcodeFragmentado == 0) continue;
                        fragmentado.Write(marco.Payload, 0, marco.Payload.Length);
                        if (fragmentado.Length > ChatProtocol.MaxFrameBytes) return;
                        if (marco.Fin)
                        {
                            byte[] completo = fragmentado.ToArray();
                            int op = opcodeFragmentado;
                            fragmentado.Dispose();
                            fragmentado = null;
                            opcodeFragmentado = 0;
                            if (!await ProcesarMensajeAsync(c, op, completo, ct)) return;
                        }
                        continue;

                    case 0x1:
                    case 0x2:
                        if (!marco.Fin)
                        {
                            fragmentado?.Dispose();
                            fragmentado = new MemoryStream();
                            opcodeFragmentado = marco.Opcode;
                            fragmentado.Write(marco.Payload, 0, marco.Payload.Length);
                            if (fragmentado.Length > ChatProtocol.MaxFrameBytes) return;
                        }
                        else if (!await ProcesarMensajeAsync(c, marco.Opcode, marco.Payload, ct))
                        {
                            return;
                        }
                        continue;

                    default:
                        return;
                }
            }
        }

        private async Task<bool> ProcesarMensajeAsync(Cliente c, int opcode, byte[] payload, CancellationToken ct)
        {
            if (opcode == 0x1)
                return await ProcesarTextoAsync(c, payload, ct);

            if (opcode == 0x2)
                return await ProcesarBinarioAsync(c, payload, ct);

            return true;
        }

        private async Task<bool> ProcesarTextoAsync(Cliente c, byte[] payload, CancellationToken ct)
        {
            if (!Permitir(c, binario: false)) return true;

            JsonDocument doc;
            try { doc = JsonDocument.Parse(payload); }
            catch { return true; }

            using (doc)
            {
                if (!doc.RootElement.TryGetProperty("t", out var tipoProp)) return true;
                string tipo = tipoProp.GetString() ?? "";

                if (tipo == "hello")
                {
                    if (!c.Anunciado)
                    {
                        string nombre = doc.RootElement.TryGetProperty("name", out var n)
                            ? ChatProtocol.CleanName(n.GetString())
                            : "Invitado";
                        string uid = ChatProtocol.CleanUid(
                            doc.RootElement.TryGetProperty("uid", out var u) ? u.GetString() : "");
                        if (uid.Length == 0) uid = ChatProtocol.BuildFallbackUid(nombre);

                        c.Name = nombre;
                        c.Uid = uid;
                        c.Anunciado = true;
                        await EnviarBienvenidaAsync(c, ct);
                        await DifundirAsync(
                            ChatProtocol.TextFrame(new { t = "join", id = c.Id, name = c.Name, uid = c.Uid }),
                            opcode: 0x1, excepto: c.Id, ct);
                        await DifundirSistemaAsync(
                            $"{c.Name} se ha unido al chat", c.Id, excepto: c.Id, ct);
                    }
                    return true;
                }

                if (tipo == "msg")
                {
                    if (!c.Anunciado)
                    {
                        c.Name = "Invitado";
                        c.Uid = ChatProtocol.BuildFallbackUid(c.Name);
                        c.Anunciado = true;
                        await EnviarBienvenidaAsync(c, ct);
                    }

                    string texto = doc.RootElement.TryGetProperty("text", out var t)
                        ? ChatProtocol.CleanText(t.GetString())
                        : "";
                    if (texto.Length == 0) return true;

                    var salida = new
                    {
                        t = "msg",
                        id = c.Id,
                        name = c.Name,
                        ts = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(),
                        text = texto
                    };
                    await DifundirAsync(ChatProtocol.TextFrame(salida), opcode: 0x1, excepto: null, ct);
                    return true;
                }

                if (tipo == "state")
                {
                    c.Audio = doc.RootElement.TryGetProperty("audio", out var a) && a.GetBoolean();
                    c.Video = doc.RootElement.TryGetProperty("video", out var v) && v.GetBoolean();
                    if (!c.Anunciado) return true;


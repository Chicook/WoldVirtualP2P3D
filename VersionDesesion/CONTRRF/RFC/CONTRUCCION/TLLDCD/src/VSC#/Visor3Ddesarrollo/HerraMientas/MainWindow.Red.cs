using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net.Http;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Threading;
using System.Threading.Tasks;
using System.Reflection;
using System.Management;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Effects;
using System.Windows.Media.Imaging;
using Microsoft.Win32;
using Visor3D.Chat;
using Visor3D.RedP2P;
using Visor3D.Seguridad;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;
using Visor3D.Update;

namespace Visor3D
{
    // ExtraÃ­do de MainWindow.xaml.cs (R-05): red P2P, portal WebNodo, tÃºneles
    // pÃºblicos, tokens de invitaciÃ³n, IPC de la DAO y validaciÃ³n de tÃºneles.
    // Movimiento mecÃ¡nico sin cambios de comportamiento.
    public partial class MainWindow : Window
    {










        /// <summary>
        /// InvitaciÃ³n vigente: la adoptada del anfitriÃ³n raÃ­z o, si este visor
        /// abre la sesiÃ³n, la que generÃ³ su propio WebNodo.
        /// </summary>
        private string TokenSesionP2P => !string.IsNullOrWhiteSpace(_tokenInvitacion)
            ? _tokenInvitacion
            : App.WebNodo.TokenInvitacion;





















        // â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
        // TÃšNEL PÃšBLICO EFÃMERO para WebNodo (cloudflared â†’ SSH reverso)
        // â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•

        private async Task EstablecerTunelEfimeroCoreAsync()
        {
            _ultimoErrorTunelPublico = "";
            var fallosProveedor = new ConcurrentDictionary<string, string>(StringComparer.OrdinalIgnoreCase);

            // Idempotente: si ya hay un tÃºnel activo con URL, no volver a levantarlo
            if (_tunnelProcess != null && !_tunnelProcess.HasExited && !string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl))
            {
                string pubUrl = App.WebNodo.PublicTunnelUrl;
                _urlPublica = pubUrl;
                _enlaceCompartible = EnlaceInvitacion(pubUrl);
                Dispatcher.Invoke(() =>
                {
                    TxtEstadoP2P.Text = "ðŸŒ TÃºnel pÃºblico activo";
                    GuardarP2PSessionConfig();
                    MostrarEnlacePublico(pubUrl);
                    BtnWebNodo.Content = "ðŸŒ WebNodo (Online)";
                    BtnWebNodo.ToolTip = $"WebNodo pÃºblico activo:\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                    BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                        System.Windows.Media.Color.FromRgb(6, 78, 59));
                    BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                        System.Windows.Media.Color.FromRgb(34, 197, 94));
                    try { Clipboard.SetText(pubUrl); } catch { }
                });
                EscribirResultadoValidacion(true, $"TÃºnel WebNodo activo: {pubUrl}");
                return;
            }

            try
            {
                // Barrido defensivo: si una ejecuciÃ³n anterior muriÃ³ sin limpiar (p. ej. el
                // usuario "finalizÃ³ la tarea" desde el Administrador de tareas), aquÃ­ matamos
                // el cloudflared/ssh huÃ©rfano antes de crear uno nuevo.
                TunnelProcessRegistry.BarrerHuerfano(TunelWebNodoSlot);

                // Asegurar que WebNodo estÃ¡ activo antes de levantar el tÃºnel
                if (!App.WebNodo.IsRunning)
                {
                    App.WebNodo.Start();
                }

                int webPort = App.WebNodo.ActivePort;
                string proveedorDeseado = Environment.GetEnvironmentVariable("WVP_TUNNEL_PROVIDER") ?? "";

                // OpciÃ³n 1: cloudflared (si no se forzÃ³ "ssh")
                string? cfExe = proveedorDeseado.Equals("ssh", StringComparison.OrdinalIgnoreCase)
                    ? null
                    : await BuscarODescargarCloudflaredAsync(CancellationToken.None);
                if (cfExe != null)
                {
                    System.Diagnostics.Debug.WriteLine($"[Tunel] Probando cloudflared en puerto {webPort}...");
                    var res = await TryRunProcessTunnelAsync(
                        cfExe,
                        $"tunnel --url http://127.0.0.1:{webPort} --http-host-header 127.0.0.1:{webPort} --no-autoupdate",
                        @"https://[\w\-]+\.trycloudflare\.com",
                        12000,
                        CancellationToken.None,
                        detalle => fallosProveedor["Cloudflare"] = detalle);
                    if (res != null && !string.IsNullOrEmpty(res.Url))
                    {
                        _tunnelProcess = res.Process;
                        TunnelProcessRegistry.Persistir(TunelWebNodoSlot, res.Process.Id);
                        string pubUrl = res.Url;
                        Dispatcher.Invoke(() =>
                        {
                            TxtEstadoP2P.Text = "ðŸŒ TÃºnel pÃºblico activo";
                            App.WebNodo.PublicTunnelUrl = pubUrl;
                            GuardarP2PSessionConfig(); // Refrescar config con la URL del tÃºnel
                            MostrarEnlacePublico(pubUrl);
                            BtnWebNodo.Content = "ðŸŒ WebNodo (Online)";
                            BtnWebNodo.ToolTip = $"WebNodo pÃºblico activo:\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                            BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(6, 78, 59));
                            BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(34, 197, 94));
                            try { Clipboard.SetText(pubUrl); } catch { }
                        });
                        EscribirResultadoValidacion(true, $"TÃºnel WebNodo activo: {pubUrl}");
                        return;
                    }
                }
                else
                {
                    fallosProveedor["Cloudflare"] = "No se pudo localizar o ejecutar cloudflared.exe.";
                }

                // OpciÃ³n 2: SSH reverso (serveo.net / localhost.run)
                string sshExe = @"C:\Windows\System32\OpenSSH\ssh.exe";
                if (!File.Exists(sshExe)) sshExe = "ssh";

                var candidates = new[]
                {
                    new { Name = "localhost.run", Args = $"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ConnectTimeout=15 -R 80:127.0.0.1:{webPort} nokey@localhost.run", Pat = @"https://[\w\-]+\.lhr\.life" },
                    new { Name = "serveo.net", Args = $"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ConnectTimeout=15 -R 80:127.0.0.1:{webPort} serveo.net", Pat = @"https://[\w\-]+\.serveo\.net" }
                };

                foreach (var c in candidates)
                {
                    System.Diagnostics.Debug.WriteLine($"[Tunel] Probando {c.Name} en puerto {webPort}...");
                    var res = await TryRunProcessTunnelAsync(
                        sshExe, c.Args, c.Pat, 23000, CancellationToken.None,
                        detalle => fallosProveedor[c.Name] = detalle);
                    if (res != null && !string.IsNullOrEmpty(res.Url))
                    {
                        _tunnelProcess = res.Process;
                        TunnelProcessRegistry.Persistir(TunelWebNodoSlot, res.Process.Id);
                        string pubUrl = res.Url;
                        Dispatcher.Invoke(() =>
                        {
                            TxtEstadoP2P.Text = $"ðŸŒ TÃºnel pÃºblico ({c.Name})";
                            App.WebNodo.PublicTunnelUrl = pubUrl;
                            GuardarP2PSessionConfig(); // Refrescar config con la URL del tÃºnel
                            MostrarEnlacePublico(pubUrl);
                            BtnWebNodo.Content = "ðŸŒ WebNodo (Online)";
                            BtnWebNodo.ToolTip = $"WebNodo pÃºblico ({c.Name}):\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                            BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(6, 78, 59));
                            BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(34, 197, 94));
                            try { Clipboard.SetText(pubUrl); } catch { }
                        });
                        EscribirResultadoValidacion(true, $"TÃºnel WebNodo activo: {pubUrl}");
                        return;
                    }
                }

                Dispatcher.Invoke(() =>
                {
                    string detalle = fallosProveedor.IsEmpty
                        ? "No se recibiÃ³ respuesta de cloudflared ni de los proveedores SSH."
                        : string.Join(" Â· ", fallosProveedor.Select(kv => $"{kv.Key}: {kv.Value}"));
                    _ultimoErrorTunelPublico = detalle;
                    TxtEstadoP2P.Text = $"ðŸ”´ TÃºnel no disponible: {detalle}";
                });
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                System.Diagnostics.Debug.WriteLine($"[Tunel] Error: {ex.Message}");
            }
        }


        private async Task ReiniciarConexionAsync()
        {
            if (_reiniciandoConexion) return;

            _reiniciandoConexion = true;
            BtnSecciones_ReiniciarConexion.IsEnabled = false;
            BtnSecciones_ReiniciarConexion.Content = "âŸ³ Reiniciandoâ€¦";
            TxtEstadoP2P.Text = "ðŸ”„ Reiniciando conexiÃ³n pÃºblicaâ€¦";
            VisorLog.Info("[Tunel/Cloudflare] Reinicio solicitado desde el menÃº Secciones.");

            try
            {
                Process? anterior = _tunnelProcess;
                if (anterior is { HasExited: false })
                {
                    try
                    {
                        anterior.Kill(entireProcessTree: true);
                        await anterior.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(3));
                    }
                    catch { }
                }

                DetenerTunelWebNodo();
                App.WebNodo.PublicTunnelUrl = null;
                _urlPublica = "";
                _enlaceCompartible = "";
                _ultimoErrorTunelPublico = "";
                if (string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                    _hostSesionUrl = "";

                // El indicador Â«Reconectando tÃºnelâ€¦Â» pertenece al tÃºnel P2P
                // (puerto 7890), mientras que el enlace WebNodo es otro proceso.
                // Reiniciar ambos evita que el botÃ³n solo renueve media conexiÃ³n.
                if (_p2pServicio != null)
                {
                    TxtEstadoP2P.Text = "ðŸ”„ Reiniciando tÃºnel P2P y WebNodoâ€¦";
                    await _p2pServicio.ReiniciarTunelAsync();
                }

                await EstablecerTunelEfimeroAsync();

                if (!string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl) &&
                    !string.IsNullOrWhiteSpace(_enlaceCompartible))
                {
                    bool copiado = CopiarAlPortapapeles(_enlaceCompartible);
                    TxtEstadoP2P.Text = copiado
                        ? "ðŸŒ ConexiÃ³n renovada Â· invitaciÃ³n copiada"
                        : "ðŸŒ ConexiÃ³n renovada";
                    BtnSecciones_ReiniciarConexion.ToolTip = copiado
                        ? "ConexiÃ³n renovada. El nuevo enlace de invitaciÃ³n estÃ¡ en el portapapeles."
                        : "ConexiÃ³n renovada. No se pudo copiar la invitaciÃ³n al portapapeles.";
                    VisorLog.Info("[Tunel/Cloudflare] ConexiÃ³n reiniciada correctamente.");
                }
                else if (!string.IsNullOrWhiteSpace(_ultimoErrorTunelPublico))
                {
                    TxtEstadoP2P.Text = $"ðŸ”´ No se pudo reiniciar: {_ultimoErrorTunelPublico}";
                    BtnSecciones_ReiniciarConexion.ToolTip = $"No se pudo renovar la conexiÃ³n: {_ultimoErrorTunelPublico}";
                    VisorLog.Warn($"[Tunel/Cloudflare] El reinicio no generÃ³ invitaciÃ³n: {_ultimoErrorTunelPublico}");
                }
                else
                {
                    TxtEstadoP2P.Text = "ðŸ”´ No se obtuvo una URL pÃºblica; revisa cloudflared y WebNodo.";
                    BtnSecciones_ReiniciarConexion.ToolTip = _ultimoErrorTunelPublico;
                    VisorLog.Warn("[Tunel/Cloudflare] Reinicio completado sin URL pÃºblica ni detalle del proveedor.");
                }
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                TxtEstadoP2P.Text = $"ðŸ”´ Error al reiniciar conexiÃ³n: {ex.Message}";
                VisorLog.Error("[Tunel/Cloudflare] Error al reiniciar conexiÃ³n.", ex);
            }
            finally
            {
                BtnSecciones_ReiniciarConexion.IsEnabled = true;
                BtnSecciones_ReiniciarConexion.Content = "âŸ³ Reiniciar conexiÃ³n";
                _reiniciandoConexion = false;
            }
        }




        // â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
        // IPC DAO â€” procesa las llamadas de ServicioConexionModular.gd
        // El Godot escribe .req en wvp-ipc/requests/ y espera .res en
        // wvp-ipc/responses/. El visor actÃºa como servidor DAO en memoria.
        // â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•

        // SesiÃ³n DAO en memoria: nick â†’ {id, nick, avatar, lastSeen}
        private readonly System.Collections.Concurrent.ConcurrentDictionary<string, System.Text.Json.JsonElement>
            _daoDaoMiembros = new(StringComparer.OrdinalIgnoreCase);
        private readonly System.Collections.Concurrent.ConcurrentDictionary<string, string>
            _daoTokens = new(StringComparer.OrdinalIgnoreCase);    // token â†’ nick
        private CancellationTokenSource? _ctsIpcDao;







    }
}

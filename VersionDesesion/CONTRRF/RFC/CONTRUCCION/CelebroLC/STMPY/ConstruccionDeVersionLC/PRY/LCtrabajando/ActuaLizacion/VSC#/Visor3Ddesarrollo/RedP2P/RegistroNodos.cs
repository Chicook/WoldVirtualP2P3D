#nullable enable

using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Registro de nodos vivos de la cadena (plan DevDAO, fase F0.5).
    ///
    /// Sustituye la lista en memoria de <c>P2PNodo.Pares</c>: deduplica por
    /// <c>nodoId</c>, guarda la última señal de cada nodo, poda los que caducan
    /// por TTL y puede persistirse en disco para no perder la malla al reiniciar.
    /// </summary>
    public sealed class RegistroNodos
    {
        /// <summary>Entrada de un nodo tal como la ve este visor.</summary>
        public sealed class Entrada
        {
            public SenalInvitacion Senal { get; set; } = new();
            public DateTimeOffset RecibidaEn { get; set; }
            public DateTimeOffset VistoEn { get; set; }
        }

        private readonly ConcurrentDictionary<string, Entrada> _nodos =
            new(StringComparer.OrdinalIgnoreCase);
        private readonly ConcurrentDictionary<string, string> _clavesPorNodo =
            new(StringComparer.OrdinalIgnoreCase);

        /// <summary>Cambia cada vez que el registro gana o pierde un nodo vivo.</summary>
        public event Action? Cambiado;

        public int Total => _nodos.Count;

        /// <summary>
        /// Incorpora una señal ya verificada. Deduplica por <c>nodoId</c> y
        /// refresca la entrada si la señal es más nueva. Devuelve true si el nodo
        /// es nuevo (o si cambió su URL), que es lo que interesa para re-emitir.
        /// </summary>
        public bool Registrar(SenalInvitacion senal, DateTimeOffset ahora)
        {
            if (senal is null || string.IsNullOrWhiteSpace(senal.NodoId)) return false;

            // Pinning TOFU por NodoId: si un nodo ya presentó clave pública, rechazar otra distinta.
            if (!string.IsNullOrWhiteSpace(senal.ClavePublica))
            {
                string claveFijada = _clavesPorNodo.GetOrAdd(senal.NodoId, senal.ClavePublica!);
                if (!string.Equals(claveFijada, senal.ClavePublica, StringComparison.Ordinal))
                    return false;
            }

            bool nuevo = false;
            _nodos.AddOrUpdate(
                senal.NodoId,
                _ => { nuevo = true; return new Entrada { Senal = senal, RecibidaEn = ahora, VistoEn = ahora }; },
                (_, previa) =>
                {
                    nuevo = !string.Equals(previa.Senal.UrlPortal, senal.UrlPortal, StringComparison.OrdinalIgnoreCase)
                            || !string.Equals(previa.Senal.UrlMundo, senal.UrlMundo, StringComparison.OrdinalIgnoreCase);
                    previa.Senal = senal;
                    previa.VistoEn = ahora;
                    return previa;
                });

            if (nuevo) Cambiado?.Invoke();
            return nuevo;
        }

        /// <summary>Nodos cuya señal sigue viva.</summary>
        public IReadOnlyList<SenalInvitacion> Vivos(DateTimeOffset ahora) =>
            _nodos.Values
                .Where(e => e.Senal.Viva(ahora))
                .Select(e => e.Senal)
                .OrderBy(s => s.NodoId, StringComparer.Ordinal)
                .ToList();

        /// <summary>URLs públicas de los nodos vivos (para la lista <c>peers[]</c>).</summary>
        public IReadOnlyList<string> UrlsVivas(DateTimeOffset ahora) =>
            Vivos(ahora)
                .Select(s => string.IsNullOrWhiteSpace(s.UrlPortal) ? s.UrlMundo : s.UrlPortal)
                .Where(u => !string.IsNullOrWhiteSpace(u))
                .Select(u => u.TrimEnd('/'))
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .ToList();

        /// <summary>Descarta los nodos cuya señal ha caducado. Devuelve cuántos se podaron.</summary>
        public int Podar(DateTimeOffset ahora)
        {
            int quitados = 0;
            foreach (var kvp in _nodos.ToArray())
            {
                if (kvp.Value.Senal.Viva(ahora)) continue;
                if (_nodos.TryRemove(kvp.Key, out _)) quitados++;
            }
            if (quitados > 0) Cambiado?.Invoke();
            return quitados;
        }

        /// <summary>Guarda el registro para sobrevivir a un reinicio. Best-effort.</summary>
        public void Guardar(string ruta)
        {
            try
            {
                string? carpeta = Path.GetDirectoryName(ruta);
                if (!string.IsNullOrWhiteSpace(carpeta)) Directory.CreateDirectory(carpeta);

                var senales = _nodos.Values.Select(e => e.Senal).ToList();
                string temporal = ruta + "." + Guid.NewGuid().ToString("N") + ".tmp";
                File.WriteAllBytes(temporal, JsonSerializer.SerializeToUtf8Bytes(senales));
                File.Move(temporal, ruta, true);
            }
            catch (IOException) { /* el registro es una ayuda, nunca un requisito */ }
            catch (UnauthorizedAccessException) { /* idem */ }
        }

        /// <summary>Carga un registro guardado. Las señales caducadas se descartan al leerlas.</summary>
        public int Cargar(string ruta, DateTimeOffset ahora)
        {
            try
            {
                if (!File.Exists(ruta)) return 0;
                var senales = JsonSerializer.Deserialize<List<SenalInvitacion>>(File.ReadAllText(ruta, Encoding.UTF8));
                if (senales is null) return 0;

                int cargadas = 0;
                foreach (var senal in senales)
                {
                    if (!senal.Viva(ahora)) continue;
                    if (Registrar(senal, ahora)) cargadas++;
                }
                return cargadas;
            }
            catch (IOException) { return 0; }
            catch (JsonException) { return 0; }
        }

        /// <summary>Elige de forma determinista el siguiente anfitrión vivo (más antiguo).</summary>
        public SenalInvitacion? ElegirSiguienteAnfitrion(DateTimeOffset ahora) =>
            Vivos(ahora)
                .OrderBy(s => s.Emitida)
                .ThenBy(s => s.NodoId, StringComparer.Ordinal)
                .FirstOrDefault();

        /// <summary>Resumen corto para la barra de estado de la UI.</summary>
        public string Resumen(DateTimeOffset ahora)
        {
            var vivos = Vivos(ahora);
            return vivos.Count == 0
                ? "Cadena: solo este nodo"
                : $"Cadena: {vivos.Count + 1} nodos vivos";
        }
    }
}

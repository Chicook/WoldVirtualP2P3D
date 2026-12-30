using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Visor3D.Services
{
    /// <summary>
    /// Captura y aplica copias locales del estado persistente del metaverso.
    /// La captura incluye construcción (terreno/prims/escenas) e inventario, pero
    /// excluye credenciales, tokens, IPC y banderas de sesión.
    /// </summary>
    public static class ReplicadorEstadoMundo
    {
        private const long MaxBytesArchivo = 8L * 1024 * 1024;
        private const long MaxBytesTotal = 32L * 1024 * 1024;

        public sealed class ArchivoEstado
        {
            public string Ruta { get; set; } = "";
            public string Sha256 { get; set; } = "";
            public long Bytes { get; set; }
            public long ModificadoUtcTicks { get; set; }
            public string Base64 { get; set; } = "";
        }

        public sealed class CapturaEstadoMundo
        {
            public int Formato { get; set; } = 1;
            public string Origen { get; set; } = "";
            public long Version { get; set; }
            public string Huella { get; set; } = "";
            public string CapturadoUtc { get; set; } = "";
            public bool Truncada { get; set; }
            public List<ArchivoEstado> Archivos { get; set; } = new();

            public string Serializar() => JsonSerializer.Serialize(this);

            public static CapturaEstadoMundo? Deserializar(string json)
            {
                try
                {
                    var cap = JsonSerializer.Deserialize<CapturaEstadoMundo>(json);
                    return cap != null && cap.Formato == 1 ? cap : null;
                }
                catch { return null; }
            }
        }

        /// <summary>
        /// Captura una instantánea completa pero acotada del estado persistente.
        /// Devuelve null cuando no existe nada relevante que replicar.
        /// </summary>
        public static CapturaEstadoMundo? Capturar(string userDataDir, string origen)
        {
            if (string.IsNullOrWhiteSpace(userDataDir) || !Directory.Exists(userDataDir)) return null;

            var archivos = new List<ArchivoEstado>();
            long total = 0;
            bool truncada = false;
            long version = 0;

            foreach (string ruta in EnumerarArchivosEstado(userDataDir))
            {
                try
                {
                    var info = new FileInfo(ruta);
                    version = Math.Max(version, info.LastWriteTimeUtc.Ticks);
                    if (info.Length > MaxBytesArchivo || total + info.Length > MaxBytesTotal)
                    {
                        truncada = true;
                        continue;
                    }

                    byte[] bytes = File.ReadAllBytes(ruta);
                    total += bytes.LongLength;
                    string rel = Path.GetRelativePath(userDataDir, ruta).Replace('\\', '/');
                    string sha = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
                    archivos.Add(new ArchivoEstado
                    {
                        Ruta = rel,
                        Sha256 = sha,
                        Bytes = bytes.LongLength,
                        ModificadoUtcTicks = info.LastWriteTimeUtc.Ticks,
                        Base64 = Convert.ToBase64String(bytes)
                    });
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }

            if (archivos.Count == 0) return null;
            archivos = archivos.OrderBy(a => a.Ruta, StringComparer.Ordinal).ToList();
            string huella = HuellaAgregada(archivos);
            return new CapturaEstadoMundo
            {
                Origen = origen,
                Version = version > 0 ? version : DateTime.UtcNow.Ticks,
                Huella = huella,
                CapturadoUtc = DateTime.UtcNow.ToString("O"),
                Truncada = truncada,
                Archivos = archivos
            };
        }

        private static IEnumerable<string> EnumerarArchivosEstado(string raiz)
        {
            string construccion = Path.Combine(raiz, "construccion");
            if (Directory.Exists(construccion))
            {
                foreach (string f in Directory.EnumerateFiles(construccion, "*", SearchOption.TopDirectoryOnly))
                {
                    string ext = Path.GetExtension(f).ToLowerInvariant();
                    if (ext is ".bin" or ".json" or ".tscn") yield return f;
                }
            }

            string inventario = Path.Combine(raiz, "inventario");
            if (Directory.Exists(inventario))
            {
                foreach (string f in Directory.EnumerateFiles(inventario, "*", SearchOption.AllDirectories))
                {
                    string ext = Path.GetExtension(f).ToLowerInvariant();
                    if (ext is ".json" or ".tscn" or ".glb" or ".gltf" or ".bin") yield return f;
                }
            }

            string registroIslas = Path.Combine(raiz, "islas_registro.cfg");
            if (File.Exists(registroIslas)) yield return registroIslas;
        }

        private static string HuellaAgregada(IEnumerable<ArchivoEstado> archivos)
        {
            using var sha = SHA256.Create();
            var texto = string.Join("\n", archivos.Select(a => $"{a.Ruta}|{a.Bytes}|{a.Sha256}"));
            return Convert.ToHexString(sha.ComputeHash(Encoding.UTF8.GetBytes(texto))).ToLowerInvariant();
        }

        /// <summary>
        /// Escribe la réplica en una zona separada de la sesión. Nunca sobrescribe
        /// la construcción viva del usuario ni permite rutas con traversal.
        /// </summary>
        public static int AplicarEnReplica(string capturaJson, string userDataDir, string origenFallback = "remoto")
        {
            var cap = CapturaEstadoMundo.Deserializar(capturaJson);
            if (cap == null) return 0;
            string origen = SanitizarNombre(string.IsNullOrWhiteSpace(cap.Origen) ? origenFallback : cap.Origen);
            string raiz = Path.Combine(userDataDir, "replica_red", origen);
            int escritos = 0;

            foreach (var archivo in cap.Archivos)
            {
                if (!RutaRelativaSegura(archivo.Ruta, out string rel)) continue;
                try
                {
                    byte[] bytes;
                    try { bytes = Convert.FromBase64String(archivo.Base64); }
                    catch { continue; }
                    string sha = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
                    if (!sha.Equals(archivo.Sha256, StringComparison.OrdinalIgnoreCase)) continue;

                    string destino = Path.Combine(raiz, rel.Replace('/', Path.DirectorySeparatorChar));
                    Directory.CreateDirectory(Path.GetDirectoryName(destino)!);
                    if (File.Exists(destino))
                    {
                        byte[] previo = File.ReadAllBytes(destino);
                        string shaPrevia = Convert.ToHexString(SHA256.HashData(previo)).ToLowerInvariant();
                        if (shaPrevia.Equals(sha, StringComparison.OrdinalIgnoreCase)) continue;
                    }
                    string tmp = destino + "." + Guid.NewGuid().ToString("N") + ".tmp";
                    File.WriteAllBytes(tmp, bytes);
                    File.Move(tmp, destino, true);
                    escritos++;
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            return escritos;
        }

        /// <summary>
        /// Usa las réplicas recibidas como respaldo de la semilla ya cerrada. Solo
        /// rellena archivos ausentes o más antiguos; nunca pisa el estado local más
        /// reciente ni mezcla registros de islas a ciegas.
        /// </summary>
        public static int AplicarRespaldoEnDestino(string capturaJson, string destinoRaiz)
        {
            var cap = CapturaEstadoMundo.Deserializar(capturaJson);
            if (cap == null || string.IsNullOrWhiteSpace(destinoRaiz)) return 0;
            Directory.CreateDirectory(destinoRaiz);
            int escritos = 0;

            foreach (var archivo in cap.Archivos)
            {
                if (!RutaRelativaSegura(archivo.Ruta, out string rel)) continue;
                try
                {
                    byte[] bytes;
                    try { bytes = Convert.FromBase64String(archivo.Base64); }
                    catch { continue; }
                    string sha = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
                    if (!sha.Equals(archivo.Sha256, StringComparison.OrdinalIgnoreCase)) continue;

                    string destino = Path.Combine(destinoRaiz, rel.Replace('/', Path.DirectorySeparatorChar));
                    if (rel.Equals("islas_registro.cfg", StringComparison.OrdinalIgnoreCase))
                    {
                        if (FusionarRegistroIslas(destino, Encoding.UTF8.GetString(bytes))) escritos++;
                        continue;
                    }

                    if (File.Exists(destino))
                    {
                        if (archivo.ModificadoUtcTicks <= 0) continue;
                        long localTicks = File.GetLastWriteTimeUtc(destino).Ticks;
                        if (localTicks >= archivo.ModificadoUtcTicks) continue;
                    }

                    Directory.CreateDirectory(Path.GetDirectoryName(destino)!);
                    string tmp = destino + "." + Guid.NewGuid().ToString("N") + ".tmp";
                    File.WriteAllBytes(tmp, bytes);
                    File.Move(tmp, destino, true);
                    if (archivo.ModificadoUtcTicks > 0)
                    {
                        try { File.SetLastWriteTimeUtc(destino, new DateTime(archivo.ModificadoUtcTicks, DateTimeKind.Utc)); }
                        catch { }
                    }
                    escritos++;
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            return escritos;
        }

        private static bool FusionarRegistroIslas(string destino, string contenidoRemoto)
        {
            var remotos = PropietariosDeConfig(contenidoRemoto);
            if (remotos.Count == 0) return false;

            string actual = File.Exists(destino) ? File.ReadAllText(destino) : "";
            var locales = PropietariosDeConfig(actual);
            bool cambio = false;
            foreach (var par in remotos.OrderBy(p => p.Key, StringComparer.Ordinal))
            {
                if (!locales.ContainsKey(par.Key))
                {
                    locales[par.Key] = par.Value;
                    cambio = true;
                }
            }
            if (!cambio) return false;

            string fusionado = InsertarPropietarios(actual, locales);
            Directory.CreateDirectory(Path.GetDirectoryName(destino)!);
            string tmp = destino + "." + Guid.NewGuid().ToString("N") + ".tmp";
            File.WriteAllText(tmp, fusionado);
            File.Move(tmp, destino, true);
            return true;
        }

        private static Dictionary<string, string> PropietariosDeConfig(string texto)
        {
            var salida = new Dictionary<string, string>(StringComparer.Ordinal);
            bool enSeccion = false;
            foreach (string linea in (texto ?? "").Split('\n'))
            {
                string l = linea.Trim();
                if (l.StartsWith("[", StringComparison.Ordinal))
                {
                    enSeccion = l.Equals("[propietarios]", StringComparison.OrdinalIgnoreCase);
                    continue;
                }
                if (!enSeccion || l.Length == 0 || l.StartsWith(";", StringComparison.Ordinal) || l.StartsWith("#", StringComparison.Ordinal)) continue;
                int eq = l.IndexOf('=');
                if (eq <= 0) continue;
                salida[l[..eq].Trim()] = l[(eq + 1)..].Trim();
            }
            return salida;
        }

        private static string InsertarPropietarios(string? textoActual, Dictionary<string, string> propietarios)
        {
            textoActual ??= "";
            var lineas = new List<string>(textoActual.Replace("\r\n", "\n").Split('\n'));
            int inicio = -1;
            for (int i = 0; i < lineas.Count; i++)
            {
                if (lineas[i].Trim().Equals("[propietarios]", StringComparison.OrdinalIgnoreCase))
                {
                    inicio = i;
                    break;
                }
            }
            if (inicio < 0)
            {
                while (lineas.Count > 0 && string.IsNullOrWhiteSpace(lineas[^1])) lineas.RemoveAt(lineas.Count - 1);
                lineas.Add("");
                lineas.Add("[propietarios]");
                foreach (var par in propietarios.OrderBy(p => p.Key, StringComparer.Ordinal))
                    lineas.Add($"{par.Key}={par.Value}");
                return string.Join("\n", lineas) + "\n";
            }

            int fin = lineas.Count;
            for (int i = inicio + 1; i < lineas.Count; i++)
            {
                if (lineas[i].TrimStart().StartsWith("[", StringComparison.Ordinal))
                {
                    fin = i;
                    break;
                }
            }

            var existentes = new HashSet<string>(StringComparer.Ordinal);
            for (int i = inicio + 1; i < fin; i++)
            {
                string l = lineas[i].Trim();
                int eq = l.IndexOf('=');
                if (eq > 0) existentes.Add(l[..eq].Trim());
            }

            var faltantes = propietarios
                .Where(p => !existentes.Contains(p.Key))
                .OrderBy(p => p.Key, StringComparer.Ordinal)
                .Select(p => $"{p.Key}={p.Value}")
                .ToList();
            if (faltantes.Count == 0) return textoActual;

            int insertar = fin;
            while (insertar > inicio + 1 && string.IsNullOrWhiteSpace(lineas[insertar - 1])) insertar--;
            lineas.InsertRange(insertar, faltantes);
            return string.Join("\n", lineas) + (textoActual.EndsWith("\n", StringComparison.Ordinal) ? "" : "\n");
        }

        internal static bool RutaRelativaSegura(string ruta, out string normalizada)
        {
            normalizada = "";
            if (string.IsNullOrWhiteSpace(ruta)) return false;
            string rel = ruta.Replace('\\', '/').TrimStart('/');
            if (rel.Split('/').Any(p => p is "" or "." or "..")) return false;
            if (Path.IsPathRooted(rel) || rel.IndexOf(':') >= 0) return false;
            normalizada = rel;
            return true;
        }

        private static string SanitizarNombre(string texto)
        {
            var limpio = new string(texto.Select(c => char.IsLetterOrDigit(c) || c is '-' or '_' ? c : '_').ToArray());
            return string.IsNullOrWhiteSpace(limpio) ? "remoto" : limpio.Trim('_');
        }
    }
}

#nullable enable

using System;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Visor3D.Seguridad
{
    /// <summary>
    /// Lectura y creación de las credenciales locales del visor
    /// (<c>credentials.json</c> / <c>user_profile.json</c>).
    ///
    /// Vive fuera de la ventana para que el login y las pruebas usen exactamente
    /// la misma comprobación: antes solo <c>MainWindow</c> sabía validar un
    /// fichero de cuenta y no había forma de probarlo sin abrir WPF.
    /// </summary>
    public static class CredencialesLocales
    {
        /// <summary>
        /// True si el fichero existe, el usuario coincide y la contraseña valida.
        /// <paramref name="migrar"/> indica que el hash guardado es el formato
        /// antiguo (SHA-256 sin sal) y debe reescribirse a PBKDF2.
        /// </summary>
        public static bool Validar(
            string? ruta, string campoUsuario, string usuario, string clave, out bool migrar)
        {
            migrar = false;
            if (string.IsNullOrWhiteSpace(ruta) || !File.Exists(ruta)) return false;
            if (string.IsNullOrWhiteSpace(usuario)) return false;

            try
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(ruta, Encoding.UTF8));
                var root = doc.RootElement;

                string guardado = root.TryGetProperty(campoUsuario, out var u) ? u.GetString() ?? "" : "";
                string hash = root.TryGetProperty("passwordHash", out var h) ? h.GetString() ?? "" : "";

                if (!guardado.Equals(usuario, StringComparison.OrdinalIgnoreCase)) return false;
                return PasswordHasher.Verify(clave, hash, out migrar);
            }
            catch (IOException) { return false; }
            catch (JsonException) { return false; }
        }

        /// <summary>
        /// Crea (o reescribe) un fichero de cuenta con la contraseña ya hasheada.
        /// La usa el alta de usuario y las pruebas de dos usuarios.
        /// </summary>
        public static void Crear(string ruta, string campoUsuario, string usuario, string clave, string? uuid = null)
        {
            if (string.IsNullOrWhiteSpace(ruta)) throw new ArgumentException("ruta vacía", nameof(ruta));
            if (string.IsNullOrWhiteSpace(usuario)) throw new ArgumentException("usuario vacío", nameof(usuario));

            string? carpeta = Path.GetDirectoryName(ruta);
            if (!string.IsNullOrWhiteSpace(carpeta)) Directory.CreateDirectory(carpeta);

            var cuenta = new JsonObject
            {
                [campoUsuario] = usuario,
                ["passwordHash"] = PasswordHasher.Hash(clave),
                ["hashVersion"] = 2,
                ["uuid"] = string.IsNullOrWhiteSpace(uuid)
                    ? Convert.ToHexString(System.Security.Cryptography.RandomNumberGenerator.GetBytes(16)).ToLowerInvariant()
                    : uuid!,
                ["creado"] = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ")
            };

            string temporal = ruta + "." + Guid.NewGuid().ToString("N") + ".tmp";
            File.WriteAllText(temporal, cuenta.ToJsonString(new JsonSerializerOptions
            {
                WriteIndented = true,
                Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
            }), Encoding.UTF8);
            File.Move(temporal, ruta, true);
        }

        /// <summary>UUID guardado en la cuenta, o cadena vacía.</summary>
        public static string ObtenerUuid(string? ruta, string campoUsuario, string usuario)
        {
            if (string.IsNullOrWhiteSpace(ruta) || !File.Exists(ruta)) return string.Empty;
            try
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(ruta, Encoding.UTF8));
                var root = doc.RootElement;
                string guardado = root.TryGetProperty(campoUsuario, out var u) ? u.GetString() ?? "" : "";
                if (!guardado.Equals(usuario, StringComparison.OrdinalIgnoreCase)) return string.Empty;

                foreach (string campo in new[] { "uuid", "id", "userId" })
                    if (root.TryGetProperty(campo, out var v) && v.ValueKind == JsonValueKind.String &&
                        !string.IsNullOrWhiteSpace(v.GetString()))
                        return v.GetString()!;
            }
            catch (IOException) { }
            catch (JsonException) { }
            return string.Empty;
        }
    }
}

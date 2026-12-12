using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Management;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Threading.Tasks;
using System.Windows;
using Microsoft.Win32;
using Visor3D.Seguridad;
using Visor3D.Services;

namespace Visor3D
{
    // Extraído de MainWindow.xaml.cs (R-05): importación de cuenta, login,
    // validación/rotación de credenciales y huella de hardware.
    public partial class MainWindow : Window
    {
        private void ImportarCuentaDialogo()
        {
            try
            {
                var ofd = new OpenFileDialog
                {
                    Title = "Importar Cuenta Oficial del Metaverso (Lucía 3D)",
                    Filter = "Archivos de Cuenta (*.json;*.zip)|*.json;*.zip|Archivo JSON (*.json)|*.json|Archivo ZIP (*.zip)|*.zip|Todos los archivos (*.*)|*.*",
                    Multiselect = false
                };

                if (ofd.ShowDialog() != true) return;

                string archivoSeleccionado = ofd.FileName;
                string ext = Path.GetExtension(archivoSeleccionado).ToLowerInvariant();

                string destinoDir = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                if (!Directory.Exists(destinoDir)) Directory.CreateDirectory(destinoDir);

                if (ext == ".zip")
                {
                    using (var zip = ZipFile.OpenRead(archivoSeleccionado))
                    {
                        var entradaJson = zip.GetEntry("cuenta.json");
                        if (entradaJson != null)
                        {
                            string destJson = Path.Combine(destinoDir, "cuenta.json");
                            entradaJson.ExtractToFile(destJson, overwrite: true);
                        }
                    }

                    string destZip = Path.Combine(destinoDir, Path.GetFileName(archivoSeleccionado));
                    File.Copy(archivoSeleccionado, destZip, overwrite: true);
                }
                else if (ext == ".json")
                {
                    string contenido = File.ReadAllText(archivoSeleccionado);
                    if (!contenido.Contains("bloque_hash") && !contenido.Contains("usuario"))
                    {
                        MessageBox.Show("El archivo JSON seleccionado no parece ser una cuenta oficial válida (falta bloque_hash o usuario).",
                            "Archivo no válido", MessageBoxButton.OK, MessageBoxImage.Warning);
                        return;
                    }

                    string destJson = Path.Combine(destinoDir, "cuenta.json");
                    File.Copy(archivoSeleccionado, destJson, overwrite: true);
                }

                ActualizarEstadoCuentaUI();

                var cta = PerfilUsuario.ObtenerCuentaOficial();
                string usr = !string.IsNullOrWhiteSpace(cta.Nick) ? cta.Nick : "desconocido";
                string hash = cta.CuentaHash ?? "---";
                string hashCorto = hash.Length > 12 ? hash.Substring(0, 12) + "…" : hash;

                MessageBox.Show(
                    $"Cuenta oficial importada con éxito.\n\n" +
                    $"• Usuario: {usr}\n" +
                    $"• Bloque: {hashCorto}\n\n" +
                    $"Ya puedes entrar al metaverso con tu identidad oficial.",
                    "Cuenta Importada", MessageBoxButton.OK, MessageBoxImage.Information);
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Error al importar la cuenta:\n{ex.Message}",
                    "Error al importar", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private void OnAccederClicked(object sender, RoutedEventArgs e)
        {
            ActivarModoLogin();
        }

        private void OnMigrarCuentaClicked(object sender, RoutedEventArgs e)
        {
            // Actualizacion de cuenta: vuelve a la recepcion de LucIA, donde
            // esta el formulario nuevo (.zip + llave + frase semilla) que
            // sustituye las credenciales antiguas por el hash unico.
            try
            {
                if (!string.IsNullOrEmpty(_rutaDatosGodot) && Directory.Exists(_rutaDatosGodot))
                {
                    File.WriteAllText(Path.Combine(_rutaDatosGodot, "abrir_recepcion.flag"), "1");
                }
            }
            catch (Exception error)
            {
                Console.WriteLine($"[cuenta] no se pudo marcar la recepcion: {error.Message}");
            }
            ReiniciarMotor3D();
        }

        private void OnVolverBienvenidaClicked(object sender, RoutedEventArgs e)
        {
            // La antigua pantalla de bienvenida ya no existe en el flujo:
            // volver atrás lleva otra vez a la oficina de LucIA.
            AbrirOficinaLucia();
        }

        /// <summary>
        /// Cerrar sesión no debe devolver a la ventana antigua: se limpia la
        /// sesión y se vuelve al despacho de LucIA.
        /// </summary>
        private void CerrarSesionYVolverOficina()
        {
            try { DetenerChatSesion(); } catch { }
            _chatActivo = false;
            // Cerrar sesión cierra el visor; el cierre ordenado detiene Godot,
            // blockchain, LucIA y el portal auxiliar.
            Close();
        }

        private void OnLoginClicked(object sender, RoutedEventArgs e)
        {
            string user = TxtLoginUser.Text.Trim();
            string pass = TxtLoginPass.Password;

            // Ya no se pega un enlace de invitación: LucIA es la anfitriona y el
            // destino de la sesión llega resuelto (CLI o p2p_session.json del motor).

            if (string.IsNullOrWhiteSpace(user) || string.IsNullOrWhiteSpace(pass))
            {
                MessageBox.Show("Por favor, introduce tu usuario y contraseña.",
                                "Validación", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            // Validar credenciales
            if (!ValidarCredenciales(user, pass))
            {
                MessageBox.Show("Usuario o contraseña incorrectos.",
                                "Ingreso fallido", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            // Credenciales válidas: comprobar sesión única por PC (segunda barrera)
            // Si el PC ya tiene sello de OTRO usuario, bloqueamos aquí antes del diálogo de llave.
            string uuidLogin = ObtenerUuidDelPerfil(user);
            if (!Visor3D.Seguridad.SesionUnica.SesionUnicaGuarda.ComprobarSesionActivaEnPc(uuidLogin, this))
                return;

            // Credenciales válidas: Solicitar «La Llave»
            MessageBox.Show(
                $"Credenciales de «{user}» verificadas con éxito.\n\n" +
                "A continuación, selecciona tu archivo «La Llave» (llave_acceso.json) para autenticar la sesión criptográfica.",
                "Paso de Autenticación con Llave",
                MessageBoxButton.OK,
                MessageBoxImage.Information);

            var dialog = new OpenFileDialog
            {
                Title = "Selecciona tu archivo «La Llave» (llave_acceso.json)",
                Filter = "Archivo Llave (*.json)|*.json|Todos los archivos (*.*)|*.*",
                InitialDirectory = Path.Combine(TestUserDataDir, "user")
            };

            if (dialog.ShowDialog() != true)
            {
                MessageBox.Show("No se seleccionó ninguna llave. Inicio de sesión cancelado.",
                                "Aviso", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            // Verificar la llave y rotar su hash único
            try
            {
                string jsonLlave = File.ReadAllText(dialog.FileName, Encoding.UTF8);
                using var doc = JsonDocument.Parse(jsonLlave);
                var root = doc.RootElement;

                // Comprobar que sea una llave válida y pertenezca al usuario
                string llaveUsuario = root.TryGetProperty("usuario", out var u) ? u.GetString() ?? "" : "";
                if (!llaveUsuario.Equals(user, StringComparison.OrdinalIgnoreCase))
                {
                    MessageBox.Show(
                        $"La llave seleccionada pertenece a «{llaveUsuario}», no a «{user}».\nAcceso denegado.",
                        "Llave no coincide",
                        MessageBoxButton.OK,
                        MessageBoxImage.Error);
                    return;
                }

                string oldHash = root.TryGetProperty("hash_llave", out var h) ? h.GetString() ?? "" : "";
                string uuid = root.TryGetProperty("uuid", out var idProp) ? idProp.GetString() ?? "" : "";
                string hwHash = root.TryGetProperty("hardware_hash", out var hw) ? hw.GetString() ?? "" : "";
                string seedHash = root.TryGetProperty("seed_hash", out var sh) ? sh.GetString() ?? "" : "";
                string creado = root.TryGetProperty("creado", out var cr) ? cr.GetString() ?? "" : "";

                int rotaciones = 0;
                if (root.TryGetProperty("rotaciones", out var rot)) rotaciones = rot.GetInt32();
                rotaciones++;

                // Comprobar que la llave pertenece a ESTE hardware (núcleo del sistema).
                // Recalculamos el hash de hardware del PC actual con la misma lógica
                // que se usó al crear la cuenta (RegistroWindow).
                string hwHashActual = ObtenerHardwareHashActual();
                if (!string.IsNullOrEmpty(hwHash) &&
                    !hwHash.Equals(hwHashActual, StringComparison.OrdinalIgnoreCase))
                {
                    MessageBox.Show(
                        "Esta llave de acceso fue generada en un hardware diferente.\n\n" +
                        "Solo es válida en el PC donde se creó la cuenta.\n" +
                        "Si cambiaste de equipo, contacta con soporte.",
                        "Llave no válida en este equipo",
                        MessageBoxButton.OK,
                        MessageBoxImage.Error);
                    return;
                }

                // Rotar el hash único al entrar al visor
                string newHash = ComputeSha256($"{oldHash}|{Guid.NewGuid()}|{DateTime.UtcNow.Ticks}");

                var updatedKey = new
                {
                    tipo = "WoldVirtual_MasterKey_DeFi_v1",
                    uuid = uuid,
                    usuario = user,
                    hash_llave = newHash,
                    hash_anterior = oldHash,
                    hardware_hash = hwHash,
                    seed_hash = seedHash,
                    creado = creado,
                    ultima_sesion = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
                    rotaciones = rotaciones
                };

                string updatedJson = JsonSerializer.Serialize(updatedKey, new JsonSerializerOptions
                {
                    WriteIndented = true,
                    Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
                });

                // Actualizar SOLO el archivo seleccionado por el usuario.
                // No se escribe copia local: la llave válida es únicamente la que
                // el usuario custodia en la carpeta que él eligió.
                File.WriteAllText(dialog.FileName, updatedJson, Encoding.UTF8);

                // Notificar cambio de hash exitoso
                string previewOld = oldHash.Length >= 16 ? oldHash[..16] : oldHash;
                string previewNew = newHash.Length >= 16 ? newHash[..16] : newHash;

                MessageBox.Show(
                    $"✔ ¡Sesión Iniciada con éxito en el Metaverso!\n\n" +
                    $"Usuario: {user}\n" +
                    $"Llave: {Path.GetFileName(dialog.FileName)}\n" +
                    $"Hash anterior: {previewOld}...\n" +
                    $"Nuevo Hash único generado: {previewNew}...\n\n" +
                    $"El hash de tu archivo de llave ha sido actualizado.",
                    "Acceso Concedido — Wold Virtual P2P",
                    MessageBoxButton.OK,
                    MessageBoxImage.Information);

                // Entrar al mundo 3D / HUD autenticado
                BarraInferiorLogin.Visibility = Visibility.Collapsed;
                PanelBienvenida.Visibility = Visibility.Collapsed;
                PanelMundo3D.Visibility = Visibility.Visible;

                TxtSesionUsuario.Text = $"Usuario: {user}";
                _llaveHashActual = newHash;
                _rotacionesLlave = rotaciones;
                AjustarBarraResponsive();

                IniciarGodotMain();
                _ = EstablecerTunelEfimeroAsync();
                IniciarP2P(user);
                if (string.IsNullOrWhiteSpace(uuid)) uuid = ObtenerUuidDelPerfil(user);
                IniciarChatSesion(user, uuid);
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Error al validar o rotar la llave:\n{ex.Message}",
                                "Error de Llave", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private bool ValidarCredenciales(string user, string pass)
        {
            return ValidarFicheroCredenciales(UserProfilePath, "nombre", user, pass)
                || ValidarFicheroCredenciales(CredentialsPath, "username", user, pass);
        }

        /// <summary>
        /// Lee el UUID del usuario desde su perfil local (user_profile.json o credentials.json).
        /// Devuelve cadena vacía si no se puede obtener (no bloquea el flujo).
        /// </summary>
        private string ObtenerUuidDelPerfil(string user)
        {
            foreach (var (path, campoUsuario) in new[] {
                (UserProfilePath, "nombre"),
                (CredentialsPath, "username") })
            {
                if (!File.Exists(path)) continue;
                try
                {
                    using var doc = JsonDocument.Parse(File.ReadAllText(path, Encoding.UTF8));
                    var root = doc.RootElement;
                    string guardado = root.TryGetProperty(campoUsuario, out var u) ? u.GetString() ?? "" : "";
                    if (!guardado.Equals(user, StringComparison.OrdinalIgnoreCase)) continue;
                    // uuid puede estar como "uuid", "id", "userId"
                    foreach (string campo in new[] { "uuid", "id", "userId" })
                        if (root.TryGetProperty(campo, out var v) && !string.IsNullOrEmpty(v.GetString()))
                            return v.GetString()!;
                }
                catch { }
            }
            return string.Empty;
        }

        /// <summary>
        /// Verifica la contraseña contra un fichero de credenciales. Acepta PBKDF2
        /// (nuevo) y SHA-256 (legado); si es legado, migra el hash al vuelo.
        /// </summary>
        private bool ValidarFicheroCredenciales(string path, string campoUsuario, string user, string pass)
        {
            if (!File.Exists(path)) return false;

            try
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(path, Encoding.UTF8));
                var root = doc.RootElement;

                string guardado = root.TryGetProperty(campoUsuario, out var u) ? u.GetString() ?? "" : "";
                string hash = root.TryGetProperty("passwordHash", out var h) ? h.GetString() ?? "" : "";

                if (!guardado.Equals(user, StringComparison.OrdinalIgnoreCase)) return false;
                if (!PasswordHasher.Verify(pass, hash, out bool migrar)) return false;

                if (migrar) MigrarHashPassword(path, pass);
                return true;
            }
            catch
            {
                return false;
            }
        }

        /// <summary>Re-hashea una cuenta antigua (SHA-256 sin sal) a PBKDF2 sin pedir nada.</summary>
        private void MigrarHashPassword(string path, string pass)
        {
            try
            {
                var nodo = JsonNode.Parse(File.ReadAllText(path, Encoding.UTF8));
                if (nodo is not JsonObject obj) return;

                obj["passwordHash"] = PasswordHasher.Hash(pass);
                obj["hashVersion"] = 2;

                File.WriteAllText(path, obj.ToJsonString(new JsonSerializerOptions
                {
                    WriteIndented = true,
                    Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
                }), Encoding.UTF8);

                Log($"[Seguridad] Hash de contraseña migrado a PBKDF2 en {Path.GetFileName(path)}");
            }
            catch (Exception ex)
            {
                Log($"[Seguridad] No se pudo migrar el hash: {ex.Message}");
            }
        }

        private static string ComputeSha256(string input)
        {
            using var sha = SHA256.Create();
            byte[] bytes = sha.ComputeHash(Encoding.UTF8.GetBytes(input));
            var sb = new StringBuilder();
            foreach (byte b in bytes) sb.Append(b.ToString("x2"));
            return sb.ToString();
        }

        /// <summary>
        /// Calcula el hash de hardware del PC actual usando las mismas fuentes WMI
        /// que se usaron al crear la cuenta en <c>RegistroWindow</c>.
        /// Se usa para verificar que la llave de acceso pertenece a este equipo.
        /// Devuelve una cadena vacía si WMI no está disponible (no bloquea el acceso).
        /// </summary>
        private static string ObtenerHardwareHashActual()
        {
            try
            {
                string os          = ObtenerWmiValor("Win32_OperatingSystem", "Caption") + " " +
                                     ObtenerWmiValor("Win32_OperatingSystem", "Version");
                string motherboard = ObtenerWmiValor("Win32_BaseBoard", "Manufacturer") + " " +
                                     ObtenerWmiValor("Win32_BaseBoard", "Product");
                string cpu         = ObtenerWmiValor("Win32_Processor", "Name");

                string rawId = $"{os}|{motherboard}|{cpu}";
                using var sha = SHA256.Create();
                byte[] hashBytes = sha.ComputeHash(Encoding.UTF8.GetBytes(rawId));
                return BitConverter.ToString(hashBytes).Replace("-", "").ToLowerInvariant();
            }
            catch
            {
                // WMI no disponible: devolver vacío → la comprobación de hardware se omite.
                return string.Empty;
            }
        }

        private static string ObtenerWmiValor(string clase, string propiedad)
        {
            try
            {
                using var searcher = new ManagementObjectSearcher($"SELECT {propiedad} FROM {clase}");
                foreach (ManagementObject obj in searcher.Get())
                {
                    string val = obj[propiedad]?.ToString() ?? "";
                    if (!string.IsNullOrWhiteSpace(val)) return val.Trim();
                }
            }
            catch { }
            return "Desconocido";
        }
    }
}
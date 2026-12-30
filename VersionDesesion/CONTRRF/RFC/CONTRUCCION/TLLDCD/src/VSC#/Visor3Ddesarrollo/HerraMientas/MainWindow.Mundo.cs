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
using Visor3D.Services;
using Visor3D.Update;

namespace Visor3D
{
    // Extraído de MainWindow.xaml.cs (R-05): arranque, reinicio y diagnóstico
    // del motor Godot, constructor de isla y navegación de la oficina de LucIA.
    // Movimiento mecánico sin cambios de comportamiento.
    public partial class MainWindow : Window
    {

        /// <summary>
        /// Abre Godot como ventana de construcción. El plugin inferior guarda la
        /// escena y el visor la coloca en la isla del jugador.
        /// </summary>
        private void AbrirConstructorGodot()
        {
            try
            {
                if (_constructorHost != null)
                {
                    PanelConstructorEditor.Visibility = Visibility.Visible;
                    ContenedorGodotMain.Visibility = Visibility.Collapsed;
                    return;
                }

                string godot = GodotConfig.GetGodotExePath();
                string plantilla = AppExtractor.ConstructorTemplateDir;
                if (!Directory.Exists(plantilla))
                    plantilla = Path.Combine(AppContext.BaseDirectory, "ConstructorGodot");
                string? srcActivo = GodotConfig.SrcActivo();
                if (!Directory.Exists(plantilla) && srcActivo != null)
                    plantilla = Path.Combine(srcActivo, "VSC#", "Visor3Ddesarrollo", "ConstructorGodot");
                if (!File.Exists(godot) || !File.Exists(Path.Combine(plantilla, "project.godot")))
                {
                    MessageBox.Show("No se encontró Godot o el proyecto vacío de construcción.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                string proyecto = RutaIsla3DEscribible();
                if (string.IsNullOrEmpty(proyecto))
                {
                    MessageBox.Show("No se encontró una carpeta escribible para ISLA3D.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }
                Directory.CreateDirectory(proyecto);
                if (!File.Exists(Path.Combine(proyecto, "project.godot")))
                    CopiarPlantillaConstructor(plantilla, proyecto);
                Directory.CreateDirectory(Path.Combine(proyecto, "ISLA3D"));
                _rutaProyectoIsla3D = proyecto;

                ContenedorGodotMain.Visibility = Visibility.Collapsed;
                PanelConstructorEditor.Visibility = Visibility.Visible;
                _constructorHost = new GodotHwndHost(godot, proyecto, "", "", null, editorMode: true);
                _constructorHost.GodotExited += (_, _) => Dispatcher.BeginInvoke(new Action(CerrarConstructorGodot));
                ContenedorEditor.Child = _constructorHost;
            }
            catch (Exception ex)
            {
                MessageBox.Show($"No se pudo abrir el constructor dentro del visor:\n{ex.Message}",
                    "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        private string? PedirUbicacionIsla3D()
        {
            string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            string inicial = !string.IsNullOrEmpty(_rutaProyectoIsla3D)
                ? Path.GetDirectoryName(_rutaProyectoIsla3D)!
                : Path.Combine(docs, "WoldVirtualP2P3D");
            if (!Directory.Exists(inicial))
                inicial = docs;

            var dlg = new Window
            {
                Title = "Guardar carpeta ISLA3D",
                Width = 680,
                Height = 245,
                Owner = this,
                WindowStartupLocation = WindowStartupLocation.CenterOwner,
                ResizeMode = ResizeMode.NoResize,
                Background = new SolidColorBrush(Color.FromRgb(10, 15, 26)),
            };

            var grid = new Grid { Margin = new Thickness(18) };
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

            var texto = new TextBlock
            {
                Text = "Se creará una carpeta llamada ISLA3D.\nElige dónde guardarla y pulsa Guardar.",
                Foreground = new SolidColorBrush(Color.FromRgb(220, 235, 255)),
                FontSize = 13,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 12),
            };
            Grid.SetRow(texto, 0);
            grid.Children.Add(texto);

            var fila = new Grid { Margin = new Thickness(0, 0, 0, 14) };
            fila.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            fila.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            var ruta = new TextBox
            {
                Text = inicial,
                Height = 32,
                FontSize = 12,
                VerticalContentAlignment = VerticalAlignment.Center,
                Background = new SolidColorBrush(Color.FromRgb(19, 28, 44)),
                Foreground = new SolidColorBrush(Color.FromRgb(220, 235, 255)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(45, 90, 140)),
                Padding = new Thickness(8, 4, 8, 4),
            };
            Grid.SetColumn(ruta, 0);
            fila.Children.Add(ruta);

            var examinar = new Button
            {
                Content = "Examinar…",
                Width = 110,
                Height = 32,
                Margin = new Thickness(8, 0, 0, 0),
                Foreground = new SolidColorBrush(Color.FromRgb(180, 230, 255)),
                Background = new SolidColorBrush(Color.FromRgb(15, 35, 55)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(45, 120, 170)),
            };
            examinar.Click += (_, _) =>
            {
                var dialogo = new OpenFolderDialog
                {
                    Title = "Elige dónde guardar la carpeta ISLA3D",
                    InitialDirectory = Directory.Exists(ruta.Text) ? ruta.Text : inicial,
                };
                if (dialogo.ShowDialog() == true)
                    ruta.Text = dialogo.FolderName;
            };
            Grid.SetColumn(examinar, 1);
            fila.Children.Add(examinar);
            Grid.SetRow(fila, 1);
            grid.Children.Add(fila);

            var aviso = new TextBlock
            {
                Text = "La carpeta se llamará ISLA3D dentro de la ubicación elegida.",
                Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                FontSize = 11,
                Margin = new Thickness(0, 0, 0, 12),
            };
            Grid.SetRow(aviso, 2);
            grid.Children.Add(aviso);

            var botones = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                HorizontalAlignment = HorizontalAlignment.Right,
            };
            var guardar = new Button
            {
                Content = "Guardar",
                Width = 110,
                Height = 32,
                Margin = new Thickness(0, 0, 8, 0),
                Foreground = new SolidColorBrush(Color.FromRgb(5, 46, 22)),
                Background = new SolidColorBrush(Color.FromRgb(52, 211, 153)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(16, 185, 129)),
                FontWeight = FontWeights.Bold,
            };
            var cancelar = new Button
            {
                Content = "Cancelar",
                Width = 100,
                Height = 32,
                Foreground = new SolidColorBrush(Color.FromRgb(203, 213, 225)),
                Background = new SolidColorBrush(Color.FromRgb(30, 41, 59)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(71, 85, 105)),
            };
            string? resultado = null;
            guardar.Click += (_, _) =>
            {
                string baseElegida = ruta.Text.Trim();
                if (string.IsNullOrWhiteSpace(baseElegida))
                    return;
                try
                {
                    // Comprobar permiso real antes de cerrar el diálogo.
                    Directory.CreateDirectory(baseElegida);
                    string prueba = Path.Combine(baseElegida, $".wvp_write_{Guid.NewGuid():N}.tmp");
                    File.WriteAllText(prueba, "ok");
                    File.Delete(prueba);
                }
                catch (Exception ex)
                {
                    string alternativa = RutaIsla3DEscribible();
                    if (!string.IsNullOrEmpty(alternativa))
                    {
                        resultado = alternativa;
                        MessageBox.Show(
                            $"Windows no permite escribir en:\n{baseElegida}\n\n" +
                            $"Se guardará ISLA3D en una carpeta permitida:\n{alternativa}",
                            "Construcción", MessageBoxButton.OK, MessageBoxImage.Information);
                        dlg.Close();
                        return;
                    }
                    MessageBox.Show(
                        $"Windows no permite escribir en:\n{baseElegida}\n\n{ex.Message}\n\n" +
                        "Elige otra ubicación, por ejemplo Documentos o una carpeta de E:\\.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }
                resultado = string.Equals(Path.GetFileName(baseElegida), "ISLA3D", StringComparison.OrdinalIgnoreCase)
                    ? baseElegida
                    : Path.Combine(baseElegida, "ISLA3D");
                dlg.Close();
            };
            cancelar.Click += (_, _) => dlg.Close();
            botones.Children.Add(guardar);
            botones.Children.Add(cancelar);
            Grid.SetRow(botones, 3);
            grid.Children.Add(botones);

            dlg.Content = grid;
            dlg.ShowDialog();
            return resultado;
        }

        private static bool PuedeEscribir(string ruta)
        {
            try
            {
                Directory.CreateDirectory(ruta);
                string prueba = Path.Combine(ruta, $".wvp_write_{Guid.NewGuid():N}.tmp");
                File.WriteAllText(prueba, "ok");
                File.Delete(prueba);
                return true;
            }
            catch
            {
                return false;
            }
        }

        private static string RutaIsla3DEscribible()
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            string[] candidatas =
            {
                Path.Combine(AppContext.BaseDirectory, "ISLA3D"),
                Path.Combine(local, "WoldVirtualP2P3D", "ISLA3D"),
                Path.Combine(docs, "WoldVirtualP2P3D", "ISLA3D"),
            };
            foreach (string candidata in candidatas)
            {
                if (PuedeEscribir(candidata))
                    return candidata;
            }
            return "";
        }

        private static void CopiarPlantillaConstructor(string origen, string destino)
        {
            Directory.CreateDirectory(destino);
            foreach (string archivo in Directory.GetFiles(origen))
            {
                string nombre = Path.GetFileName(archivo);
                if (nombre.EndsWith(".tmp", StringComparison.OrdinalIgnoreCase))
                    continue;
                string destinoArchivo = Path.Combine(destino, nombre);
                if (!File.Exists(destinoArchivo))
                    File.Copy(archivo, destinoArchivo);
            }
            foreach (string carpeta in Directory.GetDirectories(origen))
            {
                string nombre = Path.GetFileName(carpeta);
                if (nombre.Equals(".godot", StringComparison.OrdinalIgnoreCase) ||
                    nombre.Equals("ISLA3D", StringComparison.OrdinalIgnoreCase) ||
                    nombre.Equals("importado", StringComparison.OrdinalIgnoreCase))
                    continue;
                CopiarPlantillaConstructor(carpeta, Path.Combine(destino, nombre));
            }
        }

        private async void UsarConstruccionEnIsla()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot)
                    ? _rutaDatosGodot
                    : PerfilUsuario.GodotUserDataDir;
                Directory.CreateDirectory(ruta);
                string flag = Path.Combine(ruta, "construccion_lista.flag");
                string solicitud = Path.Combine(ruta, "construccion_guardar.solicitud");

                // El plugin ya no autoguarda (evita parpadeos al editar shaders),
                // así que hay que pedirle la escena siempre. Exigir antes que
                // isla_construida.tscn existiera bloqueaba el primer guardado.
                try { File.Delete(flag); } catch { }
                File.WriteAllText(solicitud, "1");

                bool listo = false;
                for (int i = 0; i < 75; i++)
                {
                    await Task.Delay(200);
                    if (File.Exists(flag)) { listo = true; break; }
                }
                if (!listo)
                {
                    MessageBox.Show("Godot no confirmó el guardado. Comprueba que el constructor sigue abierto y vuelve a pulsar.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                // El flag contiene la ruta user:// de la escena recién guardada.
                string guardada = "";
                try { guardada = File.ReadAllText(flag).Trim(); } catch { }
                const string prefijoUser = "user://";
                if (guardada.StartsWith(prefijoUser, StringComparison.OrdinalIgnoreCase))
                    guardada = Path.Combine(ruta, guardada.Substring(prefijoUser.Length));
                if (string.IsNullOrEmpty(guardada))
                    guardada = Path.Combine(ruta, "isla_construida.tscn");
                if (!File.Exists(guardada))
                {
                    MessageBox.Show("Godot confirmó el guardado, pero la escena no aparece en disco. Vuelve a intentarlo.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                MessageBox.Show("La construcción se añadirá a tu isla. Si estás en la oficina, entra al mundo.",
                    "Construcción", MessageBoxButton.OK, MessageBoxImage.Information);
                // Al cerrar el constructor se vuelve al mundo y se ve la pieza.
                CerrarConstructorGodot();
            }
            catch (Exception ex)
            {
                MessageBox.Show($"No se pudo aplicar la construcción:\n{ex.Message}",
                    "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        private void CerrarConstructorGodot()
        {
            try { _constructorHost?.StopGodot(); } catch { }
            _constructorHost = null;
            ContenedorEditor.Child = null;
            PanelConstructorEditor.Visibility = Visibility.Collapsed;
            ContenedorGodotMain.Visibility = Visibility.Visible;
            try { _godotHostMain?.ActivateGodotFocus(); } catch { }
        }

        /// <summary>
        /// Abre la oficina de LucIA mostrando también el avatar del jugador.
        /// </summary>
        private void AbrirOficinaConAvatar()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                Directory.CreateDirectory(ruta);
                File.WriteAllText(Path.Combine(ruta, "abrir_oficina_avatar.flag"), "1");
                Log("[Lucía 3D] Oficina con avatar solicitada.");
            }
            catch (Exception ex)
            {
                Log($"[Lucía 3D] No se pudo marcar la oficina con avatar: {ex.Message}");
            }
            AbrirOficinaLucia();
        }

        /// <summary>
        /// Lleva a LucIA a la isla del jugador. Godot lee el flag al entrar.
        /// </summary>
        private void InvitarLuciaIsla()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                Directory.CreateDirectory(ruta);
                File.WriteAllText(Path.Combine(ruta, "invitar_lucia.flag"), "1");
                Log("[Lucía 3D] Invitación a la isla solicitada.");
            }
            catch (Exception ex)
            {
                Log($"[Lucía 3D] No se pudo marcar la invitación: {ex.Message}");
            }
            if (_godotHostMain != null) ReiniciarMotor3D();
            else EntrarAlMetaverso();
        }

        private void IniciarGodotMain()
        {
            if (_godotHostMain != null) return;
            // Pequeño retraso para asegurar que el panel ya tiene tamaño real
            Dispatcher.InvokeAsync(async () =>
            {
                try
                {
                    string godotExe   = GodotConfig.GetGodotExePath();
                    string projectDir = GodotConfig.GetProjectPath();
                    string scenePath  = GodotConfig.GetScenePath();
                    string mainPack   = GodotConfig.GetMainPackPath();

                    // ── v2.9.4: si el árbol de desarrollo activo existe, cargamos SIEMPRE desde fuente
                    // para que los cambios en los scripts GDScript surtan efecto (nunca el wvp3d.pck viejo).
                    string? srcActivo = GodotConfig.SrcActivo();
                    string srcProjectDir = string.IsNullOrWhiteSpace(srcActivo)
                        ? ""
                        : System.IO.Path.Combine(srcActivo, "MTBGT", "WoldVirtualP2P3D");
                    if (!string.IsNullOrWhiteSpace(srcProjectDir)
                        && System.IO.File.Exists(System.IO.Path.Combine(srcProjectDir, "project.godot")))
                    {
                        projectDir = srcProjectDir;
                        mainPack   = "";   // nunca cargar el PCK empaquetado en versiones anteriores
                        // Buscar el Godot del árbol de desarrollo (si está disponible)
                        string? godotSrc = System.IO.Path.Combine(srcActivo!, "..", "Servidor3D", AppExtractor.NombreMotorWin);
                        if (!System.IO.File.Exists(godotSrc))
                            godotSrc = System.IO.Path.Combine(srcActivo!, "VSC#", "Servidor3D", AppExtractor.NombreMotorWin);
                        if (System.IO.File.Exists(godotSrc ?? ""))
                            godotExe = godotSrc!;
                        string? envGodot = System.Environment.GetEnvironmentVariable("WVP_GODOT_EXE");
                        if (!string.IsNullOrWhiteSpace(envGodot) && System.IO.File.Exists(envGodot))
                            godotExe = envGodot;
                    }

#if GODOT_SOURCE_PREVIEW
                    // Esta configuración solo se usa en la vista previa de
                    // desarrollo. Carga el árbol Godot activo, nunca un PCK
                    // antiguo empacado dentro de una actualización publicada.
                    if (!string.IsNullOrWhiteSpace(srcActivo))
                        projectDir = System.IO.Path.Combine(srcActivo, "MTBGT", "WoldVirtualP2P3D");
                    mainPack = "";
                    string? godotPreview = Environment.GetEnvironmentVariable("WVP_GODOT_EXE");
                    if (!string.IsNullOrWhiteSpace(godotPreview) && File.Exists(godotPreview))
                        godotExe = godotPreview;
                    else
                    {
                        string godotFuente = Path.Combine(
                            Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                            "Desktop", "AreaDeTrabajo", AppExtractor.NombreMotorWin);
                        if (File.Exists(godotFuente)) godotExe = godotFuente;
                    }
#endif

                    // Guardar p2p_session.json para que Godot siempre lo tenga accesible
                    GuardarP2PSessionConfig();

                    // Cuota por ubicación (F9): dejar la firma SMTPLC en user:// antes
                    // de que Godot arranque, para que su recepción la envíe en el alta.
                    await GuardarUbicacionSmtplcAsync();

                    // La escena principal SIEMPRE es res://WoldVirtual3DP2P.tscn.
                    // Esta escena ya integra la Sede de la DAO (IslaUnicaLucIA) y el mundo P2P
                    // (ISLA3Dblock / ChunkManager). En ella todos los vecinos se ven en la DAO
                    // y pueden moverse entre la DAO y sus islas sin desconexión.
                    scenePath = GodotConfig.GetScenePath();

                    string userArgs = "--dao-lobby";
#if GODOT_SOURCE_PREVIEW
                    userArgs += " --dao-preview";
#endif
                    string rolLog = "";
                    // Tras una migración (o reinicio del túnel) el anfitrión raíz somos
                    // nosotros: si el destino resuelto es nuestro propio túnel público no
                    // se arranca Godot como cliente de sí mismo (se quedaría sin isla).
                    string destinoInvitacion = !string.IsNullOrWhiteSpace(_hostSesionUrl)
                        ? _hostSesionUrl
                        : _urlAmigoPendiente;
                    bool invitacionEsPropia =
                        TryParseConnectionTarget(destinoInvitacion, out string hostInvitacion, out _) &&
                        EsTunelPublicoPropio(hostInvitacion, _urlPublica);
                    if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente) && !invitacionEsPropia)
                    {
                        // Todos los invitados convergen en el anfitrión raíz. Un enlace
                        // reenviado por un invitado es `<portal del invitado>?host=<raíz>`;
                        // conectarse al portal del invitado no funciona (su 8911 no
                        // escucha) y dejaría al tercer usuario fuera de la sesión.
                        string destino = destinoInvitacion;
                        // El túnel exige la invitación de la sesión en el handshake WebSocket.
                        string peerUrl = UrlTunelConInvitacion(destino);
                        if (TryParseConnectionTarget(destino, out string targetHost, out int targetPort))
                        {
                            // Inyectar rol explícito de cliente hacia el destino remoto
                            userArgs += $" --client --ip={targetHost} --port={targetPort} --peer-url=\"{peerUrl}\"";
                            rolLog = $"[Visor3D -> Godot] Rol: CLIENTE_REMOTO -> {targetHost}:{targetPort} (peer-url={Visor3D.RedP2P.UrlSesion.RedactarInvitacion(peerUrl)})";
                            if (!destino.Equals(_urlAmigoPendiente, StringComparison.OrdinalIgnoreCase))
                            {
                                rolLog += $" | raíz de la sesión; el enlace apuntaba a {Visor3D.RedP2P.UrlSesion.RedactarInvitacion(_urlAmigoPendiente)}";
                            }
                            Console.WriteLine($"[Visor3D -> Godot] Parámetros inyectados: {Visor3D.RedP2P.UrlSesion.RedactarInvitacion(userArgs)}");
                            System.Diagnostics.Debug.WriteLine($"[Visor3D -> Godot] Parámetros inyectados: {Visor3D.RedP2P.UrlSesion.RedactarInvitacion(userArgs)}");

                            if (!EsIpLiteral(targetHost))
                            {
                                // Ya no hay ENet: el motor usa WebSocket sobre el túnel (TCP 8911),
                                // así que un nombre de host es un destino válido.
                                Console.WriteLine($"[Visor3D -> Godot] Destino por túnel/URL: {targetHost}:{targetPort} (WebSocket TCP 8911).");
                                System.Diagnostics.Debug.WriteLine($"[Visor3D -> Godot] Destino por túnel/URL: {targetHost}:{targetPort} (WebSocket TCP 8911).");
                            }
                        }
                        else
                        {
                            userArgs += $" --peer-url=\"{peerUrl}\"";
                            rolLog = $"[Visor3D -> Godot] Rol: CLIENTE_REMOTO (URL sin parsear: {Visor3D.RedP2P.UrlSesion.RedactarInvitacion(peerUrl)})";
                            Console.WriteLine($"[Visor3D -> Godot] Parámetros inyectados (URL sin parsear): {Visor3D.RedP2P.UrlSesion.RedactarInvitacion(userArgs)}");
                            System.Diagnostics.Debug.WriteLine($"[Visor3D -> Godot] Parámetros inyectados (URL sin parsear): {Visor3D.RedP2P.UrlSesion.RedactarInvitacion(userArgs)}");
                        }
                    }
                    else
                    {
                        rolLog = "[Visor3D -> Godot] Rol: SERVIDOR_LOCAL / modo local por defecto (sin destino remoto).";
                        Console.WriteLine("[Visor3D -> Godot] Sin destino remoto previo. Modo autónomo/local por defecto.");
                        System.Diagnostics.Debug.WriteLine("[Visor3D -> Godot] Sin destino remoto previo. Modo autónomo/local por defecto.");

                        // Somos el anfitrión (LucIA): mostrar IP LAN y levantar túnel efímero público automáticamente
                        MostrarDireccionAnfitrion();
                        _ = EstablecerTunelEfimeroAsync();
                    }
                    Console.WriteLine(rolLog);
                    System.Diagnostics.Debug.WriteLine(rolLog);

                    _godotHostMain = new GodotHwndHost(godotExe, projectDir, scenePath, userArgs, mainPack);
                    _godotHostMain.GodotExited += OnGodotExited;
                    ContenedorGodotMain.Children.Clear();
                    ContenedorGodotMain.Children.Add(_godotHostMain);
                    BtnReiniciar3D.Visibility = Visibility.Collapsed;
                }
                catch (Exception ex)
                {
                    MessageBox.Show($"No se pudo incrustar la escena 3D:\n{ex.Message}",
                                    "Aviso", MessageBoxButton.OK, MessageBoxImage.Warning);
                }
            }, System.Windows.Threading.DispatcherPriority.Loaded);
        }

        /// <summary>El proceso de Godot terminó por su cuenta: avisar y ofrecer reinicio.</summary>
        private void OnGodotExited(object? sender, EventArgs e)
        {
            Dispatcher.Invoke(() =>
            {
                BtnReiniciar3D.Visibility = Visibility.Visible;
                TxtEstadoP2P.Text = "⚠️ Motor 3D detenido";
                BordeEstadoP2P.Background = new SolidColorBrush(Color.FromRgb(120, 53, 15));
                Log("[Godot] El proceso del motor 3D terminó.");
            });
        }

        /// <summary>Reincrusta Godot sin cerrar el visor (tras un cierre inesperado).</summary>
        private void ReiniciarMotor3D()
        {
            try { _godotHostMain?.StopGodot(); } catch { }
            ContenedorGodotMain.Children.Clear();
            _godotHostMain = null;
            BtnReiniciar3D.Visibility = Visibility.Collapsed;
            TxtEstadoP2P.Text = "🔄 Reiniciando motor 3D…";
            _ = EstablecerTunelEfimeroAsync();
            IniciarGodotMain();
        }

        /// <summary>Copia al portapapeles versión, estado, rutas y las últimas líneas del log.</summary>
        private async void OnDiagnosticoClicked(object sender, RoutedEventArgs e)
        {
            try
            {
                var sb = new StringBuilder();
                sb.AppendLine($"Wold Virtual P2P 3D v{CurrentVersion}");
                sb.AppendLine($"Windows: {Environment.OSVersion}");
                sb.AppendLine($"Runtime: {AppExtractor.RuntimeDir}");
                sb.AppendLine($"PCK: {File.Exists(AppExtractor.PckPath)} ({TamanoMb(AppExtractor.PckPath)} MB)");
                sb.AppendLine($"Godot: {File.Exists(AppExtractor.GodotExePath)}");
                sb.AppendLine($"Estado: {TxtEstadoP2P.Text}");
                sb.AppendLine($"Logs: {VisorLog.Carpeta}");
                sb.AppendLine("---- log (últimas 40 líneas) ----");
                sb.AppendLine(VisorLog.Cola(40));

                if (!CopiarAlPortapapeles(sb.ToString())) return;

                string previo = TxtEstadoP2P.Text;
                TxtEstadoP2P.Text = "🩺 Diagnóstico copiado";
                await Task.Delay(3000);
                if (TxtEstadoP2P.Text.StartsWith("🩺")) TxtEstadoP2P.Text = previo;
            }
            catch (Exception ex)
            {
                VisorLog.Error("No se pudo copiar el diagnóstico", ex);
            }
        }

        private static string TamanoMb(string path)
        {
            try
            {
                return File.Exists(path)
                    ? (new FileInfo(path).Length / 1048576.0).ToString("0.0")
                    : "0";
            }
            catch { return "?"; }
        }
    }
}

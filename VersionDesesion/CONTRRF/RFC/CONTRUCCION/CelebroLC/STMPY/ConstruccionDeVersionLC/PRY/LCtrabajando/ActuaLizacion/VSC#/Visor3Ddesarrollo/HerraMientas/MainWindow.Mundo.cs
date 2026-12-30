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

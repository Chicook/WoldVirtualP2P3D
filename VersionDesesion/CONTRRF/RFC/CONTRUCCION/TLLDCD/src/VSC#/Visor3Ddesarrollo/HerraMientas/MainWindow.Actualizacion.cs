using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Effects;
using Visor3D.Update;

namespace Visor3D
{
    // ExtraÃ­do de MainWindow.xaml.cs (R-05): actualizador OTA de la UI
    // (pulso, estados, descarga y aplicaciÃ³n). Movimiento mecÃ¡nico.
    public partial class MainWindow : Window
    {
        private async Task CheckUpdatesAsync()
        {
            Log("Iniciando CheckUpdatesAsync...");
            Dispatcher.Invoke(MostrarActualizadorBuscando);

            try
            {
                Log($"VersiÃ³n local: {CurrentVersion}");
                var checker = new UpdateChecker();
                _updateInfo = await checker.CheckForUpdateAsync(CurrentVersion);

                var info = _updateInfo;
                if (info != null)
                {
                    Log($"Â¡ActualizaciÃ³n encontrada!: {info.TagName} ({info.Version})");
                    Dispatcher.Invoke(() => MostrarActualizadorDisponible(info));
                }
                else
                {
                    Log("Sistema al dÃ­a.");
                    Dispatcher.Invoke(MostrarActualizadorAlDia);
                }
            }
            catch (Exception ex)
            {
                Log($"Error crÃ­tico: {ex.Message}");
                Dispatcher.Invoke(() => MostrarActualizadorError("No se pudo comprobar si hay actualizaciones."));
            }
        }

        // â”€â”€ Estados del botÃ³n de actualizaciÃ³n â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        // El botÃ³n vive SIEMPRE dentro de la barra de sesiÃ³n: es zona WPF pura,
        // fuera del HwndHost de Godot, asÃ­ que se ve y recibe clics siempre.

        private static SolidColorBrush Pincel(byte r, byte g, byte b)
        {
            var br = new SolidColorBrush(Color.FromRgb(r, g, b));
            br.Freeze();
            return br;
        }

        private void PararPulso()
        {
            GlowActualizar.BeginAnimation(DropShadowEffect.OpacityProperty, null);
            GlowActualizar.Opacity = 0;
        }

        private void IniciarPulso()
        {
            var pulso = new DoubleAnimation(0.15, 0.85, TimeSpan.FromSeconds(1.6))
            {
                AutoReverse = true,
                RepeatBehavior = new RepeatBehavior(3)
            };
            GlowActualizar.BeginAnimation(DropShadowEffect.OpacityProperty, pulso);
        }

        private void MostrarActualizadorBuscando()
        {
            PararPulso();
            BtnActualizar.IsEnabled = false;
            BtnActualizar.Cursor = System.Windows.Input.Cursors.Wait;
            BtnActualizar.Background = Pincel(0x0F, 0x27, 0x44);
            BtnActualizar.BorderBrush = Pincel(0x1D, 0x3A, 0x5C);
            BtnActualizar.Foreground = Pincel(0x7E, 0xCF, 0xFF);
            IconoDescarga.Visibility = Visibility.Visible;
            IconoAlDia.Visibility = Visibility.Collapsed;
            TxtEtiquetaActualizar.Text = "Buscandoâ€¦";
            TxtProgresoPorcentaje.Visibility = Visibility.Collapsed;
            BarProgreso.Visibility = Visibility.Collapsed;
            BtnActualizar.ToolTip = "Buscando actualizacionesâ€¦";
        }

        private void MostrarActualizadorDisponible(ReleaseInfo info)
        {
            BtnActualizar.IsEnabled = true;
            BtnActualizar.Cursor = System.Windows.Input.Cursors.Hand;
            BtnActualizar.Background = Pincel(0x0B, 0x2A, 0x46);
            BtnActualizar.BorderBrush = Pincel(0x38, 0xBD, 0xF8);
            BtnActualizar.Foreground = Pincel(0xE2, 0xF6, 0xFF);
            IconoDescarga.Visibility = Visibility.Visible;
            IconoAlDia.Visibility = Visibility.Collapsed;
            TxtEtiquetaActualizar.Text = $"Actualizar v{info.Version}";
            TxtProgresoPorcentaje.Visibility = Visibility.Collapsed;
            BarProgreso.Visibility = Visibility.Collapsed;
            BtnActualizar.ToolTip =
                $"Nueva versiÃ³n {info.Version} disponible.\n" +
                $"TamaÃ±o: {info.AssetSize / 1048576.0:0} MB\n" +
                "Haz clic para descargar e instalar.";
            IniciarPulso();
        }

        private void MostrarActualizadorAlDia()
        {
            PararPulso();
            _updateInfo = null;
            BtnActualizar.IsEnabled = true;
            BtnActualizar.Cursor = System.Windows.Input.Cursors.Hand;
            BtnActualizar.Background = Pincel(0x0F, 0x1F, 0x1A);
            BtnActualizar.BorderBrush = Pincel(0x22, 0xC5, 0x5E);
            BtnActualizar.Foreground = Pincel(0x94, 0xA3, 0xB8);
            IconoDescarga.Visibility = Visibility.Collapsed;
            IconoAlDia.Visibility = Visibility.Visible;
            TxtEtiquetaActualizar.Text = "Al dÃ­a";
            TxtProgresoPorcentaje.Visibility = Visibility.Collapsed;
            BarProgreso.Visibility = Visibility.Collapsed;
            BtnActualizar.ToolTip = $"Sistema al dÃ­a (v{CurrentVersion}).\nHaz clic para volver a comprobar.";
        }

        private void MostrarActualizadorDescargando()
        {
            PararPulso();
            BtnActualizar.IsEnabled = true;              // clic = cancelar
            BtnActualizar.Cursor = System.Windows.Input.Cursors.Hand;
            BtnActualizar.Background = Pincel(0x0B, 0x2A, 0x46);
            BtnActualizar.BorderBrush = Pincel(0x38, 0xBD, 0xF8);
            BtnActualizar.Foreground = Pincel(0xE2, 0xF6, 0xFF);
            IconoDescarga.Visibility = Visibility.Visible;
            IconoAlDia.Visibility = Visibility.Collapsed;
            TxtEtiquetaActualizar.Text = "Descargandoâ€¦";
            TxtProgresoPorcentaje.Text = "0 %";
            TxtProgresoPorcentaje.Visibility = Visibility.Visible;
            FijarProgreso(0);
            BarProgreso.Visibility = Visibility.Visible;
            BtnActualizar.ToolTip = "Descargando la actualizaciÃ³nâ€¦\nHaz clic para cancelar.";
        }

        private void FijarProgreso(double porcentaje)
        {
            double pct = Math.Clamp(porcentaje, 0, 100);
            ColProgreso.Width = new GridLength(pct, GridUnitType.Star);
            ColResto.Width = new GridLength(Math.Max(0.001, 100 - pct), GridUnitType.Star);
        }

        private void MostrarActualizadorError(string mensaje)
        {
            PararPulso();
            _descargandoActualizacion = false;
            BtnActualizar.IsEnabled = true;
            BtnActualizar.Cursor = System.Windows.Input.Cursors.Hand;
            BtnActualizar.Background = Pincel(0x2A, 0x12, 0x15);
            BtnActualizar.BorderBrush = Pincel(0xF8, 0x71, 0x71);
            BtnActualizar.Foreground = Pincel(0xFC, 0xA5, 0xA5);
            IconoDescarga.Visibility = Visibility.Visible;
            IconoAlDia.Visibility = Visibility.Collapsed;
            TxtEtiquetaActualizar.Text = "Reintentar";
            TxtProgresoPorcentaje.Visibility = Visibility.Collapsed;
            BarProgreso.Visibility = Visibility.Collapsed;
            BtnActualizar.ToolTip = mensaje;
            Log($"[Error updater] {mensaje}");
        }

        private async void OnActualizarClicked(object sender, RoutedEventArgs e)
        {
            // Durante la descarga, el clic cancela (el .part se conserva para reanudar).
            if (_descargandoActualizacion)
            {
                _ctsDescarga?.Cancel();
                return;
            }

            // Sin actualizaciÃ³n pendiente, el clic sirve para volver a comprobar.
            if (_updateInfo == null)
            {
                _ = CheckUpdatesAsync();
                return;
            }

            var info = _updateInfo;

            try
            {
                _descargandoActualizacion = true;
                MostrarActualizadorDescargando();

                // Progreso: barra de 2 px en el borde inferior de la barra + % en el pill.
                var progreso = new Progress<DownloadProgress>(p =>
                {
                    FijarProgreso(p.Percentage);
                    TxtProgresoPorcentaje.Text = $"{p.Percentage:0} %";
                });

                _ctsDescarga?.Dispose();
                _ctsDescarga = new CancellationTokenSource();

                var downloader = new UpdateDownloader();
                bool success = await downloader.DownloadAsync(info, progreso, _ctsDescarga.Token);

                if (_ctsDescarga.IsCancellationRequested)
                {
                    _descargandoActualizacion = false;
                    MostrarActualizadorDisponible(info);
                    return;
                }

                if (!success)
                {
                    MostrarActualizadorError(downloader.LastError ??
                        "No se pudo descargar la actualizaciÃ³n. Pulsa Â«ReintentarÂ».");
                    return;
                }

                FijarProgreso(100);
                TxtProgresoPorcentaje.Text = "100 %";
                TxtEtiquetaActualizar.Text = "Reiniciandoâ€¦";
                BtnActualizar.IsEnabled = false;
                _descargandoActualizacion = false;

                // Delegar el reemplazo del .exe en el script externo y cerrar limpiamente.
                string exeActual = Environment.ProcessPath
                                   ?? Process.GetCurrentProcess().MainModule?.FileName
                                   ?? "";
                bool lanzado = UpdateApplier.ApplyPendingUpdate(exeActual);
                if (!lanzado)
                {
                    MostrarActualizadorError("La actualizaciÃ³n se descargÃ³ pero no pudo aplicarse automÃ¡ticamente.");
                    return;
                }

                Application.Current.Shutdown();
            }
            catch (Exception ex)
            {
                MostrarActualizadorError($"Error durante la actualizaciÃ³n: {ex.Message}");
            }
        }
    }
}

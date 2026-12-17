using System;
using System.IO;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media.Imaging;
using System.Reflection;

namespace Visor3D
{
    /// <summary>Ventana inicial: logotipo y botón «Empezar» antes del flujo del visor.</summary>
    public partial class InicioWindow : Window
    {
        public InicioWindow()
        {
            InitializeComponent();

            try
            {
                // El logo viaja como recurso embebido del ensamblado.
                using var flujo = Assembly.GetExecutingAssembly()
                    .GetManifestResourceStream("Visor3D.Assets.logo_inicio.png");
                if (flujo != null)
                {
                    var imagen = new BitmapImage();
                    imagen.BeginInit();
                    imagen.StreamSource = flujo;
                    imagen.CacheOption = BitmapCacheOption.OnLoad;
                    imagen.EndInit();
                    Logo.Source = imagen;
                }
            }
            catch
            {
                var rutaLogo = Path.Combine(AppContext.BaseDirectory, "Assets", "logo_inicio.png");
                if (File.Exists(rutaLogo))
                {
                    try
                    {
                        var imagen = new BitmapImage();
                        imagen.BeginInit();
                        imagen.UriSource = new Uri(rutaLogo, UriKind.Absolute);
                        imagen.CacheOption = BitmapCacheOption.OnLoad;
                        imagen.EndInit();
                        Logo.Source = imagen;
                    }
                    catch
                    {
                        // Sin logo: la ventana sigue siendo funcional.
                    }
                }
            }

            MouseLeftButtonDown += (_, _) =>
            {
                try { DragMove(); } catch { }
            };
        }

        private void BtnEmpezar_Click(object sender, RoutedEventArgs e)
        {
            DialogResult = true;
            Close();
        }

        private void Cerrar_Click(object sender, RoutedEventArgs e)
        {
            DialogResult = false;
            Close();
        }
    }
}

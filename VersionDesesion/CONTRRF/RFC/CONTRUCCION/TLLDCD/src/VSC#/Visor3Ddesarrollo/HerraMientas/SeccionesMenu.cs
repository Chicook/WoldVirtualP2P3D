// SeccionesMenu.cs
// Partial class auxiliar para el menÃº desplegable "â˜° Secciones â–¾" de la barra superior.
// Enruta los clics de los botones del Popup al handler original del code-behind.
//
// IMPORTANTE: Este archivo debe estar en el mismo namespace que MainWindow.xaml.cs
//             y compilarse junto con Ã©l (mismo proyecto).

using System.Windows;
using System.Windows.Controls;

namespace Visor3D
{
    public partial class MainWindow
    {
        // â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        //  Apertura / cierre del Popup
        // â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

        private void BtnSecciones_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = !PopupSecciones.IsOpen;
        }

        // â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        //  Enrutadores: cierran el popup y delegan al handler original
        // â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

        private void BtnSecciones_VolverLucia_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            // Reutiliza el mismo handler que tiene BtnVolverLucia en el code-behind principal.
            // Si el handler original es un evento Click enlazado por XAML, invocarlo asÃ­:
            BtnVolverLucia.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        }

        private void BtnSecciones_OficinaAvatar_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            BtnOficinaAvatar.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        }

        private void BtnSecciones_InvitarLucia_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            BtnInvitarLucia.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        }

        private void BtnSecciones_Construir_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            BtnConstruir.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        }

        private async void BtnSecciones_ReiniciarConexion_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            await ReiniciarConexionAsync();
        }

        /// <summary>
        /// Reconstruye el tÃºnel pÃºblico y renueva la invitaciÃ³n de la sesiÃ³n:
        /// derriba el tÃºnel vivo, lo vuelve a levantar y copia el enlace nuevo
        /// al portapapeles. Sirve tanto si el tÃºnel se cayÃ³ como si se quiere
        /// invalidar un enlace ya compartido con un amigo.
        /// </summary>
        private async Task ReiniciarConexionAsync()
        {
            // Guarda contra reentrada: reconstruir el túnel es una operación pesada
            // y un doble clic (o un reintento) podría levantar dos túneles a la vez.
            if (_reiniciandoConexion) return;
            _reiniciandoConexion = true;
            try
            {
                Log("[Secciones] Reiniciando el tÃºnel pÃºblico y la invitaciÃ³n de la sesiÃ³nâ€¦");
                DetenerTunelWebNodo();
                await EstablecerTunelEfimeroAsync();

                string url = !string.IsNullOrWhiteSpace(_urlPublica)
                    ? _urlPublica
                    : (App.WebNodo.PublicTunnelUrl
                       ?? (_p2pServicio != null ? _p2pServicio.UrlPublicaPropia : null)
                       ?? "");
                if (string.IsNullOrWhiteSpace(url))
                {
                    Log($"[Secciones] No se pudo renovar la conexiÃ³n. {_ultimoErrorTunelPublico}".Trim());
                    return;
                }

                Dispatcher.Invoke(() =>
                {
                    MostrarEnlacePublico(url);
                    try { Clipboard.SetText(_enlaceCompartible); }
                    catch { /* intencional: copiar la invitaciÃ³n al portapapeles; best-effort */ }
                });
            }
            catch (Exception ex)
            {
                Log($"[Secciones] Error al reiniciar la conexiÃ³n: {ex.Message}");
            }
            finally
            {
                _reiniciandoConexion = false;
            }
        }

        private void BtnSecciones_Chat_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            AlternarPanelChat();
        }

        private void BtnSecciones_Log_Click(object sender, RoutedEventArgs e)
        {
            PopupSecciones.IsOpen = false;
            OnDiagnosticoClicked(sender, e);
        }
    }
}

        private void VigilarCaidaTunel(Process proceso)
        {
            proceso.EnableRaisingEvents = true;
            proceso.Exited += (_, _) =>
            {
                try
                {
                    Dispatcher.BeginInvoke(new Action(async () =>
                    {
                        if (!ReferenceEquals(_tunnelProcess, proceso)) return;

                        _tunnelProcess = null;
                        TunnelProcessRegistry.Olvidar(TunelWebNodoSlot);
                        App.WebNodo.PublicTunnelUrl = null;
                        _urlPublica = "";
                        _enlaceCompartible = "";
                        if (string.IsNullOrWhiteSpace(_urlAmigoPendiente)) _hostSesionUrl = "";
                        BtnWebNodo.Content = "🌐 WebNodo";
                        BtnWebNodo.ToolTip = "El túnel se desconectó; se está intentando reconectar.";
                        BtnWebNodo.ClearValue(System.Windows.Controls.Button.BackgroundProperty);
                        BtnWebNodo.ClearValue(System.Windows.Controls.Button.BorderBrushProperty);
                        TxtEstadoP2P.Text = "🔴 Túnel caído · reintentando conexión…";
                        VisorLog.Warn("[Tunel/Cloudflare] El proceso del túnel terminó; se invalida la invitación y se reintentará.");

                        if (_cerrandoVentana || _reiniciandoConexion) return;
                        await Task.Delay(TimeSpan.FromSeconds(2));
                        if (!_cerrandoVentana && !_reiniciandoConexion)
                            await EstablecerTunelEfimeroAsync();
                    }));
                }
                catch (Exception ex)
                {
                    VisorLog.Error("[Tunel/Cloudflare] No se pudo procesar la caída del túnel.", ex);
                }
            };
        }

        private async Task ReiniciarConexionAsync()
        {
            if (_reiniciandoConexion) return;

            _reiniciandoConexion = true;
            BtnSecciones_ReiniciarConexion.IsEnabled = false;
            BtnSecciones_ReiniciarConexion.Content = "⟳ Reiniciando…";
            TxtEstadoP2P.Text = "🔄 Reiniciando conexión pública…";
            VisorLog.Info("[Tunel/Cloudflare] Reinicio solicitado desde el menú Secciones.");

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

                // El indicador «Reconectando túnel…» pertenece al túnel P2P
                // (puerto 7890), mientras que el enlace WebNodo es otro proceso.
                // Reiniciar ambos evita que el botón solo renueve media conexión.
                if (_p2pServicio != null)
                {
                    TxtEstadoP2P.Text = "🔄 Reiniciando túnel P2P y WebNodo…";
                    await _p2pServicio.ReiniciarTunelAsync();
                }

                await EstablecerTunelEfimeroAsync();

                if (!string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl) &&
                    !string.IsNullOrWhiteSpace(_enlaceCompartible))
                {
                    bool copiado = CopiarAlPortapapeles(_enlaceCompartible);
                    TxtEstadoP2P.Text = copiado
                        ? "🌍 Conexión renovada · invitación copiada"
                        : "🌍 Conexión renovada";
                    BtnSecciones_ReiniciarConexion.ToolTip = copiado
                        ? "Conexión renovada. El nuevo enlace de invitación está en el portapapeles."
                        : "Conexión renovada. No se pudo copiar la invitación al portapapeles.";
                    VisorLog.Info("[Tunel/Cloudflare] Conexión reiniciada correctamente.");
                }
                else if (!string.IsNullOrWhiteSpace(_ultimoErrorTunelPublico))
                {
                    TxtEstadoP2P.Text = $"🔴 No se pudo reiniciar: {_ultimoErrorTunelPublico}";
                    BtnSecciones_ReiniciarConexion.ToolTip = $"No se pudo renovar la conexión: {_ultimoErrorTunelPublico}";
                    VisorLog.Warn($"[Tunel/Cloudflare] El reinicio no generó invitación: {_ultimoErrorTunelPublico}");
                }
                else
                {
                    TxtEstadoP2P.Text = "🔴 No se obtuvo una URL pública; revisa cloudflared y WebNodo.";
                    BtnSecciones_ReiniciarConexion.ToolTip = _ultimoErrorTunelPublico;
                    VisorLog.Warn("[Tunel/Cloudflare] Reinicio completado sin URL pública ni detalle del proveedor.");
                }
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                TxtEstadoP2P.Text = $"🔴 Error al reiniciar conexión: {ex.Message}";
                VisorLog.Error("[Tunel/Cloudflare] Error al reiniciar conexión.", ex);
            }
            finally
            {
                BtnSecciones_ReiniciarConexion.IsEnabled = true;
                BtnSecciones_ReiniciarConexion.Content = "⟳ Reiniciar conexión";
                _reiniciandoConexion = false;
            }
        }

        private static string ResumirErrorTunel(string detalle)
        {
            if (string.IsNullOrWhiteSpace(detalle)) return "Cloudflare no publicó una URL.";

            var dns = Regex.Match(detalle,
                @"lookup\s+([^:\s]+):\s*no such host|no such host.*?lookup\s+([^:\s]+)",
                RegexOptions.IgnoreCase);
            if (dns.Success)
            {
                string host = !string.IsNullOrWhiteSpace(dns.Groups[1].Value)
                    ? dns.Groups[1].Value : dns.Groups[2].Value;
                return $"DNS no resuelve {host}; revisa Internet/DNS y vuelve a intentarlo.";
            }

            if (detalle.Contains("cloudflared.exe", StringComparison.OrdinalIgnoreCase) &&
                detalle.Contains("no se pudo localizar", StringComparison.OrdinalIgnoreCase))
                return "No se encuentra cloudflared.exe en la vista previa.";

            // La salida de cloudflared incluye avisos legales de varias líneas.
            // El detalle completo queda en el log; la interfaz solo enseña el error.
            string[] lineas = detalle.Split(new[] { " | ", Environment.NewLine, "\n" }, StringSplitOptions.RemoveEmptyEntries);
            string relevante = lineas.LastOrDefault(l =>
                l.Contains("error", StringComparison.OrdinalIgnoreCase) ||
                l.Contains("failed", StringComparison.OrdinalIgnoreCase) ||
                l.Contains("no se pudo", StringComparison.OrdinalIgnoreCase)) ?? detalle;
            return relevante.Length > 180 ? relevante[..177] + "…" : relevante.Trim();
        }

        private async Task ValidarSesionInternaAsync()
        {
            try
            {
                var limite = DateTime.UtcNow + TimeSpan.FromSeconds(20);
                bool mundoDisponible = false;
                while (DateTime.UtcNow < limite)
                {
                    if (_cerrandoVentana) break;
                    if (ComprobarPuertoLocalActivo(8911))
                    {
                        mundoDisponible = true;
                        break;
                    }
                    await Task.Delay(250);
                }

                if (!mundoDisponible)
                {
                    EscribirResultadoValidacion(false,
                        "Lucía y la DAO siguen abiertas, pero el mundo P2P anfitrión aún no escucha en 8911.");
                    Dispatcher.Invoke(() => TxtEstadoP2P.Text = "DAO lista; mundo P2P aún iniciando");
                    return;
                }

                string url = !string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl)
                    ? App.WebNodo.PublicTunnelUrl
                    : (_urlPublica ?? "");
                _urlPublica = url;
                EscribirResultadoValidacion(true, "Sesión interna de la DAO anfitriona disponible.");
                Dispatcher.Invoke(() => TxtEstadoP2P.Text = "Lucía y DAO únicas listas; mundo P2P activo");
            }
            catch (Exception ex)
            {
                EscribirResultadoValidacion(false, $"No se pudo validar la sesión interna: {ex.Message}");
                Dispatcher.Invoke(() => TxtEstadoP2P.Text = "No se pudo validar el mundo P2P");
            }
            finally
            {
                _validacionTunelEnCurso = false;
            }
        }

        private static bool ComprobarPuertoLocalActivo(int puerto)
        {
            try
            {
                using var cliente = new System.Net.Sockets.TcpClient();
                var conexion = cliente.ConnectAsync("127.0.0.1", puerto);
                return conexion.Wait(TimeSpan.FromMilliseconds(350)) && cliente.Connected;
            }
            catch
            {
                return false;
            }
        }

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Management;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Input;
using System.Windows.Interop;

namespace Visor3D
{
    /// <summary>
    /// Host Win32 que incrusta Godot 4 dentro de WPF via SetParent.
    /// Gestiona el foco del teclado de forma robusta:
    ///   • <c>ComponentDispatcher.ThreadPreprocessMessage</c>: intercepta
    ///     WM_KEYDOWN/UP globalmente antes de que WPF los procese como
    ///     aceleradores (incluidas las flechas de movimiento del avatar).
    ///   • <c>AttachThreadInput</c>: vincula los threads UI-WPF y Godot usando
    ///     los IDs correctos de ambas ventanas.
    ///   • <c>WndProc</c>: restaura el foco automáticamente cuando la ventana
    ///     contenedora recibe WM_SETFOCUS o clics de ratón.
    /// </summary>
    public class GodotHwndHost : HwndHost
    {
        private IntPtr _childHwnd = IntPtr.Zero;
        private IntPtr _hostHwnd  = IntPtr.Zero;
        private Process? _godotProcess;
        private CancellationTokenSource? _cts;
        private volatile bool _parando;

        /// <summary>Se dispara si el proceso de Godot termina sin que lo hayamos parado nosotros.</summary>
        public event EventHandler? GodotExited;

        private readonly string? _godotExePath;
        private readonly string? _projectPath;
        private readonly string? _scenePath;
        private readonly string? _userArgs;
        private readonly string? _mainPack;
        private readonly bool _editorMode;

        // Flag para el hook global de teclado
        private bool _preprocessHookRegistrado = false;

        public GodotHwndHost(IntPtr childHwnd)
        {
            _childHwnd = childHwnd;
        }

        public GodotHwndHost(string godotExePath, string projectPath, string scenePath = "", string userArgs = "", string? mainPack = null, bool editorMode = false)
        {
            _godotExePath = godotExePath;
            _projectPath  = projectPath;
            _scenePath    = scenePath;
            _userArgs     = userArgs;
            _mainPack     = mainPack;
            _editorMode   = editorMode;
        }

        public IntPtr ChildHwnd => _childHwnd;

        // ──────────────────────────────────────────────────────────────
        // HwndHost overrides
        // ──────────────────────────────────────────────────────────────

        protected override HandleRef BuildWindowCore(HandleRef hwndParent)
        {
            // Crear ventana contenedora Win32 "static"
            _hostHwnd = CreateWindowEx(
                0, "static", "",
                WS_CHILD | WS_VISIBLE | WS_CLIPCHILDREN,
                0, 0, 1, 1,
                hwndParent.Handle,
                IntPtr.Zero, IntPtr.Zero, IntPtr.Zero);

            if (_hostHwnd == IntPtr.Zero)
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());

            this.Focusable = true;

            // ── Registrar hook global de teclado ────────────────────────────
            // Las teclas de flecha son aceleradores WPF y no llegan a
            // TranslateAcceleratorCore. El hook ThreadPreprocessMessage las
            // intercepta antes de cualquier procesamiento WPF.
            if (!_preprocessHookRegistrado)
            {
                ComponentDispatcher.ThreadPreprocessMessage += OnThreadPreprocessMessage;
                _preprocessHookRegistrado = true;
            }

            if (_childHwnd != IntPtr.Zero)
            {
                EmbedChildWindow();
            }
            else if (!string.IsNullOrEmpty(_godotExePath))
            {
                LaunchGodotAsync();
            }

            return new HandleRef(this, _hostHwnd);
        }

        protected override void DestroyWindowCore(HandleRef hwnd)
        {
            // Desregistrar hook para evitar memory leak
            if (_preprocessHookRegistrado)
            {
                ComponentDispatcher.ThreadPreprocessMessage -= OnThreadPreprocessMessage;
                _preprocessHookRegistrado = false;
            }

            _cts?.Cancel();

            if (_hostHwnd != IntPtr.Zero)
            {
                DestroyWindow(_hostHwnd);
                _hostHwnd = IntPtr.Zero;
            }

            StopGodot();
        }

        // ──────────────────────────────────────────────────────────────
        // Hook global de teclado (captura flechas antes de WPF)
        // ──────────────────────────────────────────────────────────────

        /// <summary>
        /// Se llama para CADA mensaje del hilo UI antes de que WPF lo procese.
        /// Si el HwndHost (o Godot) tiene el foco y el mensaje es de teclado,
        /// lo reenviamos a Godot y lo marcamos como handled para que WPF no lo
        /// procese como acelerador (flechas de movimiento del avatar, etc.).
        /// </summary>
        private void OnThreadPreprocessMessage(ref MSG msg, ref bool handled)
        {
            if (handled) return;
            if (_childHwnd == IntPtr.Zero) return;

            // Solo procesar mensajes de teclado
            if (msg.message != WM_KEYDOWN && msg.message != WM_KEYUP &&
                msg.message != WM_SYSKEYDOWN && msg.message != WM_SYSKEYUP)
                return;

            // Comprobar que el foco está en nuestra ventana o en Godot
            IntPtr focusHwnd = GetFocus();
            bool godotTieneFoco = focusHwnd == _childHwnd || focusHwnd == _hostHwnd ||
                                  IsChildOf(_hostHwnd, focusHwnd);

            // Si el foco nativo ya está en Godot, los mensajes deben seguir su
            // curso normal: Windows genera WM_CHAR para el LineEdit del chat.
            if (godotTieneFoco)
                return;

            // Si el usuario escribe en el chat (u otro TextBox WPF), las teclas
            // son para el texto: no deben mover al avatar ni saltar.
            if (Keyboard.FocusedElement is System.Windows.Controls.Primitives.TextBoxBase)
                return;

            // WPF conserva el foco lógico tras usar un control: devolvérselo a
            // Godot para que el siguiente mensaje ya llegue nativo.
            if (IsKeyboardFocusWithin)
                SetFocus(_childHwnd);
        }

        /// <summary>
        /// Genera el WM_CHAR que WPF no traduce al interceptar WM_KEYDOWN.
        /// Sin esto el avatar se mueve pero el LineEdit del chat no recibe letras.
        /// </summary>
        private void ReenviarCaracter(IntPtr virtualKey, IntPtr lParam)
        {
            try
            {
                var estado = new byte[256];
                GetKeyboardState(estado);
                uint scan = (uint)((long)lParam >> 16) & 0xFF;
                var buffer = new StringBuilder(4);
                uint hilo = GetWindowThreadProcessId(_childHwnd, out _);
                IntPtr distribucion = GetKeyboardLayout(hilo);
                int cuantos = ToUnicodeEx((uint)virtualKey, scan, estado, buffer,
                    buffer.Capacity, 0, distribucion);
                if (cuantos > 0)
                    PostMessage(_childHwnd, WM_CHAR, (IntPtr)buffer[0], lParam);
            }
            catch { /* intencional: reenvío de tecla; si falla se ignora */ }
        }

        /// <summary>Devuelve true si <paramref name="child"/> es descendiente de <paramref name="parent"/>.</summary>
        private static bool IsChildOf(IntPtr parent, IntPtr child)
        {
            if (child == IntPtr.Zero || parent == IntPtr.Zero) return false;
            IntPtr current = GetParent(child);
            while (current != IntPtr.Zero)
            {
                if (current == parent) return true;
                current = GetParent(current);
            }
            return false;
        }

        // ──────────────────────────────────────────────────────────────
        // WndProc — restaurar foco en WM_SETFOCUS y clics
        // ──────────────────────────────────────────────────────────────

        protected override IntPtr WndProc(IntPtr hwnd, int msg, IntPtr wParam, IntPtr lParam, ref bool handled)
        {
            switch (msg)
            {
                case WM_SETFOCUS:
                    // La ventana contenedora recibió foco: pasárselo a Godot
                    if (_childHwnd != IntPtr.Zero)
                    {
                        SetFocus(_childHwnd);
                        handled = true;
                    }
                    break;

                case WM_LBUTTONDOWN:
                case WM_RBUTTONDOWN:
                case WM_MBUTTONDOWN:
                    // Cualquier clic dentro del host: restaurar foco a Godot
                    ActivateGodotFocus();
                    break;

                case WM_PARENTNOTIFY:
                {
                    // Los clics sobre el área 3D los recibe directamente el HWND
                    // hijo de Godot; el padre se entera por esta notificación.
                    // Es la vía que devuelve el teclado a Godot tras usar el chat.
                    int evento = (int)(wParam.ToInt64() & 0xFFFF);
                    if (evento == WM_LBUTTONDOWN || evento == WM_RBUTTONDOWN ||
                        evento == WM_MBUTTONDOWN)
                        ActivateGodotFocus();
                    break;
                }
            }

            return base.WndProc(hwnd, msg, wParam, lParam, ref handled);
        }

        // ──────────────────────────────────────────────────────────────
        // Godot process management
        // ──────────────────────────────────────────────────────────────

        /// <summary>
        /// Termina motores Godot de ejecuciones anteriores que quedaron vivos al
        /// morir el visor. Si uno sigue escuchando en el 8911, el mundo nuevo no
        /// puede crear su servidor: no registra isla y el avatar cae al vacío.
        /// Además mantiene bloqueado el .exe del runtime e impide re-extraerlo.
        /// Solo afecta a motores de juego bajo el runtime de este visor (sin --editor).
        /// </summary>
        public static int TerminarMotoresHuerfanos(string godotExePath)
        {
            if (string.IsNullOrEmpty(godotExePath)) return 0;

            string nombre = Path.GetFileName(godotExePath);
            var raices = new List<string>
            {
                Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "WoldVirtualP2P3D", "runtime"),
                Path.GetDirectoryName(AppExtractor.RuntimeDir) ?? ""
            };
            string? custom = Environment.GetEnvironmentVariable("WOLD_RUNTIME_DIR");
            if (!string.IsNullOrWhiteSpace(custom))
                raices.Add(Path.GetDirectoryName(Path.GetFullPath(custom)) ?? "");

            var huerfanos = new List<Process>();
            try
            {
                string consulta = $"SELECT ProcessId, ParentProcessId, ExecutablePath, CommandLine FROM Win32_Process WHERE Name = '{nombre.Replace("'", "''")}'";
                using var buscador = new ManagementObjectSearcher(consulta);
                using var resultados = buscador.Get();
                foreach (ManagementObject mo in resultados)
                {
                    string exe = (mo["ExecutablePath"] as string) ?? "";
                    string cmd = (mo["CommandLine"] as string) ?? "";
                    if (string.IsNullOrEmpty(exe)) continue;

                    string exeFull = Path.GetFullPath(exe);
                    bool esNuestro = string.Equals(exeFull, Path.GetFullPath(godotExePath), StringComparison.OrdinalIgnoreCase);
                    if (!esNuestro)
                    {
                        foreach (string raiz in raices)
                        {
                            if (string.IsNullOrEmpty(raiz)) continue;
                            string raizSep = Path.GetFullPath(raiz).TrimEnd(Path.DirectorySeparatorChar)
                                + Path.DirectorySeparatorChar;
                            if (exeFull.StartsWith(raizSep, StringComparison.OrdinalIgnoreCase))
                            {
                                esNuestro = true;
                                break;
                            }
                        }
                    }
                    if (!esNuestro) continue;

                    // El editor abierto a mano no se toca: solo el motor de juego.
                    if (cmd.Contains("--editor", StringComparison.OrdinalIgnoreCase))

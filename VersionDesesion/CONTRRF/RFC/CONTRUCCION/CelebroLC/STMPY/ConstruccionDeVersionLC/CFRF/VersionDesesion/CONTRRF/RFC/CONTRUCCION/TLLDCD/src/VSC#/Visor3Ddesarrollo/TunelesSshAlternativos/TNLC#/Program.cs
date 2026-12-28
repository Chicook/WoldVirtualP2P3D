#nullable enable
using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Tuneles.Rotacion
{
    internal static class Program
    {
        private static async Task<int> Main(string[] args)
        {
            try { Console.OutputEncoding = System.Text.Encoding.UTF8; } catch { }

            if (args.Length == 0 || args[0] is "-h" or "--help" or "/?")
            {
                Ayuda();
                return 0;
            }

            switch (args[0])
            {
                case "--listar":
                    Listar();
                    return 0;

                case "--auto":
                    return AutoPruebas.Ejecutar();

                case "--ejecutar":
                    int puerto = 8082;
                    if (args.Length > 1 && int.TryParse(args[1], out int p) && p > 0)
                        puerto = p;
                    return await EjecutarAsync(puerto);

                default:
                    Ayuda();
                    return 1;
            }
        }

        private static void Ayuda()
        {
            Console.WriteLine("TNLC · rotación de túneles del visor");
            Console.WriteLine();
            Console.WriteLine("  dotnet run -- --listar          Muestra el catálogo en orden de rotación");
            Console.WriteLine("  dotnet run -- --auto            Ejecuta las autopruebas (sin red)");
            Console.WriteLine("  dotnet run -- --ejecutar <puerto>  Rotación real contra el puerto local");
            Console.WriteLine();
            Console.WriteLine("Variables:");
            Console.WriteLine("  WVP_TUNNEL_PROVIDER=cloudflare|ssh   Fuerza el primer proveedor");
        }

        private static void Listar()
        {
            IReadOnlyList<ProveedorTunel> proveedores = CatalogoTuneles.Predeterminados();

            Console.WriteLine($"{"#",-3} {"Clave",-14} {"Tipo",-12} {"VidaMax",-9} {"Timeout",-8} Ejecutable");
            Console.WriteLine(new string('-', 96));

            for (int i = 0; i < proveedores.Count; i++)
            {
                ProveedorTunel p = proveedores[i];
                string vida = p.VidaMaxima is { } v ? $"{v.TotalMinutes:F0} min" : "—";
                string exe = string.IsNullOrWhiteSpace(p.Ejecutable) ? "(no disponible)" : p.Ejecutable!;

                Console.WriteLine(
                    $"{i + 1,-3} {p.Clave,-14} {p.Tipo,-12} {vida,-9} " +
                    $"{p.TimeoutMs / 1000 + "s",-8} {exe}");
            }

            Console.WriteLine();
            Console.WriteLine("Orden de rotación: Cloudflare → srv.us → Pinggy → localhost.run → serveo.net → zrok");
            Console.WriteLine("Un proveedor que falla 3 veces seguidas entra en cuarentena 10 min.");
        }

        private static async Task<int> EjecutarAsync(int puerto)
        {
            using var cts = new CancellationTokenSource();
            Console.CancelKeyPress += (_, e) =>
            {
                e.Cancel = true;
                cts.Cancel();
            };

            RegistroTunel.TambienConsola = true;

            var rotador = new RotadorTuneles();
            using var supervisor = new SupervisorRotacion(rotador, slot: "webnodo");

            supervisor.UrlPublicada += (slot, url, degradado) =>
                Console.WriteLine($"\n  [{slot}] URL pública: {url}  ({(degradado ? "degradado" : "cloudflare")})\n");

            supervisor.RotacionOcurrida += evt =>
                Console.WriteLine($"  [rotación] {evt.ClaveAnterior} → {evt.ClaveNueva}  ({evt.Causa})");

            supervisor.TunelCaido += (slot, causa) =>
                Console.WriteLine($"  [{slot}] túnel caído: {causa}");

            Console.WriteLine($"Rotando túneles para el puerto local {puerto}. Ctrl+C para salir.");
            await supervisor.EjecutarAsync(puerto, cts.Token);

            Console.WriteLine("Supervisor detenido.");
            return 0;
        }
    }
}

#nullable enable
using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Autopruebas sin red ni procesos externos. Se ejecutan con <c>dotnet run -- --auto</c>.
    /// Comprueban la lógica pura del rotador y la clasificación del health-check.
    /// </summary>
    internal static class AutoPruebas
    {
        private static int _fallos;

        public static int Ejecutar()
        {
            _fallos = 0;

            ProbarOrdenDelCatalogo();
            ProbarRotacionYCuarentena();
            ProbarRenovacionPorTiempo();
            ProbarJitter();
            ProbarClasificacionSalud();

            Console.WriteLine();
            if (_fallos == 0)
            {
                Console.WriteLine("OK: todas las autopruebas pasaron.");
                return 0;
            }

            Console.WriteLine($"FALLOS: {_fallos}.");
            return 1;
        }

        private static void ProbarOrdenDelCatalogo()
        {
            var claves = new List<string>();
            foreach (ProveedorTunel p in CatalogoTuneles.Predeterminados()) claves.Add(p.Clave);

            string esperado = string.Join("|",
                CatalogoTuneles.ClaveCloudflare,
                CatalogoTuneles.ClaveSrvUs,
                CatalogoTuneles.ClavePinggy,
                CatalogoTuneles.ClaveLocalhostRun,
                CatalogoTuneles.ClaveServeo,
                CatalogoTuneles.ClaveZrok);

            Comprobar(string.Join("|", claves) == esperado,
                $"orden del catálogo: {string.Join("|", claves)}");
        }

        private static void ProbarRotacionYCuarentena()
        {
            DateTimeOffset ahora = new(2026, 12, 13, 12, 0, 0, TimeSpan.Zero);
            Func<DateTimeOffset> reloj = () => ahora;

            var rotador = new RotadorTuneles(reloj: reloj);

            // Primer proveedor.
            ProveedorTunel? primero = rotador.Siguiente(null);
            Comprobar(primero?.Clave == CatalogoTuneles.ClaveCloudflare,
                "Siguiente(null) devuelve Cloudflare");

            // Tras un fallo avanza al siguiente, pero sin cuarentena todavía.
            bool cuarentena1 = rotador.RegistrarFallo(CatalogoTuneles.ClaveCloudflare, "test");
            ProveedorTunel? segundo = rotador.Siguiente(CatalogoTuneles.ClaveCloudflare);

            Comprobar(!cuarentena1, "1 fallo no entra en cuarentena");
            Comprobar(segundo?.Clave == CatalogoTuneles.ClaveSrvUs,
                $"tras fallo de Cloudflare se prueba srv.us (fue {segundo?.Clave})");
            Comprobar(!rotador.EnCuarentena(CatalogoTuneles.ClaveCloudflare),
                "Cloudflare sigue disponible tras 1 fallo");

            // Dos fallos más: al tercero entra en cuarentena.
            rotador.RegistrarFallo(CatalogoTuneles.ClaveCloudflare, "test2");
            bool cuarentena3 = rotador.RegistrarFallo(CatalogoTuneles.ClaveCloudflare, "test3");

            Comprobar(cuarentena3, "3 fallos seguidos → cuarentena");
            Comprobar(rotador.EnCuarentena(CatalogoTuneles.ClaveCloudflare),
                "Cloudflare está en cuarentena");

            ProveedorTunel? saltado = rotador.Siguiente(null);
            Comprobar(saltado?.Clave == CatalogoTuneles.ClaveSrvUs,
                "en cuarentena, Cloudflare se salta y empieza srv.us");

            Comprobar(rotador.Instantaneas()[0].Estado == EstadoProveedor.Cuarentena,
                "la instantánea muestra Cloudflare en cuarentena");

            // Al pasar la cuarentena vuelve a estar disponible.
            ahora = ahora.AddMinutes(11);
            Comprobar(!rotador.EnCuarentena(CatalogoTuneles.ClaveCloudflare),
                "tras 11 min la cuarentena expira");
            Comprobar(rotador.Siguiente(null)?.Clave == CatalogoTuneles.ClaveCloudflare,
                "Cloudflare vuelve a ser el primero");
        }

        private static void ProbarRenovacionPorTiempo()
        {
            DateTimeOffset ahora = new(2026, 12, 13, 12, 0, 0, TimeSpan.Zero);
            Func<DateTimeOffset> reloj = () => ahora;

            var rotador = new RotadorTuneles(reloj: reloj);
            DateTimeOffset inicio = ahora;

            ahora = inicio.AddMinutes(50);
            Comprobar(!rotador.DebeRenovar(CatalogoTuneles.ClavePinggy, inicio),
                "Pinggy no se renueva a los 50 min");

            ahora = inicio.AddMinutes(55);
            Comprobar(rotador.DebeRenovar(CatalogoTuneles.ClavePinggy, inicio),
                "Pinggy se renueva a los 55 min");

            Comprobar(!rotador.DebeRenovar(CatalogoTuneles.ClaveSrvUs, inicio),
                "srv.us no tiene renovación por tiempo");
        }

        private static void ProbarJitter()
        {
            for (int i = 0; i < 200; i++)
            {
                int v = Tiempo.ConJitter(10, 0.2);
                if (v < 8 || v > 12)
                {
                    Comprobar(false, $"jitter fuera de rango: {v}");
                    return;
                }
            }

            Comprobar(true, "jitter de 10 s dentro de ±20 %");
        }

        private static void ProbarClasificacionSalud()
        {
            using (var ok = new VerificadorSalud(handler: new ManejadorFalso(HttpStatusCode.OK)))
            {
                ResultadoSalud r = ok.ComprobarAsync("https://ejemplo.test", CancellationToken.None)
                    .GetAwaiter().GetResult();
                Comprobar(r.Ok && r.Motivo == "ok", "200 → salud ok");
            }

            using (var limite = new VerificadorSalud(handler: new ManejadorFalso(HttpStatusCode.TooManyRequests)))
            {
                ResultadoSalud r = limite.ComprobarAsync("https://ejemplo.test", CancellationToken.None)
                    .GetAwaiter().GetResult();
                Comprobar(!r.Ok && r.Motivo == "limite-429", "429 → límite de Cloudflare");
            }

            using (var caido = new VerificadorSalud(handler: new ManejadorFalso(HttpStatusCode.BadGateway)))
            {
                ResultadoSalud r = caido.ComprobarAsync("https://ejemplo.test", CancellationToken.None)
                    .GetAwaiter().GetResult();
                Comprobar(!r.Ok && r.Motivo == "servidor-502", "502 → fallo de túnel");
            }

            using (var protegido = new VerificadorSalud(handler: new ManejadorFalso(HttpStatusCode.Forbidden)))
            {
                ResultadoSalud r = protegido.ComprobarAsync("https://ejemplo.test", CancellationToken.None)
                    .GetAwaiter().GetResult();
                Comprobar(r.Ok && r.Motivo == "protegido", "403 → túnel vivo");
            }
        }

        private static void Comprobar(bool condicion, string descripcion)
        {
            if (condicion)
            {
                Console.WriteLine($"  ok   · {descripcion}");
            }
            else
            {
                _fallos++;
                Console.WriteLine($"  FALLO· {descripcion}");
            }
        }

        private sealed class ManejadorFalso : HttpMessageHandler
        {
            private readonly HttpStatusCode _codigo;
            public ManejadorFalso(HttpStatusCode codigo) => _codigo = codigo;

            protected override Task<HttpResponseMessage> SendAsync(
                HttpRequestMessage request, CancellationToken cancellationToken)
                => Task.FromResult(new HttpResponseMessage(_codigo));
        }
    }
}

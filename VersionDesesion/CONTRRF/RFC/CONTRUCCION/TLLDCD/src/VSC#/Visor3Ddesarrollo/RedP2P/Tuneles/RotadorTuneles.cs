using System;
using System.Collections.Generic;
using System.Linq;

namespace Visor3D.RedP2P.Tuneles
{
    /// <summary>
    /// Decide qué proveedor toca y cuándo entra en cuarentena. Porta el <c>RotadorTuneles</c>
    /// de TNLC# sobre el catálogo vivo (<see cref="CatalogoProveedoresTunel"/>).
    ///
    /// No lanza procesos ni hace HTTP: es lógica pura y comprobable con un reloj falso.
    /// El supervisor le informa de fallos y éxitos; el rotador mantiene el orden, los
    /// contadores y las cuarentenas.
    /// </summary>
    public sealed class RotadorTuneles
    {
        private sealed class EstadoInterno
        {
            public int FallosSeguidos;
            public DateTimeOffset? CuarentenaHasta;
            public int Rotaciones;
            public DateTimeOffset? UltimoExito;
            public DateTimeOffset? UltimoFallo;
            public string? UltimaCausa;
        }

        private readonly ProveedorTunel[] _proveedores;
        private readonly Dictionary<string, EstadoInterno> _estado;
        private readonly Func<DateTimeOffset> _reloj;
        private readonly object _sync = new();
        private string? _claveActiva;

        /// <param name="proveedores">Catálogo en orden; si es null se usa el catálogo vivo.</param>
        /// <param name="reloj">Reloj inyectable (pruebas). Por defecto UTC real.</param>
        public RotadorTuneles(
            IEnumerable<ProveedorTunel>? proveedores = null,
            Func<DateTimeOffset>? reloj = null)
        {
            _proveedores = (proveedores ?? CatalogoProveedoresTunel.ObtenerCandidatos()).ToArray();
            _reloj = reloj ?? (() => DateTimeOffset.UtcNow);

            _estado = new Dictionary<string, EstadoInterno>(StringComparer.OrdinalIgnoreCase);
            foreach (ProveedorTunel p in _proveedores)
            {
                if (!_estado.ContainsKey(p.Clave))
                    _estado[p.Clave] = new EstadoInterno();
            }
        }

        /// <summary>Catálogo en orden de rotación.</summary>
        public IReadOnlyList<ProveedorTunel> Proveedores => _proveedores;

        /// <summary>
        /// Devuelve el siguiente proveedor disponible en orden circular, saltando cuarentenas.
        /// Si <paramref name="claveActual"/> se indica, empieza a buscar después de él.
        /// Devuelve <c>null</c> si todos están en cuarentena.
        /// </summary>
        public ProveedorTunel? Siguiente(string? claveActual = null)
        {
            lock (_sync)
            {
                DateTimeOffset ahora = _reloj();
                int inicio = 0;

                if (claveActual is not null)
                {
                    int idx = IndexOf(claveActual);
                    if (idx >= 0) inicio = idx + 1;
                }

                for (int i = 0; i < _proveedores.Length; i++)
                {
                    ProveedorTunel p = _proveedores[(inicio + i) % _proveedores.Length];
                    EstadoInterno e = _estado[p.Clave];
                    NormalizarCuarentena(e, ahora);

                    if (e.CuarentenaHasta is { } hasta && hasta > ahora) continue;
                    return p;
                }

                return null;
            }
        }

        /// <summary>Busca un proveedor por clave sin aplicar cuarentena (para renovar el mismo).</summary>
        public ProveedorTunel? PorClave(string clave)
        {
            if (string.IsNullOrWhiteSpace(clave)) return null;
            return _proveedores.FirstOrDefault(
                p => string.Equals(p.Clave, clave, StringComparison.OrdinalIgnoreCase));
        }

        /// <summary>
        /// Registra un fallo observable. Devuelve <c>true</c> si el proveedor acaba de entrar
        /// en cuarentena (alcanzó <see cref="ProveedorTunel.UmbralFallos"/>).
        /// </summary>
        public bool RegistrarFallo(string clave, string causa)
        {
            lock (_sync)
            {
                if (!_estado.TryGetValue(clave, out EstadoInterno? e)) return false;

                DateTimeOffset ahora = _reloj();
                NormalizarCuarentena(e, ahora);

                e.FallosSeguidos++;
                e.UltimoFallo = ahora;
                e.UltimaCausa = causa;

                ProveedorTunel? p = PorClave(clave);
                int umbral = p?.UmbralFallos ?? 3;

                if (e.FallosSeguidos < umbral) return false;

                e.CuarentenaHasta = ahora + (p?.CuarentenaEfectiva ?? TimeSpan.FromMinutes(10));
                e.FallosSeguidos = 0;
                e.Rotaciones++;
                return true;
            }
        }

        /// <summary>
        /// Cuarentena inmediata sin esperar al umbral de fallos: el 429 es rate-limit del
        /// proveedor y reintentar pronto solo empeora el estrangulamiento (E3). La duración
        /// es la mayor entre la cuarentena del proveedor y <paramref name="minimo"/>
        /// (p. ej. el <c>Retry-After</c> recibido).
        /// </summary>
        public void PonerEnCuarentena(string clave, string causa, TimeSpan? minimo = null)
        {
            lock (_sync)
            {
                if (!_estado.TryGetValue(clave, out EstadoInterno? e)) return;

                DateTimeOffset ahora = _reloj();
                TimeSpan duracion = PorClave(clave)?.CuarentenaEfectiva ?? TimeSpan.FromMinutes(10);
                if (minimo is { } m && m > duracion) duracion = m;

                e.CuarentenaHasta = ahora + duracion;
                e.FallosSeguidos = 0;
                e.UltimoFallo = ahora;
                e.UltimaCausa = causa;
                e.Rotaciones++;
            }
        }

        /// <summary>Registra un éxito: limpia fallos y cuarentena del proveedor.</summary>
        public void RegistrarExito(string clave)
        {
            lock (_sync)
            {
                if (!_estado.TryGetValue(clave, out EstadoInterno? e)) return;
                e.FallosSeguidos = 0;
                e.CuarentenaHasta = null;
                e.UltimoExito = _reloj();
                e.UltimaCausa = null;
            }
        }

        /// <summary>
        /// True si el túnel lleva lo suficiente para renovarlo antes de que el proveedor lo corte
        /// (Pinggy: 60 min, renovar a los 55).
        /// </summary>
        public bool DebeRenovar(string clave, DateTimeOffset inicioSesion)
        {
            ProveedorTunel? p = PorClave(clave);
            if (p?.VidaMaxima is not { } vida) return false;

            TimeSpan transcurrido = _reloj() - inicioSesion;
            if (transcurrido < TimeSpan.Zero) return false;
            return transcurrido >= vida - p.RenovarAntesEfectivo;
        }

        /// <summary>Número de fallos seguidos actuales del proveedor.</summary>
        public int FallosSeguidos(string clave)
        {
            lock (_sync)
            {
                return _estado.TryGetValue(clave, out EstadoInterno? e) ? e.FallosSeguidos : 0;
            }
        }

        /// <summary>True si el proveedor está en cuarentena en este instante.</summary>
        public bool EnCuarentena(string clave)
        {
            lock (_sync)
            {
                if (!_estado.TryGetValue(clave, out EstadoInterno? e)) return false;
                NormalizarCuarentena(e, _reloj());
                return e.CuarentenaHasta is { } hasta && hasta > _reloj();
            }
        }

        /// <summary>Estado público del proveedor para UI y pruebas.</summary>
        public EstadoProveedor EstadoDe(string clave)
        {
            lock (_sync)
            {
                if (!_estado.TryGetValue(clave, out EstadoInterno? e)) return EstadoProveedor.Disponible;
                NormalizarCuarentena(e, _reloj());

                if (e.CuarentenaHasta is { } hasta && hasta > _reloj())
                    return EstadoProveedor.Cuarentena;

                return string.Equals(_claveActiva, clave, StringComparison.OrdinalIgnoreCase)
                    ? EstadoProveedor.Activo
                    : EstadoProveedor.Disponible;
            }
        }

        /// <summary>Marca el proveedor que tiene la URL publicada ahora mismo.</summary>
        public void MarcarActivo(string clave)
        {
            lock (_sync) { _claveActiva = clave; }
        }

        /// <summary>Quita la marca de proveedor activo (túnel caído o detenido).</summary>
        public void LimpiarActivo()
        {
            lock (_sync) { _claveActiva = null; }
        }

        /// <summary>Espera recomendada tras un fallo: backoff exponencial acotado con jitter.</summary>
        public TimeSpan EsperaAntesDeReintentar(int intento)
        {
            if (intento < 1) intento = 1;
            double seg = Math.Min(30, 5 * Math.Pow(2, Math.Min(intento - 1, 4)));
            return CatalogoProveedoresTunel.ConJitter(TimeSpan.FromSeconds(seg));
        }

        /// <summary>Foto inmutable de todos los proveedores, en orden.</summary>
        public IReadOnlyList<InstantaneaProveedor> Instantaneas()
        {
            lock (_sync)
            {
                DateTimeOffset ahora = _reloj();
                var lista = new List<InstantaneaProveedor>(_proveedores.Length);

                foreach (ProveedorTunel p in _proveedores)
                {
                    EstadoInterno e = _estado[p.Clave];
                    NormalizarCuarentena(e, ahora);

                    EstadoProveedor estado =
                        e.CuarentenaHasta is { } hasta && hasta > ahora
                            ? EstadoProveedor.Cuarentena
                            : string.Equals(_claveActiva, p.Clave, StringComparison.OrdinalIgnoreCase)
                                ? EstadoProveedor.Activo
                                : EstadoProveedor.Disponible;

                    lista.Add(new InstantaneaProveedor(
                        p.Clave, estado, e.FallosSeguidos, e.CuarentenaHasta,
                        e.Rotaciones, e.UltimoExito, e.UltimaCausa));
                }

                return lista;
            }
        }

        private int IndexOf(string clave)
        {
            for (int i = 0; i < _proveedores.Length; i++)
            {
                if (string.Equals(_proveedores[i].Clave, clave, StringComparison.OrdinalIgnoreCase))
                    return i;
            }
            return -1;
        }

        private static void NormalizarCuarentena(EstadoInterno e, DateTimeOffset ahora)
        {
            if (e.CuarentenaHasta is { } hasta && hasta <= ahora)
            {
                e.CuarentenaHasta = null;
                e.FallosSeguidos = 0;
            }
        }
    }
}
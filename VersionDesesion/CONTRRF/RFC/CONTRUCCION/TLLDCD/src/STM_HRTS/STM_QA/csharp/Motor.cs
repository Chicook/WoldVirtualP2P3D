// Orquestador del subsistema de calidad preventiva STM_QA (lado C#).
//
// Espejo de STM_QA/motor.py: reune las dos entradas (escaneo de convenciones +
// ingesta de diagnosticos) en un unico informe homogeneo y define la puerta
// que bloquea el CI cuando hay regresiones. Es el punto de entrada que usan la
// consola (Program.cs) y las pruebas.
namespace StmQa;

public sealed class MotorCalidad
{
    /// <summary>Umbral de bloqueo cuando la severidad minima exigida es ALTA.</summary>
    private const int UmbralAlta = 60;

    /// <summary>Umbral de bloqueo cuando la severidad minima exigida es MEDIA.</summary>
    private const int UmbralMedia = 25;

    public IReadOnlyList<string> Raices { get; }
    public Catalogo Catalogo { get; }

    public MotorCalidad(IEnumerable<string>? raices = null, Catalogo? catalogo = null)
    {
        Catalogo = catalogo ?? Catalogo.Cargar();
        Raices = (raices ?? RaicesPorDefecto(Catalogo)).ToList();
    }

    /// <summary>Raiz de escaneo por defecto: el codigo C# del visor (src/VSC#).</summary>
    public static IEnumerable<string> RaicesPorDefecto(Catalogo catalogo) =>
        new[] { Path.Combine(catalogo.RaizSrc, "VSC#") };

    // ------------------------------------------------------------ capacidades
    /// <summary>
    /// Aplica las reglas de convencion sobre el arbol indicado.
    /// <paramref name="soloReglas"/> acota el barrido a un subconjunto de ids
    /// del catalogo; lo usa el gate de marcadores de CI para bloquear solo por
    /// conflictos reales sin arrastrar la deuda abierta de otras reglas.
    /// </summary>
    public InformeCalidad Escanear(IEnumerable<string>? raices = null, IReadOnlySet<string>? soloReglas = null)
    {
        var objetivo = (raices ?? Raices).ToList();
        var resultado = Escaneo.EscanearArbol(objetivo, Catalogo, Escaneo.LimiteFicheros, soloReglas);
        var informe = new InformeCalidad();
        informe.Hallazgos.AddRange(resultado.Hallazgos);
        informe.Incompleto = resultado.Incompleto;
        informe.Motivos.AddRange(resultado.Motivos);
        informe.Resumen["escaneo"] = Escaneo.Resumen(resultado.Hallazgos);
        informe.Resumen["cobertura"] = resultado.ComoDiccionario();
        informe.Resumen["reglas"] = soloReglas is null ? null : soloReglas.OrderBy(r => r, StringComparer.Ordinal).ToList();
        return informe;
    }

    /// <summary>Ingiere uno o varios volcados de diagnosticos de VS Code.</summary>
    public InformeCalidad Diagnosticos(IEnumerable<string> fuentes)
    {
        var diagnosticos = new List<Diagnostico>();
        foreach (var fuente in fuentes)
        {
            diagnosticos.AddRange(Ingesta.Cargar(fuente, Catalogo));
        }
        var informe = new InformeCalidad();
        informe.Diagnosticos.AddRange(diagnosticos);
        informe.Resumen["diagnosticos"] = Ingesta.Resumen(diagnosticos);
        return informe;
    }

    /// <summary>Pasada completa: escaneo de convenciones + ingesta de diagnosticos.</summary>
    public InformeCalidad Informe(
        IEnumerable<string>? raices = null,
        IEnumerable<string>? fuentes = null,
        IReadOnlySet<string>? soloReglas = null)
    {
        var informe = Escanear(raices, soloReglas);
        if (fuentes is not null)
        {
            var listaFuentes = fuentes.ToList();
            if (listaFuentes.Count > 0)
            {
                var otro = Diagnosticos(listaFuentes);
                informe.Diagnosticos.AddRange(otro.Diagnosticos);
                informe.Resumen["diagnosticos"] = otro.Resumen.GetValueOrDefault("diagnosticos") ?? new Dictionary<string, object?>();
            }
        }
        informe.Resumen["puntos"] = informe.Puntos();
        informe.Resumen["veredicto"] = informe.Veredicto();
        return informe;
    }

    // ----------------------------------------------------------------- puerta
    /// <summary>
    /// Paso bloqueante para CI. Bloquea si el veredicto agregado alcanza
    /// <paramref name="severidadMinima"/> (por defecto MEDIA).
    /// <paramref name="soloReglas"/> acota el bloqueo a un subconjunto de ids
    /// del catalogo: es el gate de marcadores de CI, que no debe arrastrar la
    /// deuda todavia abierta de otras reglas.
    /// </summary>
    public Dictionary<string, object?> Puerta(
        IEnumerable<string>? raices = null,
        IEnumerable<string>? fuentes = null,
        string severidadMinima = Nivel.Media,
        IReadOnlySet<string>? soloReglas = null)
    {
        var informe = Informe(raices, fuentes, soloReglas);
        var umbral = string.Equals(severidadMinima, Nivel.Alta, StringComparison.Ordinal) ? UmbralAlta : UmbralMedia;
        var puntos = informe.Puntos();
        var bloquea = puntos >= umbral;
        var motivos = new List<string>(informe.Motivos);
        if (bloquea)
        {
            motivos.Add($"puntuacion {puntos} >= {umbral} ({severidadMinima})");
        }
        var gravedad = Nivel.Clasificar(puntos);
        return new Dictionary<string, object?>
        {
            ["bloquea"] = bloquea,
            ["veredicto"] = gravedad,
            ["puntos"] = puntos,
            ["severidad_minima"] = severidadMinima,
            ["reglas"] = soloReglas is null ? null : soloReglas.OrderBy(r => r, StringComparer.Ordinal).ToList(),
            ["incompleto"] = informe.Incompleto,
            ["hallazgos"] = informe.Hallazgos.Count,
            ["diagnosticos"] = informe.Diagnosticos.Count,
            ["motivos"] = motivos,
            ["detalle"] = new Dictionary<string, object?>
            {
                ["escaneo"] = Escaneo.Resumen(informe.Hallazgos),
                ["diagnosticos"] = Ingesta.Resumen(informe.Diagnosticos),
            },
        };
    }

    // ----------------------------------------------------------------- estado
    /// <summary>Panorama del subsistema (catalogo + raices + version).</summary>
    public Dictionary<string, object?> Estado()
    {
        var existencia = new Dictionary<string, bool>();
        foreach (var raiz in Raices)
        {
            existencia[raiz] = File.Exists(raiz) || Directory.Exists(raiz);
        }
        return new Dictionary<string, object?>
        {
            ["catalogo"] = Catalogo.Ruta,
            ["version_catalogo"] = Catalogo.Version,
            ["reglas"] = Catalogo.Reglas.Count,
            ["codigos"] = Catalogo.Diagnosticos.Count,
            ["raices"] = Raices.ToList(),
            ["raices_existen"] = existencia,
        };
    }

    /// <summary>Serializa un informe a un diccionario apto para CLI/JSON.</summary>
    public static Dictionary<string, object?> InformeADiccionario(InformeCalidad informe) => new()
    {
        ["hallazgos"] = informe.Hallazgos.Select(h => new Dictionary<string, object?>
        {
            ["id"] = h.Id,
            ["severidad"] = h.Severidad,
            ["descripcion"] = h.Descripcion,
            ["ubicacion"] = h.Origen,
            ["linea"] = h.Linea,
            ["fragmento"] = h.Fragmento,
            ["preventivo"] = h.Preventivo,
        }).ToList(),
        ["diagnosticos"] = informe.Diagnosticos.Select(d => new Dictionary<string, object?>
        {
            ["codigo"] = d.Codigo,
            ["severidad"] = d.Severidad,
            ["mensaje"] = d.Mensaje,
            ["archivo"] = d.Archivo,
            ["linea"] = d.Linea,
            ["conocido"] = d.Conocido,
            ["preventivo"] = d.Preventivo,
        }).ToList(),
        ["resumen"] = informe.Resumen,
        ["puntos"] = informe.Puntos(),
        ["veredicto"] = informe.Veredicto(),
        ["incompleto"] = informe.Incompleto,
    };
}

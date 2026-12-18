// Motor de escaneo estatico preventivo de STM_QA (lado C#).
//
// Espejo de STM_QA/escaneo.py: recorre el arbol fuente aplicando las reglas de
// convencion del catalogo. No es un analizador de flujo, sino un guardian de
// convenciones que delata, en el arbol, los mismos antipatrones que la
// compilacion y los analizadores de Roslyn senalan despues. Cada regla declara
// sus extensiones en el catalogo, asi que el barrido no se limita a .cs.
using System.Text;
using System.Text.RegularExpressions;

namespace StmQa;

public static class Escaneo
{
    public const long LimiteBytes = 1024 * 1024;

    /// <summary>Maximo de ficheros que un barrido recorre; por encima, el resultado es incompleto.</summary>
    public const int LimiteFicheros = 20000;

    private const int LargoFragmento = 160;

    private static readonly Regex Comentarios =
        new(@"/\*.*?\*/|//[^\n]*", RegexOptions.Singleline | RegexOptions.Compiled);
    private static readonly Regex CatchKw = new(@"\bcatch\b", RegexOptions.Compiled);
    private static readonly Regex AsyncVoid = new(@"\basync\s+void\b", RegexOptions.Compiled);
    private static readonly Regex TryKw = new(@"\btry\b", RegexOptions.Compiled);
    private static readonly Regex Reentrada =
        new(@"(Interlocked|_enCurso|_ejecutando|reentrada|reentrant)", RegexOptions.IgnoreCase | RegexOptions.Compiled);

    //: Subcadenas que excluyen un fichero (fixtures, artefactos y copias congeladas).
    private static readonly string[] Excluidas =
        { "/tests/", "/bin/", "/obj/", "/actualizaciones/", "stm_qa/csharp" };

    /// <summary>
    /// Analiza un unico fichero C# con las reglas de convencion.
    /// <paramref name="soloReglas"/> acota el barrido a un subconjunto de ids
    /// del catalogo (lo usa el gate de marcadores de CI, que no debe arrastrar
    /// la deuda todavia abierta de otras reglas).
    /// </summary>
    public static List<HallazgoCalidad> AnalizarFichero(string ruta, Catalogo catalogo, IReadOnlySet<string>? soloReglas = null)
    {
        var hallazgos = new List<HallazgoCalidad>();
        var info = new FileInfo(ruta);
        if (!info.Exists || info.Length > LimiteBytes)
        {
            return hallazgos;
        }
        byte[] datos;
        try
        {
            datos = File.ReadAllBytes(ruta);
        }
        catch (IOException)
        {
            return hallazgos;
        }
        if (Array.IndexOf(datos, (byte)0, 0, Math.Min(4096, datos.Length)) >= 0)
        {
            return hallazgos; // binario
        }
        var texto = Encoding.UTF8.GetString(datos);

        foreach (var regla in catalogo.Reglas)
        {
            if (soloReglas is not null && !soloReglas.Contains(regla.Id))
            {
                continue;
            }
            var extension = Path.GetExtension(ruta).ToLowerInvariant();
            if (!regla.Extensiones.Any(e => string.Equals(e, extension, StringComparison.OrdinalIgnoreCase)))
            {
                continue;
            }
            if (regla.Excluir.Contains(Path.GetFileName(ruta), StringComparer.Ordinal))
            {
                continue;
            }
            switch (regla.Id)
            {
                case "QA-HTTPCLIENTE-DIRECTO":
                    HallazgosPatronLinea(texto, ruta, regla, catalogo, hallazgos);
                    break;
                case "QA-CATCH-VACIO":
                    HallazgosCatchVacio(texto, ruta, regla, hallazgos);
                    break;
                case "QA-ASYNC-VOID":
                    HallazgosAsyncVoid(texto, ruta, regla, hallazgos);
                    break;
                case "QA-TUNEL-MOTOR-UNICO":
                    HallazgosPatronLinea(texto, ruta, regla, catalogo, hallazgos);
                    break;
                case "QA-MARCADOR-CONFLICTO":
                    HallazgosPatronLinea(texto, ruta, regla, catalogo, hallazgos);
                    break;
                case "QA-MARCADOR-CONFLICTO-DOC":
                    HallazgosPatronLinea(texto, ruta, regla, catalogo, hallazgos);
                    break;
            }
        }
        return hallazgos;
    }

    private static void HallazgosPatronLinea(string texto, string origen, Regla regla, Catalogo catalogo, List<HallazgoCalidad> salida)
    {
        var patron = catalogo.Patron(regla.Id);
        if (patron is null)
        {
            return;
        }
        var numero = 0;
        foreach (var linea in texto.Split('\n'))
        {
            numero++;
            if (patron.IsMatch(linea))
            {
                salida.Add(Nuevo(regla, origen, numero, Aplanar(linea)));
            }
        }
    }

    private static void HallazgosCatchVacio(string texto, string origen, Regla regla, List<HallazgoCalidad> salida)
    {
        foreach (Match m in CatchKw.Matches(texto))
        {
            var llave = texto.IndexOf('{', m.Index + m.Length);
            if (llave < 0)
            {
                continue;
            }
            var cuerpo = CuerpoLlaves(texto, llave);
            if (cuerpo is null)
            {
                continue;
            }
            // Legitimo si tiene sentencias o cualquier comentario que explique la omision.
            if (Comentarios.IsMatch(cuerpo.Value.cuerpo) || cuerpo.Value.cuerpo.Trim().Length > 0)
            {
                continue;
            }
            salida.Add(Nuevo(regla, origen, LineaDe(texto, m.Index), Aplanar(texto.Substring(m.Index, Math.Min(40, texto.Length - m.Index)))));
        }
    }

    private static void HallazgosAsyncVoid(string texto, string origen, Regla regla, List<HallazgoCalidad> salida)
    {
        foreach (Match m in AsyncVoid.Matches(texto))
        {
            var llave = texto.IndexOf('{', m.Index + m.Length);
            if (llave < 0)
            {
                continue;
            }
            var cuerpo = CuerpoLlaves(texto, llave);
            if (cuerpo is null || TryKw.IsMatch(cuerpo.Value.cuerpo))
            {
                continue;
            }
            var nota = Reentrada.IsMatch(cuerpo.Value.cuerpo) ? " (con guarda)" : "";
            var fragmento = Aplanar(texto.Substring(m.Index, Math.Min(40, texto.Length - m.Index))) + nota;
            salida.Add(Nuevo(regla, origen, LineaDe(texto, m.Index), fragmento));
        }
    }

    private static HallazgoCalidad Nuevo(Regla regla, string origen, int linea, string fragmento) => new()
    {
        Id = regla.Id,
        Severidad = regla.Severidad,
        Descripcion = regla.Descripcion,
        Origen = origen,
        Linea = linea,
        Fragmento = fragmento,
        Preventivo = regla.Preventivo,
    };

    private static (string cuerpo, int cierre)? CuerpoLlaves(string texto, int posLlave)
    {
        var profundidad = 0;
        var i = posLlave;
        var enCadena = false;
        while (i < texto.Length)
        {
            var c = texto[i];
            if (enCadena)
            {
                if (c == '\\')
                {
                    i += 2;
                    continue;
                }
                if (c == '"')
                {
                    enCadena = false;
                }
            }
            else if (c == '"')
            {
                enCadena = true;
            }
            else if (c == '{')
            {
                profundidad++;
            }
            else if (c == '}')
            {
                profundidad--;
                if (profundidad == 0)
                {
                    return (texto.Substring(posLlave + 1, i - posLlave - 1), i);
                }
            }
            i++;
        }
        return null;
    }

    private static int LineaDe(string texto, int posicion)
    {
        var linea = 1;
        for (var i = 0; i < posicion && i < texto.Length; i++)
        {
            if (texto[i] == '\n')
            {
                linea++;
            }
        }
        return linea;
    }

    private static string Aplanar(string texto)
    {
        var limpio = string.Join(' ', texto.Trim().Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));
        return limpio.Length <= LargoFragmento ? limpio : limpio.Substring(0, LargoFragmento);
    }

    private static bool RutaExcluida(string ruta)
    {
        var texto = ruta.Replace('\\', '/').ToLowerInvariant();
        return Excluidas.Any(marca => texto.Contains(marca, StringComparison.Ordinal));
    }

    /// <summary>
    /// Recorre uno o varios arboles y aplica las reglas de convencion. Devuelve
    /// un <see cref="ResultadoEscaneo"/>: ademas de los hallazgos, expone el
    /// inventario recorrido y la marca <c>Incompleto</c> cuando el arbol supera
    /// <paramref name="limiteFicheros"/> y el barrido queda truncado.
    /// <paramref name="soloReglas"/> acota el barrido a un subconjunto de ids del
    /// catalogo (el gate de marcadores de CI, sin arrastrar la deuda abierta de
    /// otras reglas).
    /// </summary>
    public static ResultadoEscaneo EscanearArbol(
        IEnumerable<string> raices,
        Catalogo catalogo,
        int limiteFicheros = LimiteFicheros,
        IReadOnlySet<string>? soloReglas = null)
    {
        var hallazgos = new List<HallazgoCalidad>();
        var motivos = new List<string>();
        var extensiones = ExtensionesDeclaradas(catalogo, soloReglas);
        var inventario = 0;
        foreach (var raiz in raices)
        {
            if (File.Exists(raiz))
            {
                hallazgos.AddRange(AnalizarFichero(raiz, catalogo, soloReglas));
                continue;
            }
            if (!Directory.Exists(raiz))
            {
                continue;
            }
            foreach (var fichero in Directory.EnumerateFiles(raiz, "*", SearchOption.AllDirectories))
            {
                if (!extensiones.Contains(Path.GetExtension(fichero)))
                {
                    continue;
                }
                if (RutaExcluida(fichero))
                {
                    continue;
                }
                if (inventario >= limiteFicheros)
                {
                    motivos.Add(
                        $"inventario supera el limite de {limiteFicheros} ficheros; " +
                        "el barrido queda truncado y no puede declararse 'sin conflictos'");
                    return new ResultadoEscaneo(hallazgos, inventario, limiteFicheros, true, motivos);
                }
                inventario++;
                hallazgos.AddRange(AnalizarFichero(fichero, catalogo, soloReglas));
            }
        }
        return new ResultadoEscaneo(hallazgos, inventario, limiteFicheros, false, motivos);
    }

    /// <summary>
    /// Extensiones que alguna regla del catalogo declara analizar. Con
    /// <paramref name="soloReglas"/> se consideran unicamente las seleccionadas.
    /// </summary>
    private static HashSet<string> ExtensionesDeclaradas(Catalogo catalogo, IReadOnlySet<string>? soloReglas = null)
    {
        var extensiones = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var regla in catalogo.Reglas)
        {
            if (soloReglas is not null && !soloReglas.Contains(regla.Id))
            {
                continue;
            }
            foreach (var ext in regla.Extensiones)
            {
                extensiones.Add(ext);
            }
        }
        if (extensiones.Count == 0)
        {
            extensiones.Add(".cs");
        }
        return extensiones;
    }

    /// <summary>Cuenta hallazgos por severidad, por regla y por archivo.</summary>
    public static Dictionary<string, object?> Resumen(IEnumerable<HallazgoCalidad> hallazgos)
    {
        var lista = hallazgos.ToList();
        var porSeveridad = new Dictionary<string, int>();
        var porRegla = new Dictionary<string, int>();
        var porArchivo = new Dictionary<string, int>();
        foreach (var h in lista)
        {
            porSeveridad[h.Severidad] = porSeveridad.GetValueOrDefault(h.Severidad) + 1;
            porRegla[h.Id] = porRegla.GetValueOrDefault(h.Id) + 1;
            porArchivo[h.Origen] = porArchivo.GetValueOrDefault(h.Origen) + 1;
        }
        return new Dictionary<string, object?>
        {
            ["total"] = lista.Count,
            ["por_severidad"] = porSeveridad,
            ["por_regla"] = porRegla,
            ["por_archivo"] = porArchivo.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key)
                .ToDictionary(kv => kv.Key, kv => kv.Value),
        };
    }
}

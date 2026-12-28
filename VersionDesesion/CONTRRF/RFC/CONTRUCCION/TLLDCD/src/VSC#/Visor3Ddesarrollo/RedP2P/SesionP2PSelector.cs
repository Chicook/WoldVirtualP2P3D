using System;
using System.Collections.Generic;
using System.Linq;

namespace Visor3D.RedP2P;

/// <summary>
/// Reglas puras del selector de sesiones P2P de la ventana. Se separan de la
/// UI para poder verificar el filtrado sin WPF.
/// </summary>
public static class SesionP2PSelector
{
    public const string EstadoLlena = "llena";

    /// <summary>
    /// Devuelve las sesiones que aun admiten union, conservando el orden del
    /// registro. El estado se compara sin distinguir mayusculas.
    /// </summary>
    public static IReadOnlyList<SesionP2PCliente.SesionRemota> Elegibles(
        IReadOnlyList<SesionP2PCliente.SesionRemota> sesiones)
    {
        ArgumentNullException.ThrowIfNull(sesiones);
        return sesiones
            .Where(s => !string.Equals(s.Estado, EstadoLlena, StringComparison.OrdinalIgnoreCase))
            .ToList();
    }

    /// <summary>
    /// Indica si la seleccion previa sigue existiendo en la lista nueva.
    /// </summary>
    public static bool DebeConservarSeleccion(
        IReadOnlyList<SesionP2PCliente.SesionRemota> vivas,
        SesionP2PCliente.SesionRemota? anterior)
    {
        ArgumentNullException.ThrowIfNull(vivas);
        return anterior is not null && vivas.Contains(anterior);
    }
}

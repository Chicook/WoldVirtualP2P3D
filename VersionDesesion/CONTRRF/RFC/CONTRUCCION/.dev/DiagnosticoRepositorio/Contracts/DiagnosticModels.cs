namespace WoldVirtualP2P3D.Diagnostics.Contracts;

public sealed record MergeDiagnostic(
    string Estado,
    string BaseSha,
    string HeadSha,
    string? MergeBase,
    IReadOnlyList<string> Conflictos,
    IReadOnlyList<string> Solapamientos,
    IReadOnlyList<string> RevisionSemantica);

public sealed record MarkerFinding(string Ruta, int Linea, string Marcador);

public sealed record VerificationFinding(
    string Severidad,
    string Codigo,
    string Ruta,
    int Linea,
    string Detalle,
    string Fuente);

public sealed record VerificationDiagnostic(
    int Errores,
    int Advertencias,
    IReadOnlyList<VerificationFinding> Hallazgos);

public sealed record RepositoryDiagnostic(
    int SchemaVersion,
    DateTimeOffset GeneratedAtUtc,
    bool Completo,
    bool Bloquea,
    MergeDiagnostic Merge,
    MarkerScanResult MarcadoresCheckout,
    IReadOnlyDictionary<string, VerificationDiagnostic> Checks);

public sealed record MarkerScanResult(
    IReadOnlyList<MarkerFinding> Hallazgos,
    bool Incompleto,
    string? Error = null);

namespace WoldVirtualP2P3D.Diagnostics.Contracts;

public sealed record BackupFileEntry(string Path, long Size, string Sha256);

public sealed record BackupManifest(
    int SchemaVersion,
    string CreatedAtUtc,
    string SourceCommit,
    string ReleaseTagReference,
    string Classification,
    int EntryCount,
    long TotalSizeBytes,
    IReadOnlyList<BackupFileEntry> Files);

public sealed record BackupVerificationResult(
    bool Valid,
    string? SourceCommit,
    int EntryCount,
    long TotalSizeBytes,
    string ArchiveSha256,
    IReadOnlyList<string> Blockers);

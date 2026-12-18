using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;
using WoldVirtualP2P3D.Diagnostics.Contracts;

namespace WoldVirtualP2P3D.Diagnostics.Policy;

/// <summary>Verifies ZIP backups without extracting files to disk.</summary>
public static class BackupArchiveVerifier
{
    private const int MaxEntries = 100_000;
    private const long MaxFileBytes = 8L * 1024 * 1024 * 1024;
    private const long MaxTotalBytes = 40L * 1024 * 1024 * 1024;
    private const string ManifestName = "BACKUP-MANIFEST.json";

    public static BackupVerificationResult Verify(string zipPath, string? expectedCommit = null)
    {
        string archiveHash = HashFile(zipPath);
        using var file = new FileStream(zipPath, FileMode.Open, FileAccess.Read, FileShare.Read);
        using var archive = new ZipArchive(file, ZipArchiveMode.Read, leaveOpen: false);
        if (archive.Entries.Count is < 2 or > MaxEntries + 1)
            throw new InvalidDataException("backup_entry_count_out_of_range");

        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (ZipArchiveEntry entry in archive.Entries)
        {
            if (!IsSafeEntryPath(entry.FullName) || IsSensitivePath(entry.FullName) || !names.Add(entry.FullName))
                throw new InvalidDataException("backup_unsafe_or_duplicate_entry");
        }
        ZipArchiveEntry manifestEntry = archive.GetEntry(ManifestName)
            ?? throw new InvalidDataException("backup_manifest_missing");
        if (manifestEntry.Length > 4 * 1024 * 1024)
            throw new InvalidDataException("backup_manifest_too_large");

        using Stream manifestStream = manifestEntry.Open();
        using JsonDocument document = JsonDocument.Parse(manifestStream, new JsonDocumentOptions { MaxDepth = 32 });
        if (ContainsDuplicateKeys(document.RootElement, 0))
            throw new InvalidDataException("backup_manifest_duplicate_keys");
        BackupManifest manifest = document.RootElement.Deserialize<BackupManifest>(JsonOptions)
            ?? throw new InvalidDataException("backup_manifest_invalid");
        if (manifest.SchemaVersion != 1 || string.IsNullOrWhiteSpace(manifest.SourceCommit)
            || manifest.Files is null || string.IsNullOrWhiteSpace(manifest.ReleaseTagReference)
            || manifest.ReleaseTagReference.Length > 128
            || manifest.Classification is not ("source" or "runtime" or "published_artifact" or "documentation")
            || !Regex.IsMatch(manifest.SourceCommit,
                @"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", RegexOptions.CultureInvariant))
            throw new InvalidDataException("backup_manifest_version_or_commit_invalid");
        if (expectedCommit is not null && !string.Equals(expectedCommit, manifest.SourceCommit, StringComparison.Ordinal))
            throw new InvalidDataException("backup_source_commit_mismatch");
        if (manifest.EntryCount != manifest.Files.Count || manifest.EntryCount > MaxEntries)
            throw new InvalidDataException("backup_manifest_entry_count_mismatch");

        var listed = new HashSet<string>(StringComparer.Ordinal);
        long total = 0;
        foreach (BackupFileEntry row in manifest.Files)
        {
            if (!IsSafeEntryPath(row.Path) || IsSensitivePath(row.Path) || row.Path == ManifestName || !listed.Add(row.Path)
                || !Regex.IsMatch(row.Sha256, "^[0-9a-f]{64}$", RegexOptions.CultureInvariant))
                throw new InvalidDataException("backup_manifest_file_entry_invalid");
            ZipArchiveEntry entry = archive.GetEntry(row.Path)
                ?? throw new InvalidDataException("backup_manifest_entry_missing");
            if (entry.Length > MaxFileBytes || entry.Length != row.Size)
                throw new InvalidDataException("backup_file_size_mismatch");
            string hash = HashEntry(entry, MaxFileBytes);
            if (!CryptographicOperations.FixedTimeEquals(Convert.FromHexString(hash), Convert.FromHexString(row.Sha256)))
                throw new InvalidDataException("backup_file_hash_mismatch");
            total = checked(total + entry.Length);
            if (total > MaxTotalBytes) throw new InvalidDataException("backup_total_size_exceeded");
        }
        if (archive.Entries.Count != listed.Count + 1 || total != manifest.TotalSizeBytes)
            throw new InvalidDataException("backup_archive_manifest_mismatch");

        return new(true, manifest.SourceCommit, listed.Count, total, archiveHash, []);
    }

    private static bool IsSafeEntryPath(string path)
    {
        if (string.IsNullOrWhiteSpace(path) || path.Contains('\\') || path.Contains(':')
            || path.Contains('\0') || path.StartsWith("/", StringComparison.Ordinal)) return false;
        string[] pieces = path.Split('/');
        return pieces.All(piece => piece.Length > 0 && piece is not ("." or ".."));
    }

    private static bool IsSensitivePath(string path) => Regex.IsMatch(path,
        @"(?i)(?:^|/)(?:credentials?|secrets?|tokens?|private[_-]?keys?|wallet|seed)(?:/|\.|$)|(?:^|/)(?:test_user_data|datos_usuario|appdata|profiles?|perfil_real)(?:/|$)|(?:\.pem|\.pfx|\.p12|\.key|\.token|\.env(?:\.|$)|\.cid)$",
        RegexOptions.CultureInvariant);

    private static string HashEntry(ZipArchiveEntry entry, long maxBytes)
    {
        using Stream stream = entry.Open();
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        byte[] buffer = new byte[1024 * 1024];
        long readTotal = 0;
        int read;
        while ((read = stream.Read(buffer, 0, buffer.Length)) > 0)
        {
            readTotal += read;
            if (readTotal > maxBytes) throw new InvalidDataException("backup_expanded_file_too_large");
            hash.AppendData(buffer, 0, read);
        }
        return Convert.ToHexString(hash.GetHashAndReset()).ToLowerInvariant();
    }

    private static string HashFile(string path)
    {
        using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
        return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
    }

    private static bool ContainsDuplicateKeys(JsonElement element, int depth)
    {
        if (depth > 32) return true;
        if (element.ValueKind == JsonValueKind.Object)
        {
            var keys = new HashSet<string>(StringComparer.Ordinal);
            foreach (JsonProperty property in element.EnumerateObject())
                if (!keys.Add(property.Name) || ContainsDuplicateKeys(property.Value, depth + 1)) return true;
        }
        else if (element.ValueKind == JsonValueKind.Array)
            foreach (JsonElement item in element.EnumerateArray())
                if (ContainsDuplicateKeys(item, depth + 1)) return true;
        return false;
    }

    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        PropertyNameCaseInsensitive = false,
    };
}

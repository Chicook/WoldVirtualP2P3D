using System.Text.Json;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using WoldVirtualP2P3D.Diagnostics.Git;
using WoldVirtualP2P3D.Diagnostics.Parsing;
using WoldVirtualP2P3D.Diagnostics.Policy;

namespace WoldVirtualP2P3D.Diagnostics;

internal static class Program
{
    private static async Task<int> Main(string[] args)
    {
        try
        {
            if (args.Length == 1 && args[0] == "--selftest") return SelfTest();
            if (args.Length == 4 && args[0] == "merge")
            {
                string repo = args[1];
                var merge = await new GitMergeSimulator(repo).SimulateAsync(args[2], args[3]);
                var markers = await new ConflictMarkerScanner(repo).ScanAsync();
                bool blocked = merge.Conflictos.Count > 0 || merge.Estado is "resultado_ambiguo" or "historias_sin_ancestro_comun"
                    || markers.Hallazgos.Count > 0 || markers.Incompleto;
                Console.WriteLine(JsonSerializer.Serialize(new {
                    schema_version = 1, generated_at_utc = DateTimeOffset.UtcNow,
                    completo = !markers.Incompleto, bloquea = blocked, merge,
                    marcadores_checkout = markers,
                    checks = new Dictionary<string, object>()
                }, JsonOptions));
                return blocked ? 1 : 0;
            }
            if (args.Length == 2 && args[0] == "verify-log")
            {
                var info = new FileInfo(args[1]);
                if (!info.Exists || info.Length > 4 * 1024 * 1024)
                    throw new ArgumentException("Log inexistente o supera 4 MiB.");
                var result = VerificationLogParser.Parse(await File.ReadAllTextAsync(args[1]), args[1]);
                Console.WriteLine(JsonSerializer.Serialize(result, JsonOptions));
                return result.Errores > 0 ? 1 : 0;
            }
            if (args.Length == 2 && args[0] == "verify-log-fixture")
            {
                string fixture = Path.Combine(AppContext.BaseDirectory, "Fixtures", "logs.json");
                using JsonDocument document = JsonDocument.Parse(await File.ReadAllBytesAsync(fixture));
                JsonElement selected = document.RootElement.GetProperty("fixtures").EnumerateArray()
                    .FirstOrDefault(item => item.GetProperty("id").GetString() == args[1]);
                if (selected.ValueKind == JsonValueKind.Undefined)
                    throw new ArgumentException("Fixture no encontrada.");
                var result = VerificationLogParser.Parse(selected.GetProperty("log").GetString()!,
                    selected.GetProperty("source").GetString()!);
                Console.WriteLine(JsonSerializer.Serialize(result, JsonOptions));
                return 0;
            }
            if (args.Length == 2 && args[0] == "audit-provenance")
            {
                var result = ProvenancePolicy.EvaluateFile(args[1]);
                Console.WriteLine(JsonSerializer.Serialize(new {
                    schema_version = result.SchemaVersion,
                    result_sha = result.ResultSha,
                    aceptado = result.Accepted,
                    comprobaciones_ok = result.ChecksPassed,
                    bloqueos = result.Blockers,
                }, JsonOptions));
                return result.Accepted ? 0 : 1;
            }
            if (args.Length is 2 or 3 && args[0] == "verify-backup")
            {
                var result = BackupArchiveVerifier.Verify(args[1], args.Length == 3 ? args[2] : null);
                Console.WriteLine(JsonSerializer.Serialize(result, JsonOptions));
                return 0;
            }
            Console.Error.WriteLine("Uso: diagnostico --selftest | merge <repo> <base> <head> | verify-log <path> | audit-provenance <json> | verify-backup <zip> [commit]");
            return 2;
        }
        catch (OperationCanceledException)
        {
            Console.Error.WriteLine("Diagnóstico cancelado.");
            return 2;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or ArgumentException
                                   or InvalidOperationException or TimeoutException or InvalidDataException)
        {
            Console.Error.WriteLine($"Diagnóstico bloqueado: {ex.Message}");
            return 2;
        }
    }

    private static int SelfTest()
    {
        string temporaryArchive = Path.Combine(Path.GetTempPath(), "wvp-backup-selftest-" + Guid.NewGuid().ToString("N") + ".zip");
        try
        {
            byte[] payload = Encoding.UTF8.GetBytes("synthetic backup fixture\n");
            string payloadHash = Convert.ToHexString(SHA256.HashData(payload)).ToLowerInvariant();
            string commit = new('a', 40);
            var manifest = new {
                schemaVersion = 1,
                createdAtUtc = DateTimeOffset.UtcNow.ToString("O"),
                sourceCommit = commit,
                releaseTagReference = "v-test",
                classification = "source",
                entryCount = 1,
                totalSizeBytes = payload.Length,
                files = new[] { new { path = "src/fixture.txt", size = payload.Length, sha256 = payloadHash } },
            };
            using (var stream = new FileStream(temporaryArchive, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None))
            using (var zip = new ZipArchive(stream, ZipArchiveMode.Create, leaveOpen: false))
            {
                using (Stream entry = zip.CreateEntry("src/fixture.txt").Open()) entry.Write(payload);
                using Stream manifestEntry = zip.CreateEntry("BACKUP-MANIFEST.json").Open();
                JsonSerializer.Serialize(manifest, manifestEntry, JsonOptions);
            }
            var verification = BackupArchiveVerifier.Verify(temporaryArchive, commit);
            if (!verification.Valid || verification.EntryCount != 1 || verification.TotalSizeBytes != payload.Length)
            {
                Console.Error.WriteLine("selftest_backup_verifier_failed");
                return 1;
            }
        }
        finally
        {
            try { File.Delete(temporaryArchive); }
            catch (IOException) { }
        }

        using (JsonDocument incompleteEvidence = JsonDocument.Parse("{}"))
        {
            PolicyDecision decision = ProvenancePolicy.Evaluate(incompleteEvidence.RootElement);
            if (decision.Accepted || decision.Blockers.Count == 0)
            {
                Console.Error.WriteLine("selftest_provenance_fail_closed_failed");
                return 1;
            }
        }

        var parsed = VerificationLogParser.Parse(
            "D:\\a\\private\\Main.cs(8,3): error CS0103: token=ghp_abcdefghijklmnopqrstuvwxyz123456 missing\n" +
            "X.cs(4,2): warning CS8602: possible null", "synthetic");
        if (parsed.Errores != 1 || parsed.Advertencias != 1
            || parsed.Hallazgos.Any(h => h.Detalle.Contains("ghp_", StringComparison.Ordinal)
                                         || h.Ruta.Contains("private", StringComparison.OrdinalIgnoreCase)))
        {
            Console.Error.WriteLine("selftest_log_parser_failed");
            return 1;
        }

        string fixture = Path.Combine(AppContext.BaseDirectory, "Fixtures", "logs.json");
        if (!File.Exists(fixture))
        {
            Console.Error.WriteLine("selftest_fixtures_missing");
            return 1;
        }
        using JsonDocument document = JsonDocument.Parse(File.ReadAllBytes(fixture));
        foreach (JsonElement item in document.RootElement.GetProperty("fixtures").EnumerateArray())
        {
            var result = VerificationLogParser.Parse(item.GetProperty("log").GetString()!, item.GetProperty("source").GetString()!);
            if (result.Errores != item.GetProperty("expected_errors").GetInt32()
                || result.Advertencias != item.GetProperty("expected_warnings").GetInt32()
                || !result.Hallazgos.Select(h => h.Codigo).Order(StringComparer.Ordinal)
                    .SequenceEqual(item.GetProperty("expected_codes").EnumerateArray()
                        .Select(code => code.GetString()!).Order(StringComparer.Ordinal), StringComparer.Ordinal))
            {
                Console.Error.WriteLine("selftest_fixture_mismatch:" + item.GetProperty("id").GetString());
                return 1;
            }
            string serialized = JsonSerializer.Serialize(result);
            foreach (JsonElement secret in item.GetProperty("must_not_contain").EnumerateArray())
                if (serialized.Contains(secret.GetString()!, StringComparison.Ordinal))
                {
                    Console.Error.WriteLine("selftest_fixture_redaction_failed:" + item.GetProperty("id").GetString());
                    return 1;
                }
        }
        Console.WriteLine("selftest_ok");
        return 0;
    }

    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    };
}

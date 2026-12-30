using System.Text.Json;

namespace WoldVirtualP2P3D.Diagnostics.Policy;

public sealed record PolicyDecision(
    int SchemaVersion,
    string? ResultSha,
    bool Accepted,
    IReadOnlyList<string> ChecksPassed,
    IReadOnlyList<string> Blockers);

/// <summary>Fail-closed validator for the shared provenance-evidence JSON contract.</summary>
public static partial class ProvenancePolicy
{
    private const int MaxEvidenceBytes = 4 * 1024 * 1024;
    public static PolicyDecision EvaluateFile(string path)
    {
        try
        {
            var info = new FileInfo(path);
            if (!info.Exists || info.Length > MaxEvidenceBytes)
                return Block("evidencia_ilegible_o_supera_limite");
            byte[] bytes = File.ReadAllBytes(path);
            using JsonDocument document = JsonDocument.Parse(bytes, new JsonDocumentOptions {
                MaxDepth = 32, CommentHandling = JsonCommentHandling.Disallow, AllowTrailingCommas = false
            });
            if (ContainsDuplicateKeys(document.RootElement, 0))
                return Block("evidencia_json_claves_duplicadas");
            return Evaluate(document.RootElement);
        }
        catch (IOException) { return Block("evidencia_ilegible_o_supera_limite"); }
        catch (UnauthorizedAccessException) { return Block("evidencia_ilegible_o_supera_limite"); }
        catch (JsonException) { return Block("evidencia_json_invalida"); }
    }

    public static PolicyDecision Evaluate(JsonElement root)
    {
        var blockers = new List<string>();
        var passed = new List<string>();
        if (root.ValueKind != JsonValueKind.Object)
            return Block("raiz_json_no_objeto");

        bool noSecrets = !ContainsSensitiveKey(root, 0) && !ContainsSensitiveValue(root, 0);
        Check(noSecrets, "sin_campos_de_credencial");
        Check(Int(root, "schema_version") == 1, "schema_version");
        string resultSha = Text(root, "result_sha");
        Check(IsSha(resultSha, 40), "result_sha");

        JsonElement commit = Property(root, "commit");
        Check(Text(commit, "sha") == resultSha, "commit_sha_coincide");
        Check(IsText(Text(commit, "author")) && IsText(Text(commit, "committer"))
            && Bool(commit, "identity_reviewed"), "identidad_revisada");

        JsonElement credentials = Property(commit, "credential_audit");
        Check(Bool(credentials, "exposure_assessed")
            && IsFalse(credentials, "material_in_report")
            && Text(credentials, "rotation") is "completed" or "not_required",
            "credenciales_auditadas_sin_valores");
        JsonElement history = Property(commit, "related_history");
        Check(Bool(history, "same_actor_reviewed") && Bool(history, "opencode_paths_reviewed")
            && IsText(Text(history, "range")), "historial_relacionado_revisado");
        Check(Bool(commit, "session_module_absent") && Bool(commit, "session_import_absent"),
            "loader_session_ausente");

        JsonElement init = Property(root, "opencode_init");
        bool removed = Text(init, "decision") == "removed" && Bool(init, "path_absent")
            && Bool(init, "entrypoint_clean");
        bool rebuilt = Text(init, "decision") == "rebuilt" && Bool(init, "source_reviewed")
            && IsText(Text(init, "source_ref")) && IsSha(Text(init, "artifact_sha256"), 64)
            && Text(init, "artifact_sha256") == Text(init, "published_sha256");
        Check(removed || rebuilt, "opencode_init_con_procedencia");

        JsonElement deletions = Property(root, "deletions");
        Check(ValidateDeletionCounts(deletions), "conteo_borrados_reconciliado");
        Check(ValidateDeletionHashes(deletions), "hashes_borrados_y_unicidad");
        Check(ValidateCi(Property(root, "ci"), resultSha), "ci_remoto_real_en_sha_resultante");
        Check(ValidateScope(Property(root, "pr_scope")), "alcance_pr_separado");
        Check(ValidateRelease(Property(root, "release"), resultSha), "tag_y_hashes_trazables");
        Check(ValidateChains(Property(root, "chain_counters")), "contadores_blockchain_distinguidos");
        return new(1, IsSha(resultSha, 40) ? resultSha : null, blockers.Count == 0, passed, blockers);

        void Check(bool condition, string code) => (condition ? passed : blockers).Add(code);
    }

    private static bool ValidateDeletionCounts(JsonElement deletions)
    {
        JsonElement paths = Property(deletions, "paths");
        if (paths.ValueKind != JsonValueKind.Array) return false;
        int reported = Int(deletions, "reported_count");
        if (reported != Int(deletions, "verified_count") || reported != paths.GetArrayLength()
            || !Bool(deletions, "count_reconciled")
            || !IsSha(Text(deletions, "baseline_commit"), 40)) return false;
        return true;
    }

    private static bool ValidateDeletionHashes(JsonElement deletions)
    {
        JsonElement paths = Property(deletions, "paths");
        if (paths.ValueKind != JsonValueKind.Array || paths.GetArrayLength() == 0) return false;
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (JsonElement row in paths.EnumerateArray())
        {
            string path = Text(row, "path");
            string deleted = Text(row, "deleted_sha256");
            string reference = Text(row, "reference_sha256");
            if (!IsText(path) || !seen.Add(path) || !IsSha(deleted, 64) || !IsSha(reference, 64)) return false;
            string classification = Text(row, "classification");
            if (classification == "identical" && deleted != reference) return false;
            if (classification == "code_divergent" && (deleted == reference
                || Text(row, "review_disposition") is not ("keep_reference" or "keep_deleted_variant"))) return false;
            if (classification is not ("identical" or "code_divergent")) return false;
        }
        return true;
    }

    private static bool ValidateCi(JsonElement ci, string resultSha)
    {
        JsonElement jobs = Property(ci, "jobs");
        JsonElement required = Property(ci, "required_jobs");
        if (jobs.ValueKind != JsonValueKind.Array || required.ValueKind != JsonValueKind.Array
            || jobs.GetArrayLength() == 0 || required.GetArrayLength() == 0) return false;
        if (Int(ci, "run_id") < 1 || Text(ci, "status") != "completed"
            || Text(ci, "event") is not ("push" or "pull_request" or "workflow_dispatch")
            || Text(ci, "head_sha") != resultSha || !IsText(Text(ci, "run_url"))) return false;
        var byName = jobs.EnumerateArray().Where(j => j.ValueKind == JsonValueKind.Object)
            .Select(j => (Name: Text(j, "name"), Job: j)).Where(x => IsText(x.Name))
            .GroupBy(x => x.Name, StringComparer.Ordinal)
            .ToDictionary(g => g.Key, g => g.Last().Job, StringComparer.Ordinal);
        foreach (JsonElement item in required.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.String) return false;
            string name = item.GetString() ?? string.Empty;
            if (!byName.TryGetValue(name, out JsonElement job)
                || Text(job, "status") != "completed" || Text(job, "conclusion") != "success") return false;
        }
        return true;
    }

    private static bool ValidateScope(JsonElement scope)
    {
        JsonElement files = Property(scope, "files");
        if (files.ValueKind != JsonValueKind.Array || files.GetArrayLength() == 0) return false;
        var groups = new HashSet<string>(StringComparer.Ordinal);
        foreach (JsonElement file in files.EnumerateArray())
        {
            string path = Text(file, "path"), category = Text(file, "scope");
            if (!IsText(path) || category is not ("calidad_seguridad" or "limpieza_duplicados" or "deuda_2026_12_16"))
                return false;
            groups.Add(category);
        }
        return groups.Count == 1;
    }

    private static bool ValidateRelease(JsonElement release, string resultSha)
    {
        string decision = Text(release, "decision");
        if (decision == "not_publishing") return true;
        if (decision != "publishing" || !IsText(Text(release, "tag"))
            || Bool(release, "tag_previously_exists") || Text(release, "tag_target_sha") != resultSha) return false;
        JsonElement artifacts = Property(release, "artifacts");
        if (artifacts.ValueKind != JsonValueKind.Array || artifacts.GetArrayLength() == 0) return false;
        return artifacts.EnumerateArray().All(item => IsText(Text(item, "name"))
            && IsSha(Text(item, "sha256"), 64) && Text(item, "sha256") == Text(item, "published_sha256"));
    }

    private static bool ValidateChains(JsonElement chains)
    {
        if (chains.ValueKind != JsonValueKind.Array || chains.GetArrayLength() != 2) return false;
        var items = chains.EnumerateArray().ToArray();
        var sources = items.Select(item => Text(item, "source")).ToHashSet(StringComparer.Ordinal);
        var labels = items.Select(item => Text(item, "label")).ToArray();
        return sources.SetEquals(["dao", "rpc_8545"]) && labels.All(IsText)
            && labels.Distinct(StringComparer.Ordinal).Count() == 2
            && items.All(item => IsText(Text(item, "data_origin")));
    }

    private static bool ContainsSensitiveKey(JsonElement element, int depth)
    {
        if (depth > 32) return true;
        if (element.ValueKind == JsonValueKind.Object)
        {
            foreach (JsonProperty property in element.EnumerateObject())
            {
                string normalized = new(property.Name.Where(char.IsLetterOrDigit).Select(char.ToLowerInvariant).ToArray());
                if (normalized is "token" or "apitoken" or "accesstoken" or "refreshtoken" or "password"
                    or "passwd" or "secret" or "secretkey" or "privatekey" or "apikey" or "accesskey"
                    or "authorization") return true;
                if (ContainsSensitiveKey(property.Value, depth + 1)) return true;
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
        {
            foreach (JsonElement item in element.EnumerateArray())
                if (ContainsSensitiveKey(item, depth + 1)) return true;
        }
        return false;
    }

    private static bool ContainsSensitiveValue(JsonElement element, int depth)
    {
        if (depth > 32) return true;
        if (element.ValueKind == JsonValueKind.String)
        {
            string value = element.GetString() ?? string.Empty;
            return SensitiveValueRegex.IsMatch(value);
        }
        if (element.ValueKind == JsonValueKind.Object)
            return element.EnumerateObject().Any(property => ContainsSensitiveValue(property.Value, depth + 1));
        if (element.ValueKind == JsonValueKind.Array)
            return element.EnumerateArray().Any(item => ContainsSensitiveValue(item, depth + 1));
        return false;
    }

    private static bool ContainsDuplicateKeys(JsonElement element, int depth)
    {
        if (depth > 32) return true;
        if (element.ValueKind == JsonValueKind.Object)
        {
            var keys = new HashSet<string>(StringComparer.Ordinal);
            foreach (JsonProperty property in element.EnumerateObject())
            {
                if (!keys.Add(property.Name) || ContainsDuplicateKeys(property.Value, depth + 1)) return true;
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
        {
            foreach (JsonElement item in element.EnumerateArray())
                if (ContainsDuplicateKeys(item, depth + 1)) return true;
        }
        return false;
    }

    private static JsonElement Property(JsonElement element, string name) =>
        element.ValueKind == JsonValueKind.Object && element.TryGetProperty(name, out JsonElement value)
            ? value : default;
    private static string Text(JsonElement element, string name) =>
        Property(element, name).ValueKind == JsonValueKind.String ? Property(element, name).GetString() ?? string.Empty : string.Empty;
    private static int Int(JsonElement element, string name)
    {
        JsonElement valueElement = Property(element, name);
        return valueElement.ValueKind == JsonValueKind.Number && valueElement.TryGetInt32(out int value)
            ? value : 0;
    }
    private static bool Bool(JsonElement element, string name) =>
        Property(element, name).ValueKind is JsonValueKind.True;
    private static bool IsFalse(JsonElement element, string name) =>
        Property(element, name).ValueKind is JsonValueKind.False;
    private static bool IsText(string value) => !string.IsNullOrWhiteSpace(value);
    private static bool IsSha(string value, int length) => value.Length == length
        && value.All(c => char.IsAsciiHexDigit(c) && !char.IsUpper(c));
    private static readonly System.Text.RegularExpressions.Regex SensitiveValueRegex = new(
        @"\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{16,})\b|(?i)(?:api[_-]?key|token|password|secret)\s*[=:]\s*[^\s,;]+",
        System.Text.RegularExpressions.RegexOptions.CultureInvariant | System.Text.RegularExpressions.RegexOptions.Compiled);
    private static PolicyDecision Block(string code) => new(1, null, false, [], [code]);
}

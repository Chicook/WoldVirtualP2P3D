using System.Diagnostics;
using System.Text;
using System.Text.RegularExpressions;
using WoldVirtualP2P3D.Diagnostics.Contracts;

namespace WoldVirtualP2P3D.Diagnostics.Git;

public sealed class GitMergeSimulator(string repositoryRoot, TimeSpan? timeout = null)
{
    private readonly string _repositoryRoot = Path.GetFullPath(repositoryRoot);
    private readonly TimeSpan _timeout = timeout ?? TimeSpan.FromMinutes(3);

    public async Task<MergeDiagnostic> SimulateAsync(
        string baseRef,
        string headRef,
        CancellationToken cancellationToken = default)
    {
        if (string.IsNullOrWhiteSpace(baseRef) || string.IsNullOrWhiteSpace(headRef)
            || baseRef.Length > 256 || headRef.Length > 256
            || baseRef.StartsWith("-", StringComparison.Ordinal)
            || headRef.StartsWith("-", StringComparison.Ordinal)
            || baseRef.Contains('\0') || headRef.Contains('\0'))
            throw new ArgumentException("Las referencias Git no son válidas.");

        string baseSha = await ResolveCommitAsync(baseRef, cancellationToken);
        string headSha = await ResolveCommitAsync(headRef, cancellationToken);
        if (baseSha == headSha)
            return new("sin_cambios", baseSha, headSha, baseSha, [], [], []);

        var mergeBaseResult = await RunGitAsync(["merge-base", baseSha, headSha], cancellationToken);
        if (mergeBaseResult.ExitCode != 0)
            return new("historias_sin_ancestro_comun", baseSha, headSha, null, [], [], []);
        string mergeBase = mergeBaseResult.StdOut.Trim();

        var basePathsTask = ChangedPathsAsync(mergeBase, baseSha, cancellationToken);
        var headPathsTask = ChangedPathsAsync(mergeBase, headSha, cancellationToken);
        await Task.WhenAll(basePathsTask, headPathsTask);
        string[] overlaps = basePathsTask.Result.Intersect(headPathsTask.Result, StringComparer.Ordinal)
            .Order(StringComparer.Ordinal).ToArray();

        var objects = await RunGitAsync(
            ["rev-parse", "--path-format=absolute", "--git-path", "objects"], cancellationToken);
        if (objects.ExitCode != 0)
            throw new InvalidOperationException("No se pudo localizar el almacén de objetos Git.");

        string tempRoot = Path.Combine(_repositoryRoot, $".merge-audit-{Guid.NewGuid():N}");
        string tempObjects = Path.Combine(tempRoot, "objects");
        Directory.CreateDirectory(tempObjects);
        string emptyConfig = Path.Combine(tempRoot, "empty.gitconfig");
        string emptyAttributes = Path.Combine(tempRoot, "empty.attributes");
        await File.WriteAllTextAsync(emptyConfig, string.Empty, cancellationToken);
        await File.WriteAllTextAsync(emptyAttributes, string.Empty, cancellationToken);
        try
        {
            string originalObjects = Path.GetFullPath(objects.StdOut.Trim());
            var drivers = await RunGitAsync(
                ["config", "--local", "--name-only", "--get-regexp", "^merge\\..*\\.driver$"],
                cancellationToken);
            var args = new List<string>
            {
                "-c", $"core.attributesFile={emptyAttributes}", "merge-tree", "--write-tree", "--messages", "-z"
            };
            foreach (string key in drivers.StdOut.Split('\n', StringSplitOptions.RemoveEmptyEntries))
            {
                if (Regex.IsMatch(key.Trim(), @"^merge\.[A-Za-z0-9_.-]+\.driver$", RegexOptions.CultureInvariant))
                    args.InsertRange(0, ["-c", $"{key.Trim()}="]);
            }
            args.Add(baseSha);
            args.Add(headSha);

            var env = new Dictionary<string, string?>
            {
                ["GIT_OBJECT_DIRECTORY"] = tempObjects,
                ["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = originalObjects,
                ["GIT_CONFIG_NOSYSTEM"] = "1",
                ["GIT_CONFIG_GLOBAL"] = emptyConfig,
            };
            var merge = await RunGitAsync(args, cancellationToken, env);
            if (merge.ExitCode is not (0 or 1))
                throw new InvalidOperationException("git merge-tree no pudo completar la simulación.");
            string[] conflicts = ParseUnmergedStages(merge.StdOut);
            string state = merge.ExitCode == 1 && conflicts.Length > 0 ? "conflictos"
                : merge.ExitCode == 1 ? "resultado_ambiguo" : "limpio";
            return new(state, baseSha, headSha, mergeBase, conflicts, overlaps,
                overlaps.Except(conflicts, StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray());
        }
        finally
        {
            try { Directory.Delete(tempRoot, recursive: true); }
            catch (IOException) { /* Los temporales nunca invalidan el diagnóstico; se omiten en .dev. */ }
            catch (UnauthorizedAccessException) { /* Igual que arriba: no modificar datos del repo. */ }
        }
    }

    private async Task<string> ResolveCommitAsync(string reference, CancellationToken token)
    {
        var result = await RunGitAsync(["rev-parse", "--verify", "--quiet", $"{reference}^{{commit}}"], token);
        string sha = result.StdOut.Trim();
        if (result.ExitCode != 0 || !Regex.IsMatch(sha, @"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", RegexOptions.CultureInvariant))
            throw new ArgumentException("La referencia no se resolvió a un commit.");
        return sha;
    }

    private async Task<HashSet<string>> ChangedPathsAsync(string from, string to, CancellationToken token)
    {
        var result = await RunGitAsync(["diff", "--name-only", "--no-renames", "-z", from, to], token);
        if (result.ExitCode != 0)
            throw new InvalidOperationException("No se pudieron enumerar las rutas del diff.");
        return result.StdOut.Split('\0', StringSplitOptions.RemoveEmptyEntries).ToHashSet(StringComparer.Ordinal);
    }

    private static string[] ParseUnmergedStages(string output)
    {
        string[] fields = output.Split('\0');
        var conflicts = new HashSet<string>(StringComparer.Ordinal);
        for (int i = 1; i < fields.Length && fields[i].Length > 0; i++)
        {
            int tab = fields[i].IndexOf('\t');
            if (tab < 0) continue;
            string metadata = fields[i][..tab];
            string stage = metadata[(metadata.LastIndexOf(' ') + 1)..];
            if (stage is "1" or "2" or "3") conflicts.Add(fields[i][(tab + 1)..]);
        }
        return conflicts.Order(StringComparer.Ordinal).ToArray();
    }

    private async Task<ProcessResult> RunGitAsync(
        IReadOnlyList<string> arguments,
        CancellationToken cancellationToken,
        IReadOnlyDictionary<string, string?>? overrides = null)
    {
        var start = new ProcessStartInfo
        {
            FileName = "git",
            WorkingDirectory = _repositoryRoot,
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
        };
        foreach (string argument in arguments) start.ArgumentList.Add(argument);
        foreach (string key in start.Environment.Keys.Where(key => key.StartsWith("GIT_", StringComparison.OrdinalIgnoreCase)).ToArray())
            start.Environment.Remove(key);
        start.Environment["GIT_CONFIG_NOSYSTEM"] = "1";
        start.Environment["GIT_CONFIG_GLOBAL"] = OperatingSystem.IsWindows() ? "NUL" : "/dev/null";
        if (overrides is not null)
            foreach ((string key, string? value) in overrides) start.Environment[key] = value;

        using var process = new Process { StartInfo = start };
        if (!process.Start()) throw new InvalidOperationException("No se pudo iniciar Git.");
        using var timeoutCts = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeoutCts.CancelAfter(_timeout);
        Task<(string Text, bool Exceeded)> stdoutTask = ReadBoundedAsync(process.StandardOutput, 8 * 1024 * 1024, timeoutCts.Token);
        Task<(string Text, bool Exceeded)> stderrTask = ReadBoundedAsync(process.StandardError, 1024 * 1024, timeoutCts.Token);
        try
        {
            await process.WaitForExitAsync(timeoutCts.Token);
            var stdout = await stdoutTask;
            var stderr = await stderrTask;
            if (stdout.Exceeded || stderr.Exceeded)
                throw new InvalidDataException("La salida de Git superó el límite permitido.");
            return new(stdout.Text, stderr.Text, process.ExitCode);
        }
        catch (OperationCanceledException)
        {
            try { process.Kill(entireProcessTree: true); }
            catch (InvalidOperationException) { }
            if (cancellationToken.IsCancellationRequested) throw;
            throw new TimeoutException("La operación Git superó el límite de tiempo.");
        }
    }

    private static async Task<(string Text, bool Exceeded)> ReadBoundedAsync(
        StreamReader reader, int maxChars, CancellationToken token)
    {
        var builder = new StringBuilder(Math.Min(maxChars, 16 * 1024));
        char[] buffer = new char[8192];
        bool exceeded = false;
        while (true)
        {
            int count = await reader.ReadAsync(buffer.AsMemory(), token);
            if (count == 0) break;
            int allowed = Math.Min(count, Math.Max(0, maxChars - builder.Length));
            if (allowed > 0) builder.Append(buffer, 0, allowed);
            if (allowed < count) exceeded = true;
        }
        return (builder.ToString(), exceeded);
    }

    private sealed record ProcessResult(string StdOut, string StdErr, int ExitCode);
}

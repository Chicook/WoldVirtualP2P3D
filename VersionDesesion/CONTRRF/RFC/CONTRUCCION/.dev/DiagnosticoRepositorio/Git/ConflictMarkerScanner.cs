using System.Text;
using System.Text.RegularExpressions;
using WoldVirtualP2P3D.Diagnostics.Contracts;

namespace WoldVirtualP2P3D.Diagnostics.Git;

public sealed partial class ConflictMarkerScanner(string repositoryRoot)
{
    private static readonly HashSet<string> Extensions = new(StringComparer.OrdinalIgnoreCase)
    {
        ".cs", ".gd", ".py", ".pyw", ".js", ".ts", ".json", ".yml", ".yaml",
        ".toml", ".ini", ".txt", ".md", ".bat", ".cmd", ".ps1", ".sh", ".xml"
    };

    private static readonly HashSet<string> ExcludedDirectories = new(StringComparer.OrdinalIgnoreCase)
    {
        ".git", "venv", ".python", "tmp", "node_modules", "bin", "obj", "build",
        "dist", "target", "runtime", "__pycache__", ".pytest_cache", ".ruff_cache",
        ".mypy_cache", "CopiaDeReferencia"
    };

    private readonly string _root = Path.GetFullPath(repositoryRoot);

    public async Task<MarkerScanResult> ScanAsync(
        int maxFiles = 100_000,
        long maxBytesPerFile = 2 * 1024 * 1024,
        long maxTotalBytes = 256 * 1024 * 1024,
        CancellationToken cancellationToken = default)
    {
        if (maxFiles < 1 || maxBytesPerFile < 1 || maxTotalBytes < 1)
            throw new ArgumentOutOfRangeException(nameof(maxFiles));
        var listing = await RunGitAsync(cancellationToken);
        if (listing.ExitCode != 0)
            return new([], true, "no_se_pudieron_listar_archivos");

        string[] paths = listing.StdOut.Split('\0', StringSplitOptions.RemoveEmptyEntries);
        bool incomplete = paths.Length > maxFiles;
        long bytesRead = 0;
        var findings = new List<MarkerFinding>();
        foreach (string relative in paths.Take(maxFiles))
        {
            cancellationToken.ThrowIfCancellationRequested();
            string normalized = relative.Replace('\\', '/');
            if (!Extensions.Contains(Path.GetExtension(normalized))) continue;
            if (normalized.Split('/').Any(ExcludedDirectories.Contains)) continue;

            string full = Path.GetFullPath(Path.Combine(_root, relative));
            if (!IsWithinRoot(full) || IsSymlink(full) || !File.Exists(full)) continue;
            var info = new FileInfo(full);
            if (info.Length > maxBytesPerFile)
            {
                incomplete = true;
                continue;
            }
            if (bytesRead + info.Length > maxTotalBytes)
            {
                incomplete = true;
                break;
            }
            bytesRead += info.Length;

            try
            {
                await using var stream = new FileStream(full, FileMode.Open, FileAccess.Read,
                    FileShare.ReadWrite | FileShare.Delete, 4096, FileOptions.Asynchronous | FileOptions.SequentialScan);
                using var reader = new StreamReader(stream, new UTF8Encoding(false, true), true);
                int lineNumber = 0;
                while (await reader.ReadLineAsync(cancellationToken) is { } line)
                {
                    lineNumber++;
                    string? marker = Marker().Match(line).Success ? line[..7] : null;
                    if (marker is not null)
                        findings.Add(new(normalized, lineNumber, marker));
                }
            }
            catch (DecoderFallbackException)
            {
                // Binary or malformed UTF-8 is outside the text marker contract.
            }
            catch (IOException)
            {
                incomplete = true;
            }
            catch (UnauthorizedAccessException)
            {
                incomplete = true;
            }
        }
        return new(findings, incomplete);
    }

    private bool IsWithinRoot(string path)
    {
        string rootWithSeparator = _root.EndsWith(Path.DirectorySeparatorChar)
            ? _root : _root + Path.DirectorySeparatorChar;
        return path.StartsWith(rootWithSeparator, OperatingSystem.IsWindows()
            ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal);
    }

    private static bool IsSymlink(string path)
    {
        try { return (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0; }
        catch (IOException) { return true; }
        catch (UnauthorizedAccessException) { return true; }
    }

    private async Task<(string StdOut, int ExitCode)> RunGitAsync(CancellationToken token)
    {
        var start = new System.Diagnostics.ProcessStartInfo
        {
            FileName = "git", WorkingDirectory = _root, UseShellExecute = false,
            RedirectStandardOutput = true, RedirectStandardError = true, CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
        };
        foreach (string arg in new[] { "ls-files", "-z", "--cached", "--others", "--exclude-standard" })
            start.ArgumentList.Add(arg);
        foreach (string key in start.Environment.Keys.Where(key => key.StartsWith("GIT_", StringComparison.OrdinalIgnoreCase)).ToArray())
            start.Environment.Remove(key);
        start.Environment["GIT_CONFIG_NOSYSTEM"] = "1";
        start.Environment["GIT_CONFIG_GLOBAL"] = OperatingSystem.IsWindows() ? "NUL" : "/dev/null";
        using var process = new System.Diagnostics.Process { StartInfo = start };
        if (!process.Start()) throw new InvalidOperationException("No se pudo iniciar Git.");
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(token);
        linked.CancelAfter(TimeSpan.FromSeconds(30));
        Task<(string Text, bool Exceeded)> stdout = ReadBoundedAsync(process.StandardOutput, 8 * 1024 * 1024, linked.Token);
        Task<(string Text, bool Exceeded)> stderr = ReadBoundedAsync(process.StandardError, 1024 * 1024, linked.Token);
        try
        {
            await process.WaitForExitAsync(linked.Token);
            var errorOutput = await stderr;
            var output = await stdout;
            if (errorOutput.Exceeded || output.Exceeded)
                return (string.Empty, -1);
            return (output.Text, process.ExitCode);
        }
        catch (OperationCanceledException)
        {
            try { process.Kill(entireProcessTree: true); }
            catch (InvalidOperationException) { }
            if (token.IsCancellationRequested) throw;
            return (string.Empty, -1);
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

    [GeneratedRegex("^(?:<{7}(?:\\s|$)|={7}(?:\\s|$)|>{7}(?:\\s|$))", RegexOptions.CultureInvariant)]
    private static partial Regex Marker();
}

using System.Text.RegularExpressions;
using WoldVirtualP2P3D.Diagnostics.Contracts;

namespace WoldVirtualP2P3D.Diagnostics.Parsing;

public static partial class VerificationLogParser
{
    [GeneratedRegex(@"^(?<path>.+?)\((?<line>\d+),(?<column>\d+)\):\s*(?<level>error|warning)\s+(?<code>CS\d+)\s*:\s*(?<message>.*)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex CSharp();

    [GeneratedRegex(@"^(?<level>error|warning)\s+(?<code>MSB\d+)\s*:\s*(?<message>.*)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex MsBuild();

    [GeneratedRegex(@"^(?<kind>FAILED|ERROR)\s+(?<test>\S+)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex Pytest();

    [GeneratedRegex(@"(?<count>\d+)\s+failed\b", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex PytestSummary();

    [GeneratedRegex(@"\bfatal:\s", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex GitFatal();

    public static VerificationDiagnostic Parse(string output, string source = "")
    {
        ArgumentNullException.ThrowIfNull(output);
        if (output.Length > 4 * 1024 * 1024)
            throw new ArgumentOutOfRangeException(nameof(output), "El log supera el límite de 4 MiB.");

        var findings = new List<VerificationFinding>();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        int lineNumber = 0;
        foreach (string line in output.Split('\n'))
        {
            lineNumber++;
            string value = line.TrimEnd('\r').Trim();
            Match match = CSharp().Match(value);
            if (!match.Success) match = MsBuild().Match(value);
            if (match.Success)
            {
                string level = match.Groups["level"].Value.ToLowerInvariant();
                string code = match.Groups["code"].Value.ToUpperInvariant();
                string path = match.Groups["path"].Success ? NormalizePath(match.Groups["path"].Value) : string.Empty;
                int reportedLine = int.TryParse(match.Groups["line"].Value, out int parsed) ? parsed : lineNumber;
                if (seen.Add($"{code}\0{path}\0{reportedLine}"))
                    findings.Add(new(level, code, path, reportedLine,
                        Redact(match.Groups["message"].Value), Redact(source)));
                continue;
            }

            match = Pytest().Match(value);
            if (match.Success)
            {
                string code = match.Groups["kind"].Value.Equals("FAILED", StringComparison.OrdinalIgnoreCase)
                    ? "PYTEST_FAILED" : "PYTEST_ERROR";
                string test = Redact(match.Groups["test"].Value);
                if (seen.Add($"{code}\0{test}"))
                    findings.Add(new("error", code, test, lineNumber, Redact(value), Redact(source)));
                continue;
            }

            if (GitFatal().IsMatch(value))
                findings.Add(new("error", "GIT_FATAL", string.Empty, lineNumber,
                    Redact(value), Redact(source)));
        }

        int summaryFailures = PytestSummary().Matches(output)
            .Sum(match => int.TryParse(match.Groups["count"].Value, out int count) ? count : 0);
        if (summaryFailures > 0 && findings.All(f => f.Codigo is not ("PYTEST_FAILED" or "PYTEST_ERROR")))
            findings.Add(new("error", "PYTEST_SUMMARY_FAILED", string.Empty, 0,
                $"pytest reporta {summaryFailures} fallo(s)", Redact(source)));

        return new(findings.Count(f => f.Severidad == "error"),
            findings.Count(f => f.Severidad == "warning"), findings);
    }

    private static string Redact(string value)
    {
        string safe = SecretAssignment().Replace(value, "$1$2[REDACTED]");
        safe = TokenValue().Replace(safe, "[REDACTED]");
        safe = UrlCredentials().Replace(safe, "$1[REDACTED]@");
        safe = WindowsPath().Replace(safe, "[PATH]");
        safe = UnixPath().Replace(safe, "[PATH]");
        return safe.Length <= 600 ? safe : safe[..600];
    }

    private static string NormalizePath(string value)
    {
        string normalized = value.Replace('\\', '/');
        normalized = Regex.Replace(normalized, @"^[A-Za-z]:", string.Empty, RegexOptions.CultureInvariant);
        normalized = Regex.Replace(normalized, @"^/(?:Users|home|runner|a|tmp)/[^/]+", "[ROOT]", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        if (value.StartsWith('\\') || Regex.IsMatch(value, @"^[A-Za-z]:\\", RegexOptions.CultureInvariant))
            normalized = "[ROOT]/" + normalized.TrimStart('/');
        return Redact(normalized);
    }

    [GeneratedRegex(@"(?i)\b(token|password|secret|api[_-]?key|access[_-]?key)\b(\s*[=:]\s*)[^\s,;]+", RegexOptions.CultureInvariant)]
    private static partial Regex SecretAssignment();
    [GeneratedRegex(@"\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{16,})\b", RegexOptions.CultureInvariant)]
    private static partial Regex TokenValue();
    [GeneratedRegex(@"(?i)(https?://)[^/@\s:]+:[^/@\s]+@", RegexOptions.CultureInvariant)]
    private static partial Regex UrlCredentials();
    [GeneratedRegex(@"(?i)(?:[A-Z]:\\|\\\\)[^\s:]+(?:\\[^\s:]+)*", RegexOptions.CultureInvariant)]
    private static partial Regex WindowsPath();
    [GeneratedRegex(@"(?<!\S)/(?:[^\s/:]+/)*[^\s:]+", RegexOptions.CultureInvariant)]
    private static partial Regex UnixPath();
}

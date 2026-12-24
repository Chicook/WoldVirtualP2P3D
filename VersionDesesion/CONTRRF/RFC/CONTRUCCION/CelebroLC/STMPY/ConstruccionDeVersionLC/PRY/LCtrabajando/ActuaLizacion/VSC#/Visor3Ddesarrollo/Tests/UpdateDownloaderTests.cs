using System;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.Update;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// OTA (F1/T2 del issue #38): la descarga solo se da por buena cuando el
    /// tamano cuadra y el SHA-256 coincide con el digest publicado. Estos tests
    /// usan un handler falso y un directorio temporal; nunca tocan la release ni
    /// el perfil del usuario.
    /// </summary>
    public sealed class UpdateDownloaderTests : IDisposable
    {
        private static readonly byte[] Payload = Enumerable.Range(0, 512).Select(i => (byte)i).ToArray();

        private readonly string baseDir;

        public UpdateDownloaderTests()
        {
            baseDir = Path.Combine(Path.GetTempPath(), "wvp3d-ota", Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(baseDir);
        }

        public void Dispose()
        {
            try { Directory.Delete(baseDir, recursive: true); } catch { }
        }

        private static string Sha256(byte[] datos)
        {
            return Convert.ToHexString(SHA256.HashData(datos)).ToLowerInvariant();
        }

        private static ReleaseInfo Release(byte[] payload, string? digest, long? size = null)
        {
            return new ReleaseInfo
            {
                TagName = "v2.9.6",
                Version = "2.9.6",
                AssetUrl = "https://example.test/update.exe",
                AssetName = "update.exe",
                AssetSize = size ?? payload.Length,
                Digest = digest,
            };
        }

        private UpdateDownloader Nuevo(byte[] payload, out BytesHandler handler)
        {
            handler = new BytesHandler(payload);
            return new UpdateDownloader(baseDir, handler);
        }

        [Fact]
        public async Task SinAssetUrl_RechazaSinDescargar()
        {
            var release = Release(Payload, Sha256(Payload));
            release.AssetUrl = null;
            var downloader = new UpdateDownloader(baseDir, new BytesHandler(Payload));

            Assert.False(await downloader.DownloadAsync(release));
            Assert.Contains("binario", downloader.LastError);
        }

        [Fact]
        public async Task SinDigest_DescartaLaDescarga()
        {
            var downloader = Nuevo(Payload, out _);

            Assert.False(await downloader.DownloadAsync(Release(Payload, digest: null)));
            Assert.Contains("digest", downloader.LastError, StringComparison.OrdinalIgnoreCase);
            AssertNoExeNiEstado();
        }

        [Fact]
        public async Task DigestIncorrecto_DescartaLaDescarga()
        {
            var downloader = Nuevo(Payload, out _);

            Assert.False(await downloader.DownloadAsync(Release(Payload, "sha256:" + new string('a', 64))));
            Assert.Contains("SHA-256", downloader.LastError);
            AssertNoExeNiEstado();
        }

        [Fact]
        public async Task DescargaIncompleta_ConservaElPartParaReanudar()
        {
            var downloader = Nuevo(Payload, out _);

            Assert.False(await downloader.DownloadAsync(
                Release(Payload, "sha256:" + Sha256(Payload), size: Payload.Length + 5)));
            Assert.Contains("incompleta", downloader.LastError);
            Assert.False(File.Exists(Path.Combine(downloader.PendingDir, "update.exe")));
            Assert.False(File.Exists(downloader.StateFile));
            Assert.True(File.Exists(Path.Combine(downloader.PendingDir, "update.exe.part")));
        }

        [Fact]
        public async Task DescargaCompleta_VerificaDigestYPublicaEstado()
        {
            var downloader = Nuevo(Payload, out _);

            Assert.True(await downloader.DownloadAsync(Release(Payload, "sha256:" + Sha256(Payload))));

            string exe = Path.Combine(downloader.PendingDir, "update.exe");
            Assert.Equal(Payload, File.ReadAllBytes(exe));

            using var doc = JsonDocument.Parse(File.ReadAllText(downloader.StateFile));
            Assert.True(doc.RootElement.GetProperty("apply").GetBoolean());
            Assert.Equal(Sha256(Payload), doc.RootElement.GetProperty("sha256").GetString());
            Assert.Equal("update.exe", doc.RootElement.GetProperty("asset").GetString());
        }

        [Fact]
        public async Task DescargaReanudada_PideRangoYValidaElTotal()
        {
            var downloader = Nuevo(Payload, out var handler);
            Directory.CreateDirectory(downloader.PendingDir);
            File.WriteAllBytes(Path.Combine(downloader.PendingDir, "update.exe.part"), Payload.Take(100).ToArray());

            Assert.True(await downloader.DownloadAsync(Release(Payload, "sha256:" + Sha256(Payload))));

            Assert.Equal("bytes=100-", handler.LastRange);
            Assert.Equal(Payload, File.ReadAllBytes(Path.Combine(downloader.PendingDir, "update.exe")));
        }

        [Fact]
        public async Task EstadoAnterior_SeInvalidaAntesDeDescargar()
        {
            var downloader = Nuevo(Payload, out _);
            Directory.CreateDirectory(downloader.PendingDir);
            File.WriteAllText(downloader.StateFile, "{\"apply\":true,\"asset\":\"viejo.exe\"}");

            Assert.True(await downloader.DownloadAsync(Release(Payload, "sha256:" + Sha256(Payload))));

            using var doc = JsonDocument.Parse(File.ReadAllText(downloader.StateFile));
            Assert.Equal("update.exe", doc.RootElement.GetProperty("asset").GetString());
        }

        private void AssertNoExeNiEstado()
        {
            string pending = Path.Combine(baseDir, "update-pending");
            Assert.Empty(Directory.GetFiles(pending, "*.exe"));
            Assert.False(File.Exists(Path.Combine(baseDir, "state.json")));
        }

        private sealed class BytesHandler : HttpMessageHandler
        {
            private readonly byte[] payload;

            public BytesHandler(byte[] payload) => this.payload = payload;

            public string? LastRange { get; private set; }

            protected override Task<HttpResponseMessage> SendAsync(
                HttpRequestMessage request, CancellationToken cancellationToken)
            {
                if (request.Headers.Range is { Ranges.Count: > 0 })
                {
                    long desde = request.Headers.Range.Ranges.First().From ?? 0;
                    LastRange = $"bytes={desde}-";
                    var restante = payload.Skip((int)desde).ToArray();
                    var parcial = new HttpResponseMessage(HttpStatusCode.PartialContent)
                    {
                        Content = new ByteArrayContent(restante)
                    };
                    parcial.Content.Headers.ContentRange =
                        new ContentRangeHeaderValue(desde, payload.Length - 1, payload.Length);
                    return Task.FromResult(parcial);
                }

                return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK)
                {
                    Content = new ByteArrayContent(payload)
                });
            }
        }
    }
}

using WoldVirtual.Servidor.Modulos.Sesiones;
using Xunit;

namespace WoldVirtual.Servidor.Tests;

/// <summary>
/// Pruebas del registro de sesiones P2P. No tocan disco ni red: la persistencia
/// se desactiva pasando <c>null</c> y el tiempo se inyecta en cada llamada.
/// </summary>
public sealed class SesionRegistroTests
{
    private static readonly DateTimeOffset T0 = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);

    private static AltaSesion Alta(
        string peerId = "wvp-test",
        int epoch = 1,
        string url = "https://demo.trycloudflare.com",
        int isla = 0,
        string region = "EU",
        string invitacion = "tok-123",
        int maxPeers = 0,
        int conexiones = 0,
        string? nonce = null) =>
        new(peerId, "Tester", isla, region, url, invitacion, maxPeers, conexiones, epoch, nonce);

    private static SesionModule Modulo() => new((string?)null);

    [Fact]
    public void Alta_publica_una_sesion_viva()
    {
        using var modulo = Modulo();

        var resultado = modulo.Alta(Alta(), T0);

        Assert.Equal(EstadoAlta.Ok, resultado.Estado);
        Assert.NotNull(resultado.Sesion);
        var lista = modulo.Listar(ahora: T0);
        Assert.Equal(1, lista.Total);
        Assert.Equal("viva", lista.Items[0].Estado);
        Assert.Equal(45, lista.Items[0].ExpiraEn);
    }

    [Fact]
    public void Upsert_por_peer_con_epoch_mayor_reemplaza()
    {
        using var modulo = Modulo();
        modulo.Alta(Alta(epoch: 1), T0);

        var resultado = modulo.Alta(
            Alta(epoch: 2, url: "https://nuevo.serveo.net"), T0.AddSeconds(1));

        Assert.Equal(EstadoAlta.Ok, resultado.Estado);
        var lista = modulo.Listar(ahora: T0.AddSeconds(1));
        Assert.Equal(1, lista.Total);
        Assert.Equal("https://nuevo.serveo.net", lista.Items[0].Url);
        Assert.Equal(2, lista.Items[0].Epoch);
    }

    [Fact]
    public void Epoch_igual_o_menor_es_conflicto()
    {
        using var modulo = Modulo();
        modulo.Alta(Alta(epoch: 3), T0);

        var igual = modulo.Alta(Alta(epoch: 3), T0.AddSeconds(1));
        var menor = modulo.Alta(Alta(epoch: 2), T0.AddSeconds(1));

        Assert.Equal(EstadoAlta.Conflicto, igual.Estado);
        Assert.Equal(EstadoAlta.Conflicto, menor.Estado);
        Assert.Equal(1, modulo.Listar(ahora: T0.AddSeconds(1)).Total);
    }

    [Fact]
    public void Ttl_retira_la_sesion_sin_latido()
    {
        using var modulo = Modulo();
        modulo.Alta(Alta(), T0);

        Assert.Equal(1, modulo.Listar(ahora: T0.AddSeconds(40)).Total);
        Assert.Equal(0, modulo.Listar(ahora: T0.AddSeconds(46)).Total);
    }

    [Fact]
    public void Latido_renueva_y_retrasa_la_poda()
    {
        using var modulo = Modulo();
        var alta = modulo.Alta(Alta(), T0);

        Assert.True(modulo.Latido(alta.Sesion!.Id, T0.AddSeconds(40)));
        Assert.Equal(1, modulo.Listar(ahora: T0.AddSeconds(80)).Total);
        Assert.False(modulo.Latido("s-9999", T0.AddSeconds(80)));
    }

    [Theory]
    [InlineData("http://demo.trycloudflare.com")]
    [InlineData("https://169.254.169.254/x")]
    [InlineData("https://localhost/x")]
    [InlineData("https://demo.example.com")]
    public void Url_fuera_de_allowlist_es_invalida(string url)
    {
        using var modulo = Modulo();

        var resultado = modulo.Alta(Alta(url: url), T0);

        Assert.Equal(EstadoAlta.Invalida, resultado.Estado);
        Assert.Equal(0, modulo.Listar(ahora: T0).Total);
    }

    [Fact]
    public void Baja_elimina_y_es_idempotente()
    {
        using var modulo = Modulo();
        var alta = modulo.Alta(Alta(), T0);

        Assert.True(modulo.Baja(alta.Sesion!.Id));
        Assert.False(modulo.Baja(alta.Sesion.Id));
        Assert.Equal(0, modulo.Listar(ahora: T0).Total);
    }

    [Fact]
    public void Desafio_es_de_un_solo_uso()
    {
        using var modulo = Modulo();
        var nonce = modulo.CrearDesafio("wvp-nonce", T0);

        Assert.True(modulo.ConsumirDesafio("wvp-nonce", nonce, T0.AddSeconds(1)));
        Assert.False(modulo.ConsumirDesafio("wvp-nonce", nonce, T0.AddSeconds(1)));
    }

    [Fact]
    public void Alta_con_nonce_usado_es_invalida()
    {
        using var modulo = Modulo();
        var nonce = modulo.CrearDesafio("wvp-test", T0);
        Assert.True(modulo.ConsumirDesafio("wvp-test", nonce, T0.AddSeconds(1)));

        var resultado = modulo.Alta(Alta(nonce: nonce), T0.AddSeconds(1));

        Assert.Equal(EstadoAlta.Invalida, resultado.Estado);
    }

    [Fact]
    public void Union_entrega_url_e_invitacion_solo_si_esta_viva()
    {
        using var modulo = Modulo();
        var alta = modulo.Alta(Alta(url: "https://sala.trycloudflare.com"), T0);

        var union = modulo.ObtenerUnion(alta.Sesion!.Id, T0.AddSeconds(1));
        var caducada = modulo.ObtenerUnion(alta.Sesion.Id, T0.AddSeconds(60));

        Assert.NotNull(union);
        Assert.Equal("https://sala.trycloudflare.com", union!.Url);
        Assert.Equal("tok-123", union.Invitacion);
        Assert.Null(caducada);
    }

    [Fact]
    public void Lista_filtra_por_isla_y_pagina()
    {
        using var modulo = Modulo();
        for (var i = 0; i < 5; i++)
        {
            modulo.Alta(Alta(peerId: $"wvp-{i:00}", isla: i % 2, epoch: 1), T0);
        }

        var islaCero = modulo.Listar(isla: "0", ahora: T0);
        var pagina = modulo.Listar(pagina: 2, tamano: 2, ahora: T0);

        Assert.Equal(3, islaCero.Total);
        Assert.Equal(5, pagina.Total);
        Assert.Equal(2, pagina.Items.Count);
        Assert.Equal(2, pagina.Pagina);
    }
}

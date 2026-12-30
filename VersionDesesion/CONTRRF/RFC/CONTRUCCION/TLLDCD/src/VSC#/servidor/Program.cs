using WoldVirtual.Servidor;
using WoldVirtual.Servidor.Modulos.Blockchain;
using WoldVirtual.Servidor.Modulos.BlockchainOficial;
using WoldVirtual.Servidor.Modulos.Cadena;
using WoldVirtual.Servidor.Modulos.Chat;
using WoldVirtual.Servidor.Modulos.Comun;
using WoldVirtual.Servidor.Modulos.Dao;
using WoldVirtual.Servidor.Modulos.Ipc;
using WoldVirtual.Servidor.Modulos.Lucia;
using WoldVirtual.Servidor.Modulos.Orquestador;
using WoldVirtual.Servidor.Modulos.Psnrl;
using WoldVirtual.Servidor.Modulos.Red;
using WoldVirtual.Servidor.Modulos.Sesiones;
using WoldVirtual.Servidor.Modulos.Tuneles;

var builder = WebApplication.CreateBuilder(args);
var port = int.TryParse(Environment.GetEnvironmentVariable("WVP_PORT"), out var configuredPort)
    ? configuredPort : 8765;
builder.WebHost.UseUrls($"http://0.0.0.0:{port}");

builder.Services.AddSingleton<BlockchainModule>();
builder.Services.AddSingleton<DaoModule>();
builder.Services.AddSingleton<TunnelModule>();
builder.Services.AddSingleton<SesionModule>(_ =>
{
    var archivo = Environment.GetEnvironmentVariable("WVP_SESIONES_FILE");
    return string.IsNullOrWhiteSpace(archivo) ? new SesionModule() : new SesionModule(archivo);
});
builder.Services.AddSingleton<LuciaModule>();
builder.Services.AddSingleton<BlockchainOficialModule>();
builder.Services.AddSingleton<PsnrlModule>();
builder.Services.AddSingleton<OrquestadorModule>();
builder.Services.AddSingleton<RedModule>();
builder.Services.AddSingleton<ChatModule>();
builder.Services.AddSingleton<CadenaEfimeraModule>();
builder.Services.AddSingleton<PuenteArchivosModule>();

var app = builder.Build();
app.UseWebSockets();

app.MapGet("/", (LuciaModule lucia, BlockchainOficialModule oficial, RedModule red) => Results.Ok(new
{
    producto = "WoldVirtualP2P3D",
    version = VersionInfo.ProductVersion,
    estado = "activo",
    servidor = "WoldVirtual.ServidorUnificado",
    modulos = new[]
    {
        "blockchain-local", "dao-presencia", "sesiones-p2p", "tunel-efimero", "puente-archivos-ipc",
        "lucia-python", "blockchain-oficial-python", "psnrl-efimero", "orquestador-lucia",
        "red-config", "chat-relay", "cadena-efimera-tuneles"
    },
    puertos = new { servidor = port, lucia = lucia.Puerto, blockchain_oficial = oficial.Puerto, red = red.Puertos }
}));

app.MapGet("/api/health", (BlockchainModule b, DaoModule d, TunnelModule t, SesionModule s,
    LuciaModule l, BlockchainOficialModule o, PsnrlModule p, OrquestadorModule q, RedModule r,
    ChatModule c, PuenteArchivosModule i, CadenaEfimeraModule ce) =>
    Results.Ok(ResumenServidor.Construir(b, d, t, s, l, o, p, q, r, c, i, ce)));

app.MapBlockchainEndpoints();
app.MapDaoEndpoints();
app.MapTunnelEndpoints();
app.MapSesionEndpoints();
app.MapLuciaEndpoints();
app.MapBlockchainOficialEndpoints();
app.MapPsnrlEndpoints();
app.MapOrquestadorEndpoints();
app.MapRedEndpoints();
app.MapChatEndpoints();
app.MapCadenaEndpoints();

var stop = app.Lifetime.ApplicationStopping;
var blockchainModule = app.Services.GetRequiredService<BlockchainModule>();
var daoModule = app.Services.GetRequiredService<DaoModule>();
var tunnelModule = app.Services.GetRequiredService<TunnelModule>();
var luciaModule = app.Services.GetRequiredService<LuciaModule>();
var oficialModule = app.Services.GetRequiredService<BlockchainOficialModule>();
var psnrlModule = app.Services.GetRequiredService<PsnrlModule>();
var orquestadorModule = app.Services.GetRequiredService<OrquestadorModule>();
var chatModule = app.Services.GetRequiredService<ChatModule>();
var ipcModule = app.Services.GetRequiredService<PuenteArchivosModule>();

// Orden intencional de inicio: cadena local, presencia DAO, cableado Python
// (LucIA, blockchain oficial, PSNRL, orquestador), relay de chat, puente IPC
// y, por último, el túnel efímero.
await blockchainModule.IniciarAsync(stop);
await daoModule.IniciarAsync(stop);
await luciaModule.IniciarAsync(stop);
await oficialModule.IniciarAsync(stop);
await psnrlModule.IniciarAsync(stop);
await orquestadorModule.IniciarAsync(stop);
await chatModule.IniciarAsync(stop);
await ipcModule.StartAsync(stop);

var ipcOnly = Environment.GetEnvironmentVariable("WVP_IPC_ONLY") == "1";
if (!ipcOnly) await tunnelModule.IniciarAsync(port, stop);
else Console.WriteLine("[servidor] Modo IPC local: HTTP y túneles desactivados.");

try
{
    if (ipcOnly)
    {
        try { await Task.Delay(Timeout.InfiniteTimeSpan, stop); }
        catch (OperationCanceledException) { }
    }
    else
    {
        await app.RunAsync();
    }
}
finally
{
    await tunnelModule.DetenerAsync();
    await ipcModule.StopAsync();
    await chatModule.DisposeAsync();
    luciaModule.DetenerProceso();
    oficialModule.DetenerProceso();
    await psnrlModule.DisposeAsync();
    await orquestadorModule.DisposeAsync();
    await luciaModule.DisposeAsync();
    await oficialModule.DisposeAsync();
    daoModule.Detener();
}

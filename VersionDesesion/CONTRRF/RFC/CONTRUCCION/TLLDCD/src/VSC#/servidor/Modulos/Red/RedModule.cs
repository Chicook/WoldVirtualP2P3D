using Visor3D.RedP2P;
using WoldVirtual.Servidor.Modulos.BlockchainOficial;
using WoldVirtual.Servidor.Modulos.Comun;
using WoldVirtual.Servidor.Modulos.Lucia;

namespace WoldVirtual.Servidor.Modulos.Red;

/// <summary>
/// Expone en el servidor la tabla de puertos C# del visor (<see cref="ConfigRed"/>)
/// junto a los puertos de los motores Python cableados (LucIA, blockchain oficial,
/// comunidad), para que cualquier cliente consulte el mapa completo de una vez.
/// </summary>
public sealed class RedModule
{
    public const int PuertoComunidad = 9876;

    private readonly int _puertoServidor;
    private readonly int _puertoLucia;
    private readonly int _puertoOficial;

    public RedModule(LuciaModule lucia, BlockchainOficialModule oficial)
    {
        _puertoServidor = Entorno.Puerto("WVP_PORT", 8765);
        _puertoLucia = lucia.Puerto;
        _puertoOficial = oficial.Puerto;
    }

    public object Puertos => new
    {
        instancia = ConfigRed.IndiceInstancia,
        motor_ws = ConfigRed.PuertoMotorWs,
        motor_instancia = ConfigRed.PuertoMotorInstancia,
        baliza_udp = ConfigRed.PuertoBalizaUdp,
        api_p2p = ConfigRed.PuertoApiP2P,
        api_p2p_instancia = ConfigRed.PuertoApiP2PInstancia,
        portal = ConfigRed.PuertoPortal,
        portal_max = ConfigRed.PuertoPortalMax,
        chat = ConfigRed.PuertoChat,
        chat_instancia = ConfigRed.PuertoChatInstancia,
        dao_modular_base = ConfigRed.PuertoDaoModularBase,
        dao_puente = ConfigRed.PuertoDaoPuente,
        webnodo = ConfigRed.PuertoWebNodo,
        servidor_unificado = _puertoServidor,
        lucia_puente = _puertoLucia,
        blockchain_oficial = _puertoOficial,
        comunidad_lucia = PuertoComunidad
    };

    public object Resumen => new
    {
        instancia = ConfigRed.IndiceInstancia,
        motor_ws = ConfigRed.PuertoMotorWs,
        baliza_udp = ConfigRed.PuertoBalizaUdp,
        api_p2p = ConfigRed.PuertoApiP2P,
        chat = ConfigRed.PuertoChat
    };
}

public static class RedEndpoints
{
    public static IEndpointRouteBuilder MapRedEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/red/puertos", (RedModule red) => Results.Ok(red.Puertos));
        return endpoints;
    }
}

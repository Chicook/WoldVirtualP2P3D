using WoldVirtual.Servidor.Modulos.Blockchain;
using WoldVirtual.Servidor.Modulos.BlockchainOficial;
using WoldVirtual.Servidor.Modulos.Cadena;
using WoldVirtual.Servidor.Modulos.Chat;
using WoldVirtual.Servidor.Modulos.Dao;
using WoldVirtual.Servidor.Modulos.Ipc;
using WoldVirtual.Servidor.Modulos.Lucia;
using WoldVirtual.Servidor.Modulos.Orquestador;
using WoldVirtual.Servidor.Modulos.Psnrl;
using WoldVirtual.Servidor.Modulos.Red;
using WoldVirtual.Servidor.Modulos.Sesiones;
using WoldVirtual.Servidor.Modulos.Tuneles;

namespace WoldVirtual.Servidor.Modulos.Comun;

/// <summary>
/// Estado agregado del servidor unificado. Conserva las claves históricas de
/// <c>/api/health</c> (ok, version, blockchain, dao, tunel, sesiones) y añade un
/// bloque por cada módulo cableado.
/// </summary>
public static class ResumenServidor
{
    public static object Construir(
        BlockchainModule blockchain, DaoModule dao, TunnelModule tunnel, SesionModule sesiones,
        LuciaModule lucia, BlockchainOficialModule oficial, PsnrlModule psnrl,
        OrquestadorModule orquestador, RedModule red, ChatModule chat, PuenteArchivosModule ipc,
        CadenaEfimeraModule cadena)
    {
        return new
        {
            ok = true,
            version = WoldVirtual.Servidor.VersionInfo.ProductVersion,
            servidor = "unificado",
            blockchain = blockchain.Estado,
            dao = new { miembros = dao.TotalMiembrosEnLinea },
            tunel = tunnel.Estado,
            sesiones = new { vivas = sesiones.Vivas },
            lucia = lucia.Estado,
            blockchain_oficial = oficial.Estado,
            psnrl = psnrl.Estado,
            orquestador = orquestador.Estado,
            red = red.Resumen,
            chat = chat.Estado,
            cadena = cadena.Resumen,
            ipc = new { activo = ipc.Activo, raiz = ipc.Root }
        };
    }
}

#nullable enable

using System;
using System.IO;
using Visor3D.Seguridad;

namespace Visor3D
{
    /// <summary>
    /// Alta de una cuenta local sin abrir la ventana:
    /// <c>Visor.exe --alta-usuario &lt;usuario&gt; &lt;clave&gt;</c>.
    ///
    /// Escribe las dos piezas que lee el login (perfil con «nombre» y
    /// credenciales con «username»), comprueba con la misma función que usa la
    /// ventana y devuelve 0 solo si el usuario puede entrar. Sirve para preparar
    /// varios usuarios de prueba en el mismo equipo usando <c>WVP_PROFILE_ROOT</c>.
    /// </summary>
    internal static class AltaUsuarioCli
    {
        /// <summary>
        /// Comprueba el login de una cuenta ya creada, sin escribir nada:
        /// <c>Visor.exe --verificar-usuario &lt;usuario&gt; &lt;clave&gt;</c>.
        /// Devuelve 0 si entraría.
        /// </summary>
        public static int Verificar(string[] args, int indice)
        {
            if (args.Length < indice + 3)
            {
                Console.Error.WriteLine("Uso: --verificar-usuario <usuario> <clave>");
                return 2;
            }

            string usuario = args[indice + 1].Trim();
            string clave = args[indice + 2];

            bool entra = CredencialesLocales.Validar(PerfilUsuario.CredencialesPath, "username", usuario, clave, out _)
                      && CredencialesLocales.Validar(PerfilUsuario.PerfilPath, "nombre", usuario, clave, out _);

            string uuid = CredencialesLocales.ObtenerUuid(PerfilUsuario.PerfilPath, "nombre", usuario);
            Console.WriteLine($"{{\"usuario\":\"{usuario}\",\"uuid\":\"{uuid}\",\"puede_entrar\":{(entra ? "true" : "false")}}}");
            return entra ? 0 : 1;
        }

        public static int Ejecutar(string[] args, int indice)
        {
            if (args.Length < indice + 3)
            {
                Console.Error.WriteLine("Uso: --alta-usuario <usuario> <clave>");
                return 2;
            }

            string usuario = args[indice + 1].Trim();
            string clave = args[indice + 2];
            if (usuario.Length == 0 || clave.Length == 0)
            {
                Console.Error.WriteLine("Usuario o clave vacíos.");
                return 2;
            }

            try
            {
                string rutaCredenciales = PerfilUsuario.CredencialesPath;
                string rutaPerfil = PerfilUsuario.PerfilPath;
                Directory.CreateDirectory(PerfilUsuario.BaseDir);
                Directory.CreateDirectory(PerfilUsuario.UserDir);

                CredencialesLocales.Crear(rutaCredenciales, "username", usuario, clave);
                CredencialesLocales.Crear(rutaPerfil, "nombre", usuario, clave);

                bool entra = CredencialesLocales.Validar(rutaCredenciales, "username", usuario, clave, out _)
                          && CredencialesLocales.Validar(rutaPerfil, "nombre", usuario, clave, out _);

                string uuid = CredencialesLocales.ObtenerUuid(rutaPerfil, "nombre", usuario);
                Console.WriteLine($"{{\"usuario\":\"{usuario}\",\"perfil\":\"{rutaPerfil}\",\"uuid\":\"{uuid}\",\"puede_entrar\":{(entra ? "true" : "false")}}}");
                return entra ? 0 : 3;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"No se pudo crear la cuenta: {ex.Message}");
                return 4;
            }
        }
    }
}

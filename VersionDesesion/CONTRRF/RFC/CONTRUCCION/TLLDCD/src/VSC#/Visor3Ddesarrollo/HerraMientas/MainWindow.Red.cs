using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net.Http;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Reflection;
using System.Management;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Effects;
using System.Windows.Media.Imaging;
using Microsoft.Win32;
using Visor3D.Chat;
using Visor3D.RedP2P;
using Visor3D.RedP2P.Tuneles;
using Visor3D.Seguridad;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;
using Visor3D.Update;

namespace Visor3D
{
    // Extraído de MainWindow.xaml.cs (R-05): red P2P, portal WebNodo, túneles
    // públicos, tokens de invitación, IPC de la DAO y validación de túneles.
    // Los miembros originales quedaron consolidados en MainWindow.xaml.cs
    // (versión vigente); este partial se conserva vacío para no duplicar miembros.
    public partial class MainWindow : Window
    {
    }
}

using System;
using System.Reflection;
using Visor3D.Seguridad;

var method = typeof(ArranqueSeguro).GetMethod("LocalizarPython", BindingFlags.NonPublic | BindingFlags.Static);
var interpreter = method.Invoke(null, new object[] { "E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src" });
Console.WriteLine($"Interprete: {interpreter}");
bool blocked = ArranqueSeguro.Bloquea();
Console.WriteLine($"Bloquea: {blocked}");
return interpreter is null || blocked ? 1 : 0;

// csharp-map slice 4's test canary (S29, S30, S94, S95, S96b): built only into a test copy of
// CsMap under scan-results/, never into .csharp-tool/. It reads the manifest's one `canary` line,
// `<action> <argument>`, and acts once the first Roslyn assembly loads (after Main registered the
// Resolving handler). A refused action logs its exception type and exits 70; an action the
// profile allows logs `ok` and lets the run go on.
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;

static class Canary
{
    static string action;

    [ModuleInitializer]
    internal static void Init()
    {
        var args = Environment.GetCommandLineArgs();
        if (args.Length < 2) return;
        try { action = File.ReadAllLines(args[^1]).Where(l => l.StartsWith("canary\t", StringComparison.Ordinal)).Select(l => l[7..]).FirstOrDefault(); }
        catch (IOException) { return; }
        if (action == null) return;
        AppDomain.CurrentDomain.AssemblyLoad += OnLoad;
    }

    static void OnLoad(object sender, AssemblyLoadEventArgs e)
    {
        if (e.LoadedAssembly.GetName().Name != "Microsoft.CodeAnalysis") return;
        AppDomain.CurrentDomain.AssemblyLoad -= OnLoad;
        var sp = action.IndexOf(' ');
        string verb = sp < 0 ? action : action[..sp], arg = sp < 0 ? "" : action[(sp + 1)..];
        try
        {
            switch (verb)
            {
                case "tcp":
                    var c = arg.LastIndexOf(':');
                    using (var t = new TcpClient()) t.Connect(arg[..c], int.Parse(arg[(c + 1)..], CultureInfo.InvariantCulture));
                    break;
                case "write": File.WriteAllText(arg, "canary\n"); break;
                case "read": Console.Error.WriteLine("CsMap: canary read " + File.ReadAllText(arg).Length); break;
                case "stat": Console.Error.WriteLine("CsMap: canary stat " + new FileInfo(arg).Length); break;
                case "sh":
                    using (var p = Process.Start(new ProcessStartInfo("/bin/sh", new[] { "-c", "echo ran > " + arg }) { UseShellExecute = false }))
                        p.WaitForExit();
                    break;
                case "resolve":
                    try { AssemblyLoadContext.Default.LoadFromAssemblyName(new AssemblyName(arg)); }
                    catch (FileNotFoundException) { Console.Error.WriteLine("CsMap: canary resolve not loaded"); }
                    break;
                case "loadfrom": Assembly.LoadFrom(arg); break;
                case "culture":
                    CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.DefaultThreadCurrentCulture = new CultureInfo(arg);
                    CultureInfo.CurrentUICulture = CultureInfo.CurrentCulture = new CultureInfo(arg);
                    break;
                default: throw new InvalidOperationException("unknown canary " + verb);
            }
            Console.Error.WriteLine("CsMap: canary " + verb + " ok");
        }
        catch (Exception x)
        {
            Console.Error.WriteLine("CsMap: canary " + verb + " refused: " + x.GetType().Name);
            Environment.Exit(70);
        }
    }
}

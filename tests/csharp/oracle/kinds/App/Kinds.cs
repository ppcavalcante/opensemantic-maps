// csharp-map slice 4, S32 (C30, C49 (a), (d), C91): one oracle site per in-kind use at C49 (a)'s
// line, none for an out kind. `// S <kind> <id>` marks the line that must carry the site; a
// `// none` line must carry no site.
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading.Tasks;

namespace Kinds;

public class Uses
{
    public event EventHandler Changed;

    public async Task M(string p, Stream s, List<int> xs, Dictionary<string, int> d)
    {
        var a = File.ReadAllText(p);                                  // S call System.IO.File.ReadAllText
        var b = s
            .ReadByte();                                              // (the chain head's line above)
        var n = s.Length;                                             // S ref System.IO.Stream.Length
        s.Position = 0;                                               // S write System.IO.Stream.Position
        var e = d["k"];                                               // S ref System.Collections.Generic.Dictionary`2.Item
        d["k"] = 1;                                                   // S write System.Collections.Generic.Dictionary`2.Item
        var sb = new StringBuilder();                                 // S call System.Text.StringBuilder
        var fs = new FileStream(p, FileMode.Open) { Position = 1 };   // S call System.IO.FileStream
        var dd = new Dictionary<string, int> { ["x"] = 1 };           // S call System.Collections.Generic.Dictionary`2
        AppDomain.CurrentDomain.UnhandledException += (o, ev) => { }; // S write System.AppDomain.UnhandledException
        var len = s?.Length;                                          // S ref System.IO.Stream.Length
        var m = nameof(File.ReadAllText);                             // none
        var t = typeof(File);                                         // none
        var isS = s is MemoryStream;                                  // none
        var mode = FileMode.Open;                                     // none
        var max = int.MaxValue;                                       // none
        foreach (var x in xs) { }                                     // none
        using (var ms = new MemoryStream()) { }                       // S call System.IO.MemoryStream
        await Task.Yield();                                           // S call System.Threading.Tasks.Task.Yield
        var str = $"{p}";                                             // none
        Func<string, bool> f = File.Exists;                           // none
    }
}

[Obsolete]                                                            // S attr System.ObsoleteAttribute
public class Attributed { }

// csharp-map slice 4, S25 (C49 (d), C91, C92): one use per site kind, in and out, through the
// oracle and the map (s25.yaml). A `ruleid` line is a map point and an oracle site of the named
// rule's api at the next line; an `ok` line is neither.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices.ComTypes;
using System.Threading.Tasks;

namespace S25;

public class Kinds
{
    public async Task M(string p, Stream s, Dictionary<string, string> d, List<string> xs, decimal m, decimal n, Task t,
        System.Timers.Timer timer, System.Timers.ElapsedEventHandler h)
    {
        // in: a static call
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        var a = File.ReadAllText(p);
        // in: an instance call in a chain, at the chain head
        // ruleid: poi-csharp-sink-file-read--System-IO-Stream-ReadByte
        var b = s
            .ReadByte();
        // in: a member read
        // ruleid: poi-csharp-source-file-read--System-IO-Stream-Length
        var c = s.Length;
        // in: a member write
        // ruleid: poi-csharp-sink-file-write--System-IO-Stream-Position
        s.Position = 0;
        // in: a static field read
        // ruleid: poi-csharp-source-file-read--System-IO-Path-DirectorySeparatorChar
        var sep = Path.DirectorySeparatorChar;
        // in: an indexer read and write, as its metadata property
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-Dictionary_x60_2-Item
        var e = d["k"];
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-Dictionary_x60_2-Item
        d["k"] = p;
        // in: a construction
        // ruleid: poi-csharp-sink-file-read--System-IO-FileStream
        var fs = new FileStream(p, FileMode.Open);
        // in: an object-initializer member, at the `new`
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        var psi = new ProcessStartInfo
        {
            FileName = p,
        };
        // in: an event subscription (on a typed local: the map types no receiver reached through
        // AppDomain.CurrentDomain, a chain; slice-4.md)
        AppDomain dom = AppDomain.CurrentDomain;
        // ruleid: poi-csharp-entrypoint-event--System-AppDomain-UnhandledException
        dom.UnhandledException += (o, ev) => { };
        // in: an explicit enumerator call
        // ruleid: poi-csharp-propagator-collection--System-Collections-Generic-List_x60_1-GetEnumerator
        var en = xs.GetEnumerator();
        // out: nameof
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        var name = nameof(File.ReadAllText);
        // out: a method group passed as a value (C91)
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        Func<string, string> g = File.ReadAllText;
        // out: type-only references
        // ok: poi-csharp-sink-file-read--System-IO-FileStream
        var ty = typeof(FileStream);
        // ok: poi-csharp-sink-file-read--System-IO-FileStream
        var isf = s is FileStream;
        // ok: poi-csharp-sink-file-read--System-IO-FileStream
        FileStream decl = null;
        // ok: poi-csharp-sink-file-read--System-IO-FileStream
        var cast = (FileStream)s;
        // out: a user-defined operator written as an operator (C91)
        // ok: poi-csharp-propagator-format--System-Decimal-op__Addition
        var sum = m + n;
        // out: calls the compiler adds (foreach, await, an interpolated string)
        // ok: poi-csharp-propagator-collection--System-Collections-Generic-List_x60_1-GetEnumerator
        foreach (var x in xs) { }
        // ok: poi-csharp-propagator-copy--System-Threading-Tasks-Task-GetAwaiter
        await t;
        // ok: poi-csharp-propagator-format--System-Runtime-CompilerServices-DefaultInterpolatedStringHandler-AppendFormatted
        var str = $"{p}{c}";
        // in: a nested initializer's member, at the outermost `new`, and the member that holds
        // it, an initializer member the map's construction form also matches there
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName, poi-csharp-sink-process-exec--System-Diagnostics-Process-StartInfo
        var pr = new Process { StartInfo = { FileName = p } };
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-IDictionary_x60_2-Item
        var env = new ProcessStartInfo { Environment = { ["K"] = p } };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName, poi-csharp-sink-process-exec--System-Diagnostics-Process-StartInfo
        var pr2 = new Process
        {
            StartInfo =
            {
                FileName = p,
            },
        };
        // in: a compound assignment and an increment read their target, a read label's point
        // ruleid: poi-csharp-source-file-read--System-IO-Stream-ReadTimeout
        s.ReadTimeout += 1;
        // ruleid: poi-csharp-source-file-read--System-IO-Stream-ReadTimeout
        s.ReadTimeout++;
        // ruleid: poi-csharp-source-file-read--System-IO-Stream-ReadTimeout
        --s.ReadTimeout;
        // ruleid: poi-csharp-sink-file-write--System-IO-Stream-WriteTimeout
        s.WriteTimeout += 1;
        // out: a deconstruction's target is a write, not a read label's point; in: a write label's
        // ruleid: poi-csharp-sink-file-write--System-IO-Stream-WriteTimeout
        (s.ReadTimeout, s.WriteTimeout) = (1, 2);
        FILETIME ft = default;
        // out: an `out` operand is a write, not a read label's point
        // ok: poi-csharp-source-file-read--System-Runtime-InteropServices-ComTypes-FILETIME-dwLowDateTime
        int.TryParse(p, out ft.dwLowDateTime);
        // ruleid: poi-csharp-sink-file-write--System-Runtime-InteropServices-ComTypes-FILETIME-dwHighDateTime
        int.TryParse(p, out ft.dwHighDateTime);
        // ruleid: poi-csharp-source-file-read--System-Runtime-InteropServices-ComTypes-FILETIME-dwLowDateTime
        var lo = ft.dwLowDateTime;
        // in: a subscription; out: an unsubscription (C49 (d) lists subscription only)
        // ruleid: poi-csharp-entrypoint-event--System-Timers-Timer-Elapsed
        timer.Elapsed += h;
        // ok: poi-csharp-entrypoint-event--System-Timers-Timer-Elapsed
        timer.Elapsed -= h;
        // in: a construct, as a call (03's forms_for)
        // ruleid: poi-csharp-sink-code-eval--csharp-unsafe
        unsafe { }
    }
}

// in: an attribute use, on its name's line; out: its named argument (no form; see slice-4.md)
// ruleid: poi-csharp-guard-authz--System-ObsoleteAttribute
[Obsolete("x",
// ok: poi-csharp-sink-file-write--System-ObsoleteAttribute-DiagnosticId
    DiagnosticId = "D1")]
public class Attributed { }

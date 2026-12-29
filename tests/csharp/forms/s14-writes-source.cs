// csharp-map slice 2 (review round 3 cause C; adversarial a1-writes.cs, a2-init-source.cs): a
// member labelled outside WRITE_ROLES is written, so gets no point, as a nested deconstruction's
// element, an `out` argument and an initializer's member; `ref`, `in` and plain arguments, and an
// initializer's right-hand side, are reads
using System.Collections.Generic;
using System.Diagnostics;
using Demo;

class W
{
    void M(Holder h, Holder g, ProcessStartInfo a, ProcessStartInfo b, Dictionary<string, string> d,
           string s, string cmd)
    {
        // ruleid: poi-csharp-source-env--Demo-Holder-Num
        var r = h.Num;
        // ok: poi-csharp-source-env--Demo-Holder-Num
        ((h.Num, s), s) = ((1, "q"), "r");
        // ok: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        (s, (a.WorkingDirectory, s)) = ("r", ("p", "q"));
        // ok: poi-csharp-source-env--System-Collections-Generic-Dictionary_x60_2-Item
        ((d["k"], s), s) = (("p", "q"), "r");
        // ok: poi-csharp-source-env--Demo-Holder-Num
        (((h.Num, s), s), s) = (((1, "q"), "r"), "t");
        // ok: poi-csharp-source-env--Demo-Holder-Num
        int.TryParse(s, out h.Num);
        // ok: poi-csharp-source-env--System-Collections-Generic-Dictionary_x60_2-Item
        Take(s, out d["k"]);
        // ok: poi-csharp-source-env--Demo-Holder-Num
        Two(out h.Num, out  g.Num);
        // ruleid: poi-csharp-source-env--Demo-Holder-Num
        Bump(ref h.Num);
        // ruleid: poi-csharp-source-env--Demo-Holder-Num
        Read(in h.Num);
        // ruleid: poi-csharp-source-env--Demo-Holder-Num
        Use(h.Num, outer.Num);
        // ok: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        var p = new ProcessStartInfo { WorkingDirectory = "x" };
        // ok: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        var p2 = new ProcessStartInfo(cmd) { WorkingDirectory = "x" };
        // ok: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        ProcessStartInfo p3 = new() { WorkingDirectory = "x" };
        // ok: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        var p5 = new System.Diagnostics.ProcessStartInfo { WorkingDirectory = "x" };
        // ok: poi-csharp-source-env--System-Collections-Generic-Dictionary_x60_2-Item
        var dd = new Dictionary<string, string> { ["k"] = cmd };
        // ok: poi-csharp-source-env--System-Collections-Generic-Dictionary_x60_2-Item
        Dictionary<string, string> d2 = new() { ["k"] = cmd };
        // ok: poi-csharp-source-env--Demo-Holder-Num
        var hh = new Holder { Num = 1 };
        // ok: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        var hp = new Holder { Psi = { WorkingDirectory = "x" } };
        // ok: poi-csharp-source-env--System-Collections-Generic-Dictionary_x60_2-Item
        var hm = new Holder { Map = { ["k"] = cmd } };
        // ruleid: poi-csharp-source-env--System-Diagnostics-ProcessStartInfo-WorkingDirectory
        var p4 = new ProcessStartInfo { FileName = b.WorkingDirectory };
        // ruleid: poi-csharp-source-env--Demo-Holder-Num
        var h2 = new Holder { Num = g.Num };
        // ruleid: poi-csharp-source-env--System-Collections-Generic-Dictionary_x60_2-Item
        var d3 = new Dictionary<string, string> { ["k"] = d["j"] };
    }
}

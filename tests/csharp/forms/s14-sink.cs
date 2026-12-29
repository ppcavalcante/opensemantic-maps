// csharp-map slice 2, S14 (C28 (1), (2), C51, C71): static and typed forms.
// Static: probe-1 §1 and §8; typed: probe-1 §2, probe-2 §3, red-team-1 t10.
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;

class S14
{
    Process fld;
    Process Prop { get; set; }

    void Static(string p)
    {
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        File.ReadAllText(p);
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        System.IO.File.ReadAllText(p);
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        global::System.IO.File.ReadAllText(p);
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        File.ReadAllText<int>(p);
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        File.ReadAllText<int, string>(p);
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        Other.ReadAllText(p);
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        o.ReadAllText(p);
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        File.ReadAllBytes(p);
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        Run(File.ReadAllText);
    }

    void Typed(Process par, Process? nul, System.Diagnostics.Process qual, List<Process> list, Other other)
    {
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        par.Kill();
        // a generic instance call with type arguments (probe-1 §8; slice 2 review item 3)
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        par.Kill<int>();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        par?.Kill<int, string>();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        par?.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        fld.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        fld?.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        this.fld.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        this.fld?.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        Prop.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        Prop?.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        nul.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        nul?.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        qual.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        qual?.Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        new Process().Kill();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        foreach (Process e in list) { e.Kill(); }
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        foreach (var e in list) { e?.Kill(); }
        Process loc = new Process();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        loc.Kill();
        Process tt = new();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        tt?.Kill();
        var vv = new Process();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        vv.Kill();
        var s = Process.GetProcessById(1);
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        s.Kill();
        var s2 = System.Diagnostics.Process.Start("x");
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        s2?.Kill();
        var o2 = other.Make();
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        o2.Kill();
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        other.Kill();
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        other?.Kill();
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-Process-Kill
        Kill();
    }

    void Generic(List<int> l1, List<List<string>> l2, Dictionary<string, int> d2, System.Collections.Generic.Dictionary<string, List<int>> d3, Other other)
    {
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-List_x60_1-Add
        l1.Add(1);
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-List_x60_1-Add
        l1?.Add(1);
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-List_x60_1-Add
        l2.Add(null);
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-Dictionary_x60_2-Add
        d2.Add("a", 1);
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-Dictionary_x60_2-Add
        d2?.Add("a", 1);
        // ruleid: poi-csharp-sink-file-write--System-Collections-Generic-Dictionary_x60_2-Add
        d3.Add("a", null);
        // ok: poi-csharp-sink-file-write--System-Collections-Generic-List_x60_1-Add
        other.Add(1);
    }

    void Sub(FileStream fs, Stream st, MemoryStream ms, byte[] b)
    {
        // ruleid: poi-csharp-sink-file-read--System-IO-Stream-Read
        fs.Read(b, 0, 1);
        // ruleid: poi-csharp-sink-file-read--System-IO-Stream-Read
        st.Read(b, 0, 1);
        // ruleid: poi-csharp-sink-file-read--System-IO-Stream-Read
        fs?.Read(b, 0, 1);
        // ok: poi-csharp-sink-file-read--System-IO-Stream-Read
        ms.Read(b, 0, 1);
    }
}

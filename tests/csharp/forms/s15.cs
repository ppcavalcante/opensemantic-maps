// csharp-map slice 2, S15 (C28 (3), C53, C91): construction is the type's id (probe-1 §3,
// probe-3 §2); an initializer member's point is at the `new` expression's first line.
using System.Diagnostics;

class S15
{
    // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
    ProcessStartInfo fieldInit = new();

    void M(string p, ProcessStartInfo typed)
    {
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName, poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        var a = new ProcessStartInfo(p) { FileName = p };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        ProcessStartInfo b = new(p);
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        var c = new System.Diagnostics.ProcessStartInfo();
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName, poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        var d = new ProcessStartInfo
        {
            // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
            FileName = p
        };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName, poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        var e = new ProcessStartInfo { FileName = p, Arguments = p };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName, poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        ProcessStartInfo f = new() { Arguments = p, FileName = p };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        typed.FileName = p;
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        var g = new Psi2 { FileName = p };
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        var h = new Psi2 { FileName = p };
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        Run(new() { FileName = p });
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
        var i = ProcessStartInfo.Parse(p);
        // a nested member initializer sets the holder's existing object (review item 11; adversarial repro d8.cs)
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        var j = new Process { StartInfo = { FileName = p, Arguments = "-c" } };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        var k = new System.Diagnostics.Process() { StartInfo = { Arguments = "-c", FileName = p } };
        // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        Process l = new() { StartInfo = { FileName = p } };
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        var m = new Process { StartInfo = { Arguments = p } };
        // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo-FileName
        var n = new Other { StartInfo = { FileName = p } };
    }
}

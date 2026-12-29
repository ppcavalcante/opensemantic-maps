// csharp-map slice 2 (review item 10; adversarial repro d5.cs): `nameof` reads no member, so a
// member named inside it gets no point; the same member read outside it does.
using System;
using System.Diagnostics;

class C
{
    void M(Process p)
    {
        // ok: poi-csharp-source-env--System-Environment-CurrentDirectory
        var n1 = nameof(Environment.CurrentDirectory);
        // ok: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        var n2 = nameof(p.HasExited);
        // ok: poi-csharp-source-env--System-Environment-CurrentDirectory
        Log(nameof(System.Environment.CurrentDirectory), 1);
        // ruleid: poi-csharp-source-env--System-Environment-CurrentDirectory
        var cwd = Environment.CurrentDirectory;
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        var done = p.HasExited;
    }
}

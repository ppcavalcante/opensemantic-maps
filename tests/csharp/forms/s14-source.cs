// csharp-map slice 2, S14: a property labelled outside WRITE_ROLES gets its reads, not its writes
using System.Diagnostics;

class S14Source
{
    void M(Process par, Process? nul, Process other)
    {
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        var a = par.HasExited;
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        var b = nul?.HasExited;
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        if (par.HasExited) { }
        // ok: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        par.HasExited = true;
        // a read on an assignment's right-hand side (slice 2 review item 1)
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        other.HasExited = par.HasExited;
        // a target is a write wherever it stands: a chained assignment's inner target, a tuple
        // deconstruction's elements, a `?.` target (review round 2 item 7; adversarial repro f1-writes.cs)
        // ok: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        par.HasExited = other.HasExited = false;
        // ok: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        (par.HasExited, other.HasExited) = (true, false);
        // ok: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        nul?.HasExited = true;
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        par.HasExited = other.HasExited = nul.HasExited;
        // a compound assignment reads its target
        // ruleid: poi-csharp-source-ipc--System-Diagnostics-Process-HasExited
        par.HasExited |= true;
    }
}

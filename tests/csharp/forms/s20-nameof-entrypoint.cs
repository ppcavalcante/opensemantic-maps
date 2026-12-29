// csharp-map slice 2 (review item 10): an event named inside `nameof` is no subscription.
using System;
using System.Diagnostics;

class C
{
    void M(Process p)
    {
        // ok: poi-csharp-entrypoint-event-handler--System-Diagnostics-Process-Exited
        var n = nameof(p.Exited);
        // ruleid: poi-csharp-entrypoint-event-handler--System-Diagnostics-Process-Exited
        p.Exited += (s, e) => { };
    }
}

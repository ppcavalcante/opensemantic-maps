// csharp-map slice 2, S91 (C91; review round 2 item 11, adversarial repro f5-index-init.cs): an
// index initializer on a mapped indexer is a point at the `new` expression's first line, in each
// spelling; the indexer's own read and write stay points.
using System.Collections.Generic;
using Demo;

class F5
{
    void M(string cmd, Dictionary<string, string> dd)
    {
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        var d = new Dictionary<string, string> { ["k"] = cmd };
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        Dictionary<string, string> d2 = new() { ["k"] = cmd };
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        var d3 = new System.Collections.Generic.Dictionary<string, string>(4)
        {
            ["a"] = "1",
            ["k"] = cmd,
        };
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        dd["k"] = cmd;
        // an index initializer inside a member initializer, one level deep (review round 3 cause D;
        // adversarial a3-index-init.cs L27)
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        var h = new Holder { Map = { ["k"] = cmd } };
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        var h2 = new Demo.Holder(1) { Map = { ["a"] = "1", ["k"] = cmd } };
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        Holder h3 = new() { Map = { ["k"] = cmd } };
        // a sink's writes are points wherever they stand: an `out` argument, a nested
        // deconstruction's element (round 3 cause C)
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        Take(out dd["k"]);
        // ruleid: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        ((dd["k"], cmd), cmd) = (("p", "q"), "r");
        // a collection initializer calls Add, not the indexer
        // ok: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        var d4 = new Dictionary<string, string> { { "k", cmd } };
        // ok: poi-csharp-sink-process-exec--System-Collections-Generic-Dictionary_x60_2-Item
        var l = new List<string> { cmd };
    }
}

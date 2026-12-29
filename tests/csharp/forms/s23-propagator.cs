// csharp-map slice 2, S23 (C28 (7), C51): an extension method on a typed receiver, with `?.`, and in
// its static spelling (s23-sink.cs holds the constructs' half).
using System;

class Extensions
{
    void M(string s, string x, object nul)
    {
        // ruleid: poi-csharp-propagator-copy--System-MemoryExtensions-AsSpan
        var a = s.AsSpan(x);
        // ruleid: poi-csharp-propagator-copy--System-MemoryExtensions-AsSpan
        var b = MemoryExtensions.AsSpan(s, x);
        // ruleid: poi-csharp-propagator-copy--System-MemoryExtensions-AsSpan
        var b2 = s?.AsSpan();
        // ok: poi-csharp-propagator-copy--System-MemoryExtensions-AsSpan
        var b3 = nul.AsSpan();
    }
}

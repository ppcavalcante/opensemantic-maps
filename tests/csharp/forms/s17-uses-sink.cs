// csharp-map slice 2, S17 (review item 8; adversarial repro d6.cs): every attribute use is a point
// at the attribute's name (C49 (a), (d)): on a method with no body, a property, a field, a
// parameter and a class.
using System.ComponentModel.DataAnnotations;
using System.Runtime.InteropServices;
using Microsoft.AspNetCore.Authorization;

static partial class Native
{
    // ruleid: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    [DllImport("libc", EntryPoint = "system")]
    public static extern int Exec(string cmd);
}

// another attribute on each shape is no point (review round 2 item 5)
abstract class Decoys
{
    // ok: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    [Other] public string X { get; set; }
    // ok: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    [Other] public string f;
    // ok: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    [Other] static extern void E();
    // ok: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    [Other] public abstract void Abs();
    // ok: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    void M([Other] string v) { }
    // ok: poi-csharp-sink-process-exec--System-Runtime-InteropServices-DllImportAttribute
    abstract void N([Other] string v);
}

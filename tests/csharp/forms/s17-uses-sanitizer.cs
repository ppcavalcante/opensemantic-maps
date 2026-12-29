// csharp-map slice 2, S17 (review item 8; adversarial repro d6.cs): every attribute use is a point
// at the attribute's name (C49 (a), (d)): on a method with no body, a property, a field, a
// parameter and a class.
using System.ComponentModel.DataAnnotations;
using System.Runtime.InteropServices;
using Microsoft.AspNetCore.Authorization;

interface IFoo
{
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Required] string Name { get; }
}

public abstract class Dto
{
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Required] public string Name { get; set; }
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Required]
    public string Name2 => "x";
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Required] public string field1;
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Required] private int f2 = 3;
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Required] public string Name4 { get; init; } = "a";
    public void Set(
        // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
        [Required] string v) { }
    // ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    public abstract void Abs([Required] string v);
}

// ruleid: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
[Required]
public class Control { }

// another attribute on each shape is no point (review round 2 item 5)
abstract class Decoys
{
    // ok: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Other] public string X { get; set; }
    // ok: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Other] public string f;
    // ok: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Other] static extern void E();
    // ok: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    [Other] public abstract void Abs();
    // ok: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    void M([Other] string v) { }
    // ok: poi-csharp-sanitizer-allowlist--System-ComponentModel-DataAnnotations-RequiredAttribute
    abstract void N([Other] string v);
}

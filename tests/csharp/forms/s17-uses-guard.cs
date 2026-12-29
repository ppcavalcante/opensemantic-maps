// csharp-map slice 2, S17 (review item 8; adversarial repro d6.cs): every attribute use is a point
// at the attribute's name (C49 (a), (d)): on a method with no body, a property, a field, a
// parameter and a class.
using System.ComponentModel.DataAnnotations;
using System.Runtime.InteropServices;
using Microsoft.AspNetCore.Authorization;

interface IFoo
{
    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Authorize] void Go();
}

public abstract class Dto
{
    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Authorize] public string Secret { get; set; }
    public void Set(
        // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
        [Authorize] string v) { }
}

// another attribute on each shape is no point (review round 2 item 5)
abstract class Decoys
{
    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Other] public string X { get; set; }
    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Other] public string f;
    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Other] static extern void E();
    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Other] public abstract void Abs();
    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    void M([Other] string v) { }
    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    abstract void N([Other] string v);
}

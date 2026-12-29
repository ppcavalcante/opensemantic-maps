// csharp-map slice 2, S17 (review item 5): with no handler base in the surface, a guard attribute
// on a class with a base, and on one without, is a class point; on a method, a method point.
using Microsoft.AspNetCore.Authorization;

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Authorize]
class Derived : SomeBase
{
    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Authorize]
    public void Act() { }
}

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Authorize]
class Alone
{
}

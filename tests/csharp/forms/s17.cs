// csharp-map slice 2, S17 (C28 (5), C48, C49 (a)): a point on the attribute name's line, on a
// method (anchored through $M) and on a class, in the short, `Attribute` and qualified spellings.
using Microsoft.AspNetCore.Authorization;

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Authorize]
class S1
{
    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Authorize]
    public void Short() { }  // L1

    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [AuthorizeAttribute]
    public void Long() { }  // L2

    [HttpGet]
    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Microsoft.AspNetCore.Authorization.Authorize(Roles = "x")]
    public void Qualified() { }  // L3

    // ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
    [Authorized]
    public void Other() { }
}

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[AuthorizeAttribute]
class S2 { }

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Microsoft.AspNetCore.Authorization.Authorize(Roles = "x")]
class S3 : Base { }

// ok: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Other.Authorize]
class S4 { }

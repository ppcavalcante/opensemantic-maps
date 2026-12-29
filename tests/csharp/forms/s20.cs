// csharp-map slice 2, S20 (C48, C55; red-team-1 t9): [Authorize] on a controller with two actions,
// one of them [AllowAnonymous]: two guard points at the attribute's line, one per action.
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Authorize]  // L1
public class GController : ControllerBase
{
    public IActionResult A(string q) => Ok();

    // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AllowAnonymousAttribute
    [AllowAnonymous]  // L2
    public IActionResult B(string r)
    {
        return Ok();
    }

    private void Helper() { }

    [NonAction]
    public void NotAnAction() { }
}

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Authorize]  // L3
public class PModel : PageModel
{
    public void OnGet() { }
    public void Helper() { }
}

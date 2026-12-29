// csharp-map slice 2 (review round 3 cause B; adversarial a7): an attribute in a nested class
// binds the nested class as `$C`
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Authorization;

// ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
[Authorize]
public class HomeController : ControllerBase
{
    public IActionResult Index() { return null; }
    public class Dto
    {
        // ruleid: poi-csharp-guard-authz--Microsoft-AspNetCore-Authorization-AuthorizeAttribute
        [Authorize]
        public string Get() { return ""; }  // L1
    }
}

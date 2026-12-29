// csharp-map slice 2 (review round 3 cause B; adversarial a6, a7): sources of a nested type bind
// it as `$C`, never the enclosing handler class
using Microsoft.AspNetCore.Mvc;

public class HomeController : ControllerBase
{
    public IActionResult Index(
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        string id) { return null; }  // L1
    public class Dto
    {
        public void Set(
            // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
            string value,
            // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
            [FromQuery] string q) { }  // L2

        [BindProperty]
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        public string Bound { get; set; }  // L3
        public void Read()
        {
            // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
            var x = Bound;  // L4
        }
    }
    public string Other { get; set; }
    public void Outer()
    {
        // the outer class declares no bound `Other`, and Dto's `Bound` is not its own
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        var y = Bound;
    }
    class Mid
    {
        public class Deep : ControllerBase
        {
            public IActionResult B(
                // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
                string d) { return null; }  // L5
        }
    }
}

public class Hubby : Microsoft.AspNetCore.SignalR.Hub
{
    public void Send(
        // ruleid: poi-csharp-source-network--Microsoft-AspNetCore-SignalR-Hub
        string msg) { }
    public class Helper
    {
        public void Run(
            // ok: poi-csharp-source-network--Microsoft-AspNetCore-SignalR-Hub
            string arg) { }
    }
}

public class Pm : Microsoft.AspNetCore.Mvc.RazorPages.PageModel
{
    public void OnGet(
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
        string id) { }
    public class Form
    {
        public void OnPost(
            // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
            string field) { }
    }
}

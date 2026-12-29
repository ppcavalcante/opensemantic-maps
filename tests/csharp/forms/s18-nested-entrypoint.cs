// csharp-map slice 2 (review round 3 cause B; adversarial a5, a6, a7): a nested type is not its
// handler class, and a nested handler class at any depth is its own
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Authorization;

public class HomeController : Controller
{
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
    public IActionResult Index() { return null; }  // L1
    public class Dto
    {
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
        public string Get() { return ""; }
    }
    public record Rec(int X)
    {
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
        public int Twice() { return X * 2; }
    }
    public interface IFace
    {
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
        public string Def() { return ""; }
    }
    public class InnerCtl : Controller
    {
        // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
        public IActionResult A() { return null; }  // L2
    }
    class Mid
    {
        public class Deep : Controller
        {
            // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
            public IActionResult B() { return null; }  // L3
        }
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
        public void NotOne() { }
    }
}

public class Hubby : Microsoft.AspNetCore.SignalR.Hub
{
    public class Helper
    {
        // ok: poi-csharp-entrypoint-rpc--Microsoft-AspNetCore-SignalR-Hub
        public void Run(string arg) { }
    }
    // ruleid: poi-csharp-entrypoint-rpc--Microsoft-AspNetCore-SignalR-Hub
    public void Send(string msg) { }  // L4
}

public class Pm : Microsoft.AspNetCore.Mvc.RazorPages.PageModel
{
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
    public void OnGet() { }
    public class Form
    {
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
        public void OnPost(string field) { }
    }
}

public class Api : ControllerBase
{
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    public IActionResult Index() { return null; }
    public class Dto2
    {
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
        public string Get(string v) { return ""; }
    }
}

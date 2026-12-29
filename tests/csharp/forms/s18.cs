// csharp-map slice 2, S18 (C25, C48, C49 (a), C89, C116 (4)): entrypoints on the handlers' name
// lines and a Map* lambda's first line; none on a private, [NonAction], static or `On` method.
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
using Microsoft.AspNetCore.SignalR;

public class HomeController : ControllerBase
{
    [HttpGet]
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    public IActionResult Index(string q) => Ok();  // L1
    // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    private IActionResult Helper() => Ok();
    [NonAction]
    // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    public IActionResult NotAction() => Ok();
    // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    public static void Util() { }
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    public IActionResult Multi(
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
        string a) => Ok();
}

public class ViewsController : Microsoft.AspNetCore.Mvc.Controller
{
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-Controller
    public IActionResult Show() { return View(); }  // L2
}

public class EditModel : PageModel
{
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
    public void OnGet() { }  // L3
    // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
    public async Task OnPostAsync() { }  // L4
    // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
    public void On() { }
    // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-RazorPages-PageModel
    public void Load() { }
}

public class ChatHub : Hub
{
    // ruleid: poi-csharp-entrypoint-rpc--Microsoft-AspNetCore-SignalR-Hub
    public Task Send(string m) => null;  // L5
    // ok: poi-csharp-entrypoint-rpc--Microsoft-AspNetCore-SignalR-Hub
    public override Task OnConnectedAsync() => null;
}

public class TypedHub : Hub<IChat>
{
    // ruleid: poi-csharp-entrypoint-rpc--Microsoft-AspNetCore-SignalR-Hub_x60_1
    public Task Send(string m) => null;
}

// ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Components-ComponentBase
[Route("/item/{Id}")]  // L6
public class Item : ComponentBase { }

// ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Components-ComponentBase
[Route("/x")]
public class NotAComponent { }

public class Plain
{
    // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Mvc-ControllerBase
    public void Index() { }
}

static class Program
{
    static void Main(WebApplication app)
    {
        // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapGet("/x", (string id) => id);  // L7
        // ruleid: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapGet("/y", Handler);
        // ok: poi-csharp-entrypoint-http-handler--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapPost("/z", (string id) => id);
    }
}

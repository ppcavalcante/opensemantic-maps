// S38, S90 (C59, C89): handler sites where ASP.NET Core 11.0's predicates hold, with shape tags
using System;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
using Microsoft.AspNetCore.SignalR;

[Controller]
public class Things
{
    public string List() => "";
}

public class GenController<T> : ControllerBase
{
    public void Open() { }
}

public abstract class BaseCtl : ControllerBase
{
    public void Inherited() { }
}

public class KidController : BaseCtl
{
    public void Own() { }
}

public class DisposingController : ControllerBase, IDisposable
{
    public void Act([FromQuery] string q, string plain, [FromServices] IServiceProvider sp, CancellationToken ct,
                    HttpResponse resp) { }
    [NonAction] public void Hidden() { }
    private void Private() { }
    public void Dispose() { }
    [BindProperty] public string Bound { get; set; }
}

public class EditModel : PageModel
{
    public void OnGet() { }
    public Task OnPostAsync() => Task.CompletedTask;
    public void On() { }
    public void OnAsync() { }
    [NonHandler] public void OnSkipped() { }
}

public class ChatHub : Hub
{
    public Task Send(string message) => Task.CompletedTask;
    public override Task OnConnectedAsync() => Task.CompletedTask;
}

public static class Endpoints
{
    public static void Map(WebApplication app)
    {
        var g = app.MapGroup("/g");
        g.MapGet("/x", (string id) => id);
        app.MapGet("/r", (HttpContext context) => Task.CompletedTask);
        app.MapGet("/m", Named);
        app.MapGroup("/none");
    }

    static string Named(int n) => "";
}

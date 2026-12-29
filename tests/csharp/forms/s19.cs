// csharp-map slice 2, S19 (C49 (e), C89, C94 (1), C104): of five parameters, a source on `id` only,
// under [FromQuery]'s id; services, a CancellationToken and the HttpResponse are not request data.
// A Map* method labelled source also keeps its call sites (C89), on `app`.
using System.Threading;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.DependencyInjection;

public class ItemsController : ControllerBase
{
    public IActionResult Get(
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [FromQuery] string id,  // L1
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [FromServices] IFoo f,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        CancellationToken ct,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [FromKeyedServices("k")] IBar b,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        HttpResponse r) => Ok();

    public IActionResult Put(
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        string name,  // L2
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [Required] int n,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        System.Threading.CancellationToken t) => Ok();

    // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
    private void Helper(string s) { }
}

static class Program
{
    static void Main(WebApplication app)
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapGet("/a", (string q, CancellationToken c) => q);  // L3
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        app.MapGet("/b", ([FromQuery] int n) => n);  // L4
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapGet("/d", id => id);  // L5
        // the call's own point (its call forms, C89), and none on `f`
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapGet("/c", ([FromServices] IFoo f) => f);
    }
}

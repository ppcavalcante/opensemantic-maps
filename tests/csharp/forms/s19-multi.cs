// csharp-map slice 2, S19 (review items 6 and 11; adversarial repros d1.cs and d7.cs): a second
// attribute does not make a service parameter request-bound, nor give a bound one its handler's
// point beside its attribute's; `params` is a request-bound parameter.
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.SignalR;
using Microsoft.Extensions.DependencyInjection;

public class ItemsController : ControllerBase
{
    public IActionResult Multi(
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [FromQuery, Required] string a1,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [Required, FromQuery] string a2,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [Required][FromQuery] string a3,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [FromQuery] [Required] string a4,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [FromServices, Required] IClock c1,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [Required][FromKeyedServices("k")] IClock c2,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [Required, Microsoft.AspNetCore.Mvc.FromServicesAttribute] IClock c3,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [Required] [Range(1, 9)] int n,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        params string[] rest) => Ok();

    // a bound or service `params` parameter, and the `global::` spellings (review round 2 item 9;
    // adversarial repro f3-params.cs)
    public IActionResult P1(
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [FromQuery(Name = "q")] params string[] ids) => Ok();

    public IActionResult P2(
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [FromServices] params IClock[] clocks) => Ok();

    public IActionResult G(
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [global::Microsoft.AspNetCore.Mvc.FromServices] IClock gc,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
        [global::Microsoft.AspNetCore.Mvc.FromQuery] string gq,
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase
        [global::Microsoft.Extensions.DependencyInjection.FromKeyedServices("k")] IClock gk) => Ok();
}

public class ChatHub : Hub
{
    public void Send(
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-SignalR-Hub
        [FromServices, Required] IClock c,
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-SignalR-Hub
        [Required] string m) { }
}

static class Program
{
    static void Main(WebApplication app)
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
        app.MapGet("/e", (
            // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-FromQueryAttribute
            [FromQuery, Required] string q,
            // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
            [Required, FromServices] IClock clock,
            // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Builder-EndpointRouteBuilderExtensions-MapGet
            [Required] int k) => q);
    }
}

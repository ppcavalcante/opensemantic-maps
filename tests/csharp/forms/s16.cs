// csharp-map slice 2, S16 (C28 (4), C52): members inherited from a handler base, inside a class
// whose direct base is written as one. In an unrelated class the bare and `this.` spellings are
// no point and the type-spelled receiver `HttpContext.Request` is one (C125).
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
using Microsoft.AspNetCore.SignalR;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Mvc.Razor;

class A1 : ControllerBase
{
    void M()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var a = Request.Query;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request, poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var d = this.HttpContext.Request.Query;
        // a guarded form's read on an assignment's right-hand side (slice 2 review item 1)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        x.Query = Request.Query;
        // a controller has no Context: RazorPage's is a view's (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var f = Context.Request;
        // an inherited chain's generic method (review round 2 item 1)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-Features-IFeatureCollection-Get
        var g = HttpContext.Features.Get<IHttpConnectionFeature>();
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-Features-IFeatureCollection-Get
        var h = this.HttpContext.Features.Get();
    }
}

class A2 : Microsoft.AspNetCore.Mvc.Controller
{
    void M()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var a = Request.Query;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request, poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var d = this.HttpContext.Request.Query;
    }
}

class A3 : PageModel
{
    void M()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request, poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var d = this.HttpContext.Request.Query;
        // an inherited generic method, with and without type arguments (review round 2 item 1)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-RazorPages-PageModel-TryUpdateModelAsync
        await TryUpdateModelAsync<Student>(s, "student", x => x.Name);
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-RazorPages-PageModel-TryUpdateModelAsync
        await this.TryUpdateModelAsync(s);
    }
}

class A4 : Hub
{
    void M()
    {
        // its base declares no Request (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // the typed form's HttpContext.Request only: this base declares no HttpContext, so the
        // Query read gets no form-4 point (slice 2 review item 2)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var d = this.HttpContext.Request.Query;
        // Hub's Context is a HubCallerContext, which has no Request (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var f = Context.Request.Query;
    }
}

class A5 : Hub<IChat>
{
    void M()
    {
        // its base declares no Request (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // the typed form's HttpContext.Request only: this base declares no HttpContext, so the
        // Query read gets no form-4 point (slice 2 review item 2)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var d = this.HttpContext.Request.Query;
        // Hub's Context is a HubCallerContext, which has no Request (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var f = Context.Request.Query;
    }
}

class A6 : ComponentBase
{
    void M()
    {
        // its base declares no Request (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // the typed form's HttpContext.Request only: this base declares no HttpContext, so the
        // Query read gets no form-4 point (slice 2 review item 2)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var d = this.HttpContext.Request.Query;
    }
}

class A7 : RazorPage<dynamic>
{
    void M()
    {
        // its base declares no Request (slice 2 review item 2)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // the typed form's HttpContext.Request only: this base declares no HttpContext, so the
        // Query read gets no form-4 point (slice 2 review item 2)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var d = this.HttpContext.Request.Query;
        // a view's Context is an HttpContext (slice 2 review item 2)
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request, poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var f = Context.Request.Query;
    }
}

class A8 : Controller, System.IDisposable
{
    void M()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var a = Request.Query;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = HttpContext.Request;
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request, poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var d = this.HttpContext.Request.Query;
    }
}

class Plain
{
    void M()
    {
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = Context.Request;
        // C125 (amending 03's S16 row): in an unrelated class the bare and `this.` spellings are
        // no point, and `HttpContext.Request` is one, the typed form's (the engine types a
        // receiver spelled as a type's name as that type); no guard is added
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var e = HttpContext.Request;  // L1
    }
}

class Plain2 : Helper
{
    void M()
    {
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query
        var a = Request.Query;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var b = this.Request;
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var c = Context.Request;
        // C125 (amending 03's S16 row): in an unrelated class the bare and `this.` spellings are
        // no point, and `HttpContext.Request` is one, the typed form's (the engine types a
        // receiver spelled as a type's name as that type); no guard is added
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpContext-Request
        var e = HttpContext.Request;  // L2
    }
}

class A9 : ControllerBase
{
    void M(string p)
    {
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        Request = null;
    }
}

// a class nested in a handler class is not the handler class: its own `Request` gets no inherited
// point, bare or with `this.` (C125; review round 2 item 8, adversarial repro f2-nested.cs); a
// nested class with its own handler base is one
public class HomeController : Controller
{
    public void Index()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var q = Request.Query;
    }

    public class Nested
    {
        public MyReq Request { get; set; }
        void M()
        {
            // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
            var q = Request.Query;
            // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
            var q2 = this.Request.Query;
        }
    }

    struct NestedStruct
    {
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        void M() { var q = Request.Query; }
    }

    public class NestedController : ControllerBase
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        void M() { var q = Request.Query; }
    }

    // a nested interface is not the handler class; a handler under a plain class under the
    // handler class is its own (review round 3 cause B; adversarial a4-nested.cs)
    public interface IFace
    {
        MyReq Request { get; }
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        object G() => Request.Query;
    }

    class Mid
    {
        public class Deep : Controller
        {
            // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
            public object G() => Request.Query;
        }
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        object H() => Request.Query;
    }

    void After()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Http-HttpRequest-Query, poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-ControllerBase-Request
        var q = Request.Query;
    }
}

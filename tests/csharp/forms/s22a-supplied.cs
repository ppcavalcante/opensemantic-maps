// csharp-map slice 2, S22a (review item 7; adversarial repro d2.cs, the .NET 8 Blazor Identity
// template's Login.razor @code): supplied properties of any visibility, and their reads; a private
// [BindProperty] is not bound by MVC, so it gets no point.
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;

[Route("/Account/Login")]
public partial class Login : ComponentBase
{
    [SupplyParameterFromForm]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-SupplyParameterFromFormAttribute
    private InputModel Input { get; set; } = new();

    [SupplyParameterFromQuery]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-SupplyParameterFromQueryAttribute
    private string? ReturnUrl { get; set; }

    [SupplyParameterFromQuery]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-SupplyParameterFromQueryAttribute
    public int Page { get; set; }

    [SupplyParameterFromQuery(Name = "q")]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-SupplyParameterFromQueryAttribute
    string Bare { get; set; }

    public void LoginUser()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-SupplyParameterFromQueryAttribute
        Nav.NavigateTo(ReturnUrl);
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-SupplyParameterFromFormAttribute
        Use(Input);
    }
}

public class EditModel : PageModel
{
    [BindProperty]
    // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
    private string Hidden { get; set; }

    [BindProperty]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
    public string Shown { get; set; }

    public void OnPost()
    {
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        Use(Hidden);
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        Use(Shown);
    }
}

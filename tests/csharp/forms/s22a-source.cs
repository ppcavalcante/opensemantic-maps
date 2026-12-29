// csharp-map slice 2, S22a (C32, C49 (b), C93 (iv)): red-team-1 t4's p.cs, its `// L<n>` marks
// its original lines; declaration points at L6 and L8, read points at L11, L12 and L14.
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
public class EditModel : PageModel
{
    [BindProperty]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
    public string Path { get; set; }                     // L6
    [BindProperty(SupportsGet = true)]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
    public string Other { get; set; }                    // L8
    public void OnPost()
    {
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        System.IO.File.ReadAllText(Path);                // L11
        // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        var x = this.Other;                              // L12
        // `nameof` reads nothing (C49 (d); review round 2 item 3)
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        ModelState.AddModelError(nameof(Path), "x");
        // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
        Log(nameof(this.Other));
    }
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute
    public string Path2 => Path;                         // L14
}

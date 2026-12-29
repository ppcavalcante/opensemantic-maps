// csharp-map slice 2, S22a: the sink beside t4's bound property read (L11).
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.RazorPages;
public class EditModel : PageModel
{
    [BindProperty]
    public string Path { get; set; }                     // L6
    [BindProperty(SupportsGet = true)]
    public string Other { get; set; }                    // L8
    public void OnPost()
    {
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        System.IO.File.ReadAllText(Path);                // L11
        var x = this.Other;                              // L12
    }
    public string Path2 => Path;                         // L14
}

using Microsoft.AspNetCore.Mvc.RazorPages;

namespace App.Pages;

public class IndexModel : PageModel
{
    public string Name { get; set; } = "";
    public void OnGet() { }
}

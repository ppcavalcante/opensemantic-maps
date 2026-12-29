// csharp-map slice 2, S21a (C56, C103, C104): the four [Parameter] properties of a routable
// component are sources (`It` too, which no segment names); a component with no route gets none.
using Microsoft.AspNetCore.Components;

[Route("/item/{Id}/{slug:int}")]
public class Item : ComponentBase
{
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-ParameterAttribute
    [Parameter] public string Id { get; set; }  // L1
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-ParameterAttribute
    [Parameter] public string Title { get; set; }  // L2
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-ParameterAttribute
    [Parameter] public int Slug { get; set; }  // L3
    [Parameter]
    [EditorRequired]
    // ruleid: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-ParameterAttribute
    public string It { get; init; }  // L4
    // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-ParameterAttribute
    public string NotAParameter { get; set; }
}

public class Child : ComponentBase
{
    // ok: poi-csharp-source-http-request--Microsoft-AspNetCore-Components-ParameterAttribute
    [Parameter] public string Id { get; set; }
}

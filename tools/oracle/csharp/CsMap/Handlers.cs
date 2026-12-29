// Request handlers and request-bound data (csharp-map C25, C49 (a)-(c), (e), C56, C58, C59, C89,
// C104): ASP.NET Core 11.0's own discovery predicates (evidence/research-5.md) over Roslyn symbols,
// following OverriddenMethod to the root for every "base definition" test.
//
// Sites: `handler` under its kind's base type (ControllerBase or Controller, PageModel, Hub or
// Hub`1, ComponentBase) or a Map* method's id, on the method name's line (a lambda's first token,
// a routable component's `@page` or `[Route]` name line); `param` per request-bound parameter
// (not [FromServices], [FromKeyedServices], CancellationToken or HttpResponse) on the parameter
// name's line, under its binding attribute's id or else its handler's; `param` per bound property
// ([BindProperty] when public, [SupplyParameterFromQuery]/[SupplyParameterFromForm]) on the
// property name's line; `param` per [Parameter] of a routable component that a `{name}` segment
// of its route names (case-insensitively), `#extra` for any other. Each carries a shape tag:
// direct-base, partial-part, indirect-base, method-group, lambda, other, property, component. A
// handler class whose base is not written on it, and a method-group Map* handler, also give a
// `#fact` line for the overlay (C31).
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

namespace CsMap;

static class Handlers
{
    const string Mvc = "Microsoft.AspNetCore.Mvc.", Pages = "Microsoft.AspNetCore.Mvc.RazorPages.", Comp = "Microsoft.AspNetCore.Components.";
    const string ControllerBase = Mvc + "ControllerBase", Controller = Mvc + "Controller", PageModel = Pages + "PageModel",
        Page = Pages + "Page", Hub = "Microsoft.AspNetCore.SignalR.Hub", HubT = "Microsoft.AspNetCore.SignalR.Hub`1",
        ComponentBase = Comp + "ComponentBase", Parameter = Comp + "ParameterAttribute", Route = Comp + "RouteAttribute";
    static readonly string[] Bases = { Controller, ControllerBase, PageModel, HubT, Hub, ComponentBase };
    static readonly HashSet<string> Binding = new(StringComparer.Ordinal) {
        Mvc + "FromQueryAttribute", Mvc + "FromRouteAttribute", Mvc + "FromFormAttribute", Mvc + "FromBodyAttribute",
        Mvc + "FromHeaderAttribute", Mvc + "BindPropertyAttribute", Comp + "SupplyParameterFromQueryAttribute",
        Comp + "SupplyParameterFromFormAttribute", Parameter };
    static readonly HashSet<string> OutAttrs = new(StringComparer.Ordinal) {
        Mvc + "FromServicesAttribute", "Microsoft.Extensions.DependencyInjection.FromKeyedServicesAttribute" };
    static readonly HashSet<string> OutTypes = new(StringComparer.Ordinal) { "System.Threading.CancellationToken", "Microsoft.AspNetCore.Http.HttpResponse" };
    static readonly HashSet<string> Maps = new(StringComparer.Ordinal) {
        "Map", "MapGet", "MapPost", "MapPut", "MapDelete", "MapPatch", "MapMethods", "MapFallback" };
    const string MapOwner = "Microsoft.AspNetCore.Builder.EndpointRouteBuilderExtensions";
    static readonly Regex Segment = new(@"\{\**([A-Za-z_][A-Za-z0-9_]*)", RegexOptions.CultureInvariant);
    static readonly Regex PageLine = new(@"\A\s*@page\b", RegexOptions.CultureInvariant);

    public static void Find(Oracle.Ctx ctx, SyntaxTree tree)
    {
        var model = ctx.Comp.GetSemanticModel(tree);
        var (file, view) = ctx.Trees[tree];
        foreach (var decl in tree.GetRoot().DescendantNodes().OfType<TypeDeclarationSyntax>())
        {
            if (model.GetDeclaredSymbol(decl) is not INamedTypeSymbol t || t.TypeKind != TypeKind.Class) continue;
            // each class once, from its first part
            if (t.DeclaringSyntaxReferences.FirstOrDefault()?.GetSyntax() != decl) continue;
            Class(ctx, t, view);
            foreach (var p in t.GetMembers().OfType<IPropertySymbol>()) Bound(ctx, p);
        }
        foreach (var inv in tree.GetRoot().DescendantNodes().OfType<InvocationExpressionSyntax>())
            Map(ctx, model, inv, file, view);
    }

    static string Id(Oracle.Ctx ctx, ISymbol s) => ctx.FromPack(s) ? Oracle.Ctx.Id(s) : null;

    static bool Has(Oracle.Ctx ctx, ISymbol s, string attr) => s.GetAttributes().Any(a => a.AttributeClass != null && Id(ctx, a.AttributeClass) == attr);

    static bool InChain(Oracle.Ctx ctx, INamedTypeSymbol t, Func<INamedTypeSymbol, bool> f)
    {
        for (var x = t; x != null; x = x.BaseType) if (f(x)) return true;
        return false;
    }

    // the nearest handler base in the chain, or null
    static string BaseOf(Oracle.Ctx ctx, INamedTypeSymbol t)
    {
        for (var x = t.BaseType; x != null; x = x.BaseType)
            if (Id(ctx, x.OriginalDefinition) is string id && Bases.Contains(id)) return id;
        return null;
    }

    static string Tag(Oracle.Ctx ctx, INamedTypeSymbol c, SyntaxNode member, string baseId)
    {
        if (baseId == null) return "other";
        if (c.BaseType != null && Id(ctx, c.BaseType.OriginalDefinition) == baseId)
        {
            var part = member?.FirstAncestorOrSelf<TypeDeclarationSyntax>();
            return part?.BaseList != null && part.BaseList.Types.Count > 0 ? "direct-base" : "partial-part";
        }
        return "indirect-base";
    }

    static IMethodSymbol Root(IMethodSymbol m)
    {
        while (m.OverriddenMethod != null) m = m.OverriddenMethod;
        return m;
    }

    // the source methods a type has, its own and its source bases', an override hiding its base
    static IEnumerable<IMethodSymbol> Methods(Oracle.Ctx ctx, INamedTypeSymbol t)
    {
        var overridden = new HashSet<IMethodSymbol>(SymbolEqualityComparer.Default);
        for (var x = t; x != null && !ctx.FromPack(x); x = x.BaseType)
            foreach (var m in x.GetMembers().OfType<IMethodSymbol>())
            {
                if (overridden.Contains(m.OriginalDefinition)) continue;
                for (var o = m.OverriddenMethod; o != null; o = o.OverriddenMethod) overridden.Add(o.OriginalDefinition);
                yield return m;
            }
    }

    static bool Plain(IMethodSymbol m) => m.MethodKind == MethodKind.Ordinary && m.DeclaredAccessibility == Accessibility.Public
        && !m.IsStatic && !m.IsAbstract && !m.IsGenericMethod && !m.Name.Contains('<');

    static bool Disposes(Oracle.Ctx ctx, INamedTypeSymbol t, IMethodSymbol m)
    {
        foreach (var i in t.AllInterfaces)
            if (Id(ctx, i) == "System.IDisposable" || Id(ctx, i) == "System.IAsyncDisposable")
                foreach (var im in i.GetMembers())
                    if (SymbolEqualityComparer.Default.Equals(t.FindImplementationForInterfaceMember(im), m)) return true;
        return false;
    }

    static void Class(Oracle.Ctx ctx, INamedTypeSymbol t, Razor.View view)
    {
        var baseId = BaseOf(ctx, t);
        bool isPublic = t.DeclaredAccessibility == Accessibility.Public;
        // (1) controllers
        if (isPublic && t.ContainingType == null && !t.IsAbstract && !t.IsStatic && t.TypeParameters.Length == 0
            && (t.Name.EndsWith("Controller", StringComparison.OrdinalIgnoreCase) || InChain(ctx, t, x => Has(ctx, x, Mvc + "ControllerAttribute")))
            && !InChain(ctx, t, x => Has(ctx, x, Mvc + "NonControllerAttribute")))
        {
            var id = baseId is Controller or ControllerBase ? baseId : ControllerBase;
            foreach (var m in Methods(ctx, t))
                if (Plain(m) && !Has(ctx, m, Mvc + "NonActionAttribute") && Root(m).ContainingType.SpecialType != SpecialType.System_Object
                    && !Disposes(ctx, t, m))
                    Handler(ctx, t, m, id, baseId is Controller or ControllerBase ? baseId : null);
            return;
        }
        // (2) Razor Pages: a [PageModel] model, or a generated page class
        bool pageModel = InChain(ctx, t, x => Has(ctx, x, Pages + "Infrastructure.PageModelAttribute"));
        bool page = view != null && InChain(ctx, t, x => Id(ctx, x.OriginalDefinition) == Page);
        if (isPublic && !t.IsAbstract && (pageModel || page))
        {
            foreach (var m in Methods(ctx, t))
                if (Plain(m) && !Has(ctx, m, Pages + "NonHandlerAttribute") && Id(ctx, Root(m).ContainingType) != PageModel
                    && Root(m).ContainingType.SpecialType != SpecialType.System_Object
                    && m.Name.StartsWith("On", StringComparison.Ordinal) && m.Name is not ("On" or "OnAsync"))
                    Handler(ctx, t, m, PageModel, pageModel ? PageModel : null);
            return;
        }
        // (4) SignalR hubs
        if (baseId is Hub or HubT && !t.IsAbstract)
        {
            foreach (var m in Methods(ctx, t))
                if (Plain(m) && Root(m).ContainingType.SpecialType != SpecialType.System_Object && Id(ctx, Root(m).ContainingType) is not (Hub or HubT)
                    && !Disposes(ctx, t, m))
                    Handler(ctx, t, m, baseId, baseId);
            return;
        }
        // (5) routable components: an IComponent with its own [Route]
        if (isPublic && t.AllInterfaces.Any(i => Id(ctx, i) == Comp + "IComponent"))
        {
            var routes = t.GetAttributes().Where(a => a.AttributeClass != null && Id(ctx, a.AttributeClass) == Route).ToList();
            if (routes.Count == 0) return;
            var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var r in routes)
                if (r.ConstructorArguments.FirstOrDefault().Value is string tmpl)
                    foreach (Match mm in Segment.Matches(tmpl)) names.Add(mm.Groups[1].Value);
            var at = RouteLine(ctx, t, routes, view);
            if (at is var (file, line)) ctx.O.Sites.Add((ComponentBase, "handler", file, line, "component"));
            for (var x = t; x != null && !ctx.FromPack(x); x = x.BaseType)
                foreach (var p in x.GetMembers().OfType<IPropertySymbol>())
                    if (Has(ctx, p, Parameter) && NameLine(ctx, p) is var (pf, pl))
                    {
                        if (names.Contains(p.Name)) ctx.O.Sites.Add((Parameter, "param", pf, pl, "component"));
                        else ctx.O.Extras.Add((Parameter, pf, pl));
                    }
        }
    }

    // a routable component's entrypoint line: in a view its `@page` line (where the shadow writes
    // the route, C52), else its [Route] name's line
    static (string, int)? RouteLine(Oracle.Ctx ctx, INamedTypeSymbol t, List<AttributeData> routes, Razor.View view)
    {
        if (view != null)
        {
            for (int i = 0; i < view.LineCount; i++)
                if (PageLine.IsMatch(view.Text.ToString(view.Text.Lines[i].Span).TrimStart('\uFEFF')))
                    return (Tsv.Escape(view.Rel), i + 1);
            return null;
        }
        var syn = routes[0].ApplicationSyntaxReference?.GetSyntax() as AttributeSyntax;
        return syn == null ? null : At(ctx, syn.Name.SyntaxTree, syn.Name.SpanStart);
    }

    static (string, int)? At(Oracle.Ctx ctx, SyntaxTree tree, int pos)
    {
        if (!ctx.Trees.TryGetValue(tree, out var tv) || !ctx.O.Files.Contains(tv.File)) return null;
        if (tv.View == null) return (tv.File, tree.GetLineSpan(new Microsoft.CodeAnalysis.Text.TextSpan(pos, 0)).StartLinePosition.Line + 1);
        return tv.View.LineOf(tree, pos, ctx.O, tv.File) is int l ? (tv.File, l) : null;
    }

    static (string, int)? NameLine(Oracle.Ctx ctx, ISymbol s)
    {
        var syn = s.DeclaringSyntaxReferences.FirstOrDefault()?.GetSyntax();
        SyntaxToken? tok = syn switch
        {
            MethodDeclarationSyntax m => m.Identifier, PropertyDeclarationSyntax p => p.Identifier, ParameterSyntax p => p.Identifier,
            _ => null,
        };
        return tok is SyntaxToken t ? At(ctx, t.SyntaxTree, t.SpanStart) : null;
    }

    static void Handler(Oracle.Ctx ctx, INamedTypeSymbol t, IMethodSymbol m, string id, string baseId)
    {
        if (!ctx.Surface.Kinds.ContainsKey(id)) return;
        var decl = m.DeclaringSyntaxReferences.FirstOrDefault()?.GetSyntax();
        var tag = SymbolEqualityComparer.Default.Equals(m.ContainingType, t) ? Tag(ctx, t, decl, baseId) : baseId == null ? "other" : "indirect-base";
        if (NameLine(ctx, m) is not var (file, line)) return;
        ctx.O.Sites.Add((id, "handler", file, line, tag));
        if (tag != "direct-base") Fact(ctx, "class", file, t.Name, id);
        foreach (var p in m.Parameters) Param(ctx, p, id, tag);
    }

    static void Param(Oracle.Ctx ctx, IParameterSymbol p, string handlerId, string tag)
    {
        if (p.GetAttributes().Any(a => a.AttributeClass != null && OutAttrs.Contains(Id(ctx, a.AttributeClass) ?? ""))) return;
        if (p.Type is INamedTypeSymbol pt && OutTypes.Contains(Id(ctx, pt.OriginalDefinition) ?? "")) return;
        var id = p.GetAttributes().Select(a => a.AttributeClass == null ? null : Id(ctx, a.AttributeClass)).FirstOrDefault(x => x != null && Binding.Contains(x))
            ?? handlerId;
        if (!ctx.Surface.Kinds.ContainsKey(id)) return;
        if (NameLine(ctx, p) is var (file, line)) ctx.O.Sites.Add((id, "param", file, line, tag));
    }

    // C49 (b), C58: a bound property's site is its declaration
    static void Bound(Oracle.Ctx ctx, IPropertySymbol p)
    {
        foreach (var a in p.GetAttributes())
        {
            var id = a.AttributeClass == null ? null : Id(ctx, a.AttributeClass);
            bool ok = id == Mvc + "BindPropertyAttribute" ? p.DeclaredAccessibility == Accessibility.Public && p.SetMethod != null
                : id is Comp + "SupplyParameterFromQueryAttribute" or Comp + "SupplyParameterFromFormAttribute";
            if (ok && ctx.Surface.Kinds.ContainsKey(id) && NameLine(ctx, p) is var (file, line)) ctx.O.Sites.Add((id, "param", file, line, "property"));
        }
    }

    // (3) Minimal APIs: the Delegate and RequestDelegate overloads of Map* on any IEndpointRouteBuilder
    static void Map(Oracle.Ctx ctx, SemanticModel model, InvocationExpressionSyntax inv, string file, Razor.View view)
    {
        if (model.GetSymbolInfo(inv).Symbol is not IMethodSymbol ms) return;
        var def = (ms.ReducedFrom ?? ms).OriginalDefinition;
        if (!Maps.Contains(def.Name) || Id(ctx, def.ContainingType) != MapOwner) return;
        var id = Oracle.Ctx.Id(def);
        if (!ctx.Surface.Kinds.ContainsKey(id)) return;
        var hp = ms.Parameters.LastOrDefault(p => p.Type is INamedTypeSymbol nt
            && Id(ctx, nt) is "System.Delegate" or "Microsoft.AspNetCore.Http.RequestDelegate");
        if (hp == null) return;
        var arg = inv.ArgumentList.Arguments.FirstOrDefault(a => a.NameColon?.Name.Identifier.ValueText == hp.Name)
            ?? inv.ArgumentList.Arguments.ElementAtOrDefault(ms.Parameters.IndexOf(hp));
        if (arg == null) return;
        var e = arg.Expression;
        if (e is AnonymousFunctionExpressionSyntax lambda)
        {
            if (At(ctx, inv.SyntaxTree, lambda.SpanStart) is var (f, l)) ctx.O.Sites.Add((id, "handler", f, l, "lambda"));
            if (model.GetSymbolInfo(lambda).Symbol is IMethodSymbol lm) foreach (var p in lm.Parameters) Param(ctx, p, id, "lambda");
            return;
        }
        var info = model.GetSymbolInfo(e);
        var target = info.Symbol as IMethodSymbol ?? info.CandidateSymbols.OfType<IMethodSymbol>().FirstOrDefault();
        if (target != null && target.DeclaringSyntaxReferences.Length > 0)
        {
            if (NameLine(ctx, target) is var (f, l))
            {
                ctx.O.Sites.Add((id, "handler", f, l, "method-group"));
                Fact(ctx, "method", f, target.Name, id);
            }
            foreach (var p in target.Parameters) Param(ctx, p, id, "method-group");
            return;
        }
        if (At(ctx, inv.SyntaxTree, e.SpanStart) is var (f2, l2)) ctx.O.Sites.Add((id, "handler", f2, l2, "other"));
    }

    static void Fact(Oracle.Ctx ctx, string kind, string file, string name, string id)
    {
        if (!Walker.FactName(name)) { ctx.O.Count("fact-name-skipped", file); return; }
        var k = (kind, file, name);
        if (!ctx.O.Facts.TryGetValue(k, out var set)) ctx.O.Facts[k] = set = new(StringComparer.Ordinal);
        set.Add(id);
    }
}

// Views (csharp-map C21, C29, C42, C52, C54 (4)): the SDK's Razor generator, constructed directly
// and driven by CSharpGeneratorDriver with the options the SDK's targets pass (one AdditionalText
// per view, a base64 TargetPath of its project-relative path, RazorLangVersion, RootNamespace,
// MSBuildProjectDirectory; no corpus .editorconfig, no RazorExtension), and the shadow writer.
//
// A view's generated trees are every tree the generator writes for it (a component's `.g.cs` and
// its declaration tree, which holds the `@code` members and the route). A generated site maps to
// its view through the trees' `#line` mappings only: a position inside no mapping is generated
// code (no site); one whose mapping names another path, or none (a `#line N` of the view's own
// code), or whose line is past the view's line count, is `line-remap` (C42).
//
// A shadow is `<n>.cs` (n the view's index in path order, from 0), created with CreateNew in the
// fresh shadow directory, one per view other than `_ViewImports.cshtml` (C116 (7)). It keeps every
// C# span the generator maps from the view at its own line and column and blanks the rest
// (C29). Generated text (C52), written only into blanked columns, onto a line whose own text is
// blanked, past a line's end or past the last line: every `using` of the view and of its imports
// whose namespace is a dotted name (else, for an import, `viewimports-skipped`), on line 1; a
// component's `@page` as a RouteAttribute and an `@attribute` as itself, on their own lines; the
// class header (the generated class's name and base) and the render method's opening on the line
// before the first C# span; `;` after each expression; `}` before a `@functions`/`@code` block and
// the render method reopened after it; the render method's and the class's closing and the
// generated class's injected properties (MVC's Html, Json, Component, Url and
// ModelExpressionProvider, and every `@inject`) past the last line. When the first C# span is on
// line 1 the header is written before it on that line, moving line 1's columns (a known limit).
// Import-only views (`_ViewStart.cshtml`, `_Imports.razor`) are files with no site and a blank
// shadow (C54 (4)).
//
// `shadows/manifest.tsv`, through C44's writer: per shadow `view <n>.cs <view path> <line count>`,
// then `span <n>.cs <line> <start column> <end line> <end column> <code|directive|header>`, the
// columns 1-based in the shadow, the end exclusive.
using System;
using System.Collections.Generic;
using System.Collections.Immutable;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Diagnostics;
using Microsoft.CodeAnalysis.Text;

namespace CsMap;

static class Razor
{
    static readonly Regex DottedRx = new(@"\A(global::)?[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*\z", RegexOptions.CultureInvariant);
    public static bool Dotted(string s) => DottedRx.IsMatch(s) && s.Split('.').All(seg => SyntaxFacts.GetKeywordKind(seg.Replace("global::", "")) == SyntaxKind.None);

    public static bool ImportOnly(string path) => Path.GetFileName(path) is "_ViewImports.cshtml" or "_ViewStart.cshtml" or "_Imports.razor";

    // one view: its text, the generated tree's mappings into it, and whether it was read
    public sealed class View
    {
        public string Full, Rel;
        public bool Component, Import, Ok = true;
        public SourceText Text;
        public int LineCount;
        public readonly List<SyntaxTree> Trees = new();
        // per generated tree, [start, end) -> mapped path and the view position of start
        public readonly List<(SyntaxTree Tree, int Start, int End, string Path, LinePosition At)> Ranges = new();

        // per generated tree, [start, end) of the mappings dropped as not verbatim
        public readonly List<(SyntaxTree Tree, int Start, int End)> Dropped = new();

        public bool Mapped(SyntaxTree tree, int pos) => Ranges.Any(r => r.Tree == tree && pos >= r.Start && pos < r.End);

        // the view offsets [start, end) of the C# the shadow writer blanked (a discard with no
        // room, review round 1 item 1): a site in one is `shadow-unreached` though its line has code
        public readonly List<(int Start, int End)> Blanked = new();

        // the view offset of a generated position in a mapping of this view's own text, else null
        public int? ViewOffset(SyntaxTree tree, int pos)
        {
            foreach (var r in Ranges)
                if (r.Tree == tree && pos >= r.Start && pos < r.End)
                    return r.Path == Full ? Offset(Text, r.At) + (pos - r.Start) : null;
            return null;
        }

        public int? LineOf(SyntaxTree tree, int pos, Oracle.Out o, string file)
        {
            foreach (var r in Ranges)
                if (r.Tree == tree && pos >= r.Start && pos < r.End)
                {
                    var gen = tree.GetText();
                    int delta = gen.Lines.GetLineFromPosition(pos).LineNumber - gen.Lines.GetLineFromPosition(r.Start).LineNumber;
                    int line = r.At.Line + delta + 1;
                    if (r.Path != Full || line > LineCount) { o.Count("line-remap", file); return null; }
                    return line;
                }
            // a site in a mapping the writer dropped has no view line: counted, never silent
            if (Dropped.Any(d => d.Tree == tree && pos >= d.Start && pos < d.End)) o.Count("line-remap", file);
            return null;
        }
    }

    sealed class FileText : AdditionalText
    {
        readonly SourceText text;
        public FileText(string p, SourceText t) { Path = p; text = t; }
        public override string Path { get; }
        public override SourceText GetText(CancellationToken ct = default) => text;
    }

    sealed class O : AnalyzerConfigOptions
    {
        readonly Dictionary<string, string> d;
        public O(Dictionary<string, string> d) => this.d = d;
        public override bool TryGetValue(string key, out string value) => d.TryGetValue(key, out value);
    }

    sealed class Opts : AnalyzerConfigOptionsProvider
    {
        readonly O g;
        readonly Dictionary<string, O> f;
        public Opts(Dictionary<string, string> g, Dictionary<string, O> f) { this.g = new O(g); this.f = f; }
        public override AnalyzerConfigOptions GlobalOptions => g;
        public override AnalyzerConfigOptions GetOptions(SyntaxTree tree) => new O(new());
        public override AnalyzerConfigOptions GetOptions(AdditionalText text) => f.TryGetValue(text.Path, out var o) ? o : new O(new());
    }

    // the project's views through the generator -> the compilation with the generated trees
    public static CSharpCompilation Generate(CSharpCompilation comp, Oracle.Project p, string root, CSharpParseOptions po,
        string razorLang, string rootNs, Oracle.Out o, List<View> views, int deadline)
    {
        var texts = new List<AdditionalText>();
        var per = new Dictionary<string, O>(StringComparer.Ordinal);
        foreach (var f in p.ViewFiles.OrderBy(f => f, StringComparer.Ordinal))
        {
            var v = new View { Full = f, Rel = Path.GetRelativePath(root, f), Component = f.EndsWith(".razor", StringComparison.Ordinal),
                Import = ImportOnly(f) };
            try { using var fs = File.OpenRead(f); v.Text = SourceText.From(fs, Encoding.UTF8, SourceHashAlgorithm.Sha256); }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { o.Count("refused-path", Tsv.Escape(v.Rel)); continue; }
            v.LineCount = v.Text.Lines.Count - (v.Text.Length > 0 && v.Text.Lines[^1].Span.Length == 0 && v.Text.Lines.Count > 1 ? 1 : 0);
            views.Add(v);
            // C45: the generator's parser recurses as Roslyn's does, so a view nested past the
            // guard is counted and left out of the generator (its shadow blank, no #file)
            if (Oracle.Nesting(v.Text, po) > Oracle.MaxNesting)
            {
                o.Count("expression-too-complex", Tsv.Escape(v.Rel));
                v.Ok = false;
                continue;
            }
            texts.Add(new FileText(f, v.Text));
            var target = Path.GetRelativePath(p.Dir, f).Replace('\\', '/');
            per[f] = new O(new() { ["build_metadata.AdditionalFiles.TargetPath"] = Convert.ToBase64String(Encoding.UTF8.GetBytes(target)) });
        }
        var global = new Dictionary<string, string>
        {
            ["build_property.RazorLangVersion"] = razorLang,
            ["build_property.RootNamespace"] = rootNs,
            ["build_property.MSBuildProjectDirectory"] = p.Dir,
        };
        GeneratorDriver driver = CSharpGeneratorDriver.Create(
            new[] { new Microsoft.NET.Sdk.Razor.SourceGenerators.RazorSourceGenerator().AsSourceGenerator() }, texts, po, new Opts(global, per));
        // C45: the generator runs under the deadline; when it fires, each of the project's views
        // is a `timeout-file`, with a blank shadow and no #file
        Compilation updated;
        System.Collections.Immutable.ImmutableArray<Diagnostic> diags;
        using (var cts = new CancellationTokenSource(deadline))
            try { driver = driver.RunGeneratorsAndUpdateCompilation(comp, out updated, out diags, cts.Token); }
            catch (OperationCanceledException)
            {
                foreach (var v in views.Where(v => v.Ok)) { o.Count("timeout-file", Tsv.Escape(v.Rel)); v.Ok = false; }
                return comp;
            }
        var run = driver.GetRunResult();
        var byPath = views.ToDictionary(v => v.Full, StringComparer.Ordinal);
        foreach (var r in run.Results)
            if (r.Exception != null)
            {
                Program.Log("razor-exception " + r.Exception.GetType().Name);
                foreach (var v in views) Bad(v, o);
            }
        foreach (var d in run.Diagnostics.Concat(diags))
            if (d.Severity == DiagnosticSeverity.Error)
            {
                var path = d.Location.GetLineSpan().Path;
                if (path != null && byPath.TryGetValue(path, out var v)) Bad(v, o);
                else Program.Log("razor-error " + d.Id);
            }
        foreach (var tree in run.GeneratedTrees)
        {
            // a mapping into a file, or a `#line N` (no path) that moves the line: the view's own
            // code under its own directive; `#line default` stretches map to themselves
            var all = tree.GetLineMappings().Where(lm => !lm.IsHidden).ToList();
            var maps = all.Where(lm => lm.MappedSpan.HasMappedPath || lm.MappedSpan.StartLinePosition.Line != lm.Span.Start.Line).ToList();
            // the view a tree is generated for: the one its class's mappings name most
            var owner = maps.Where(lm => lm.MappedSpan.HasMappedPath).Select(lm => lm.MappedSpan.Path).Where(byPath.ContainsKey)
                .GroupBy(x => x).OrderByDescending(g => g.Count()).Select(g => byPath[g.Key]).FirstOrDefault(v => !v.Import)
                ?? HintOwner(tree, views, p.Dir);
            if (owner == null) continue;
            owner.Trees.Add(tree);
            var text = tree.GetText();
            foreach (var lm in maps)
            {
                int start = text.Lines[lm.Span.Start.Line].Start + (lm.CharacterOffset ?? 0);
                var path = lm.MappedSpan.HasMappedPath ? lm.MappedSpan.Path : "";
                var mapped = byPath.TryGetValue(path, out var mv) ? mv : null;
                int end;
                if (mapped == null)
                {
                    // a `#line N` of the view's own code: the generated lines it covers
                    start = text.Lines[lm.Span.Start.Line].Start;
                    end = text.Lines[Math.Min(lm.Span.End.Line, text.Lines.Count - 1)].End;
                }
                else
                {
                    // a mapping copies the view's text verbatim from its start (the line's start
                    // plus its character offset, if any), line by line, while the text stays the
                    // view's and up to the generator's next `#line` or `#nullable`, within the
                    // generated lines Roslyn gives the mapping; the view's own `#pragma`, `#if`
                    // or `#region` is its text. The mapped span's own end is not used: Razor
                    // writes a multi-line span's end on its first line, past its end
                    // (`#line (88,23)-(88,201)` over two lines), and an end column exclusive that
                    // Roslyn reads inclusive (slice-4.md)
                    int first = lm.Span.Start.Line, last = Math.Min(lm.Span.End.Line, text.Lines.Count - 1);
                    int at = Offset(mapped.Text, lm.MappedSpan.StartLinePosition);
                    end = Trimmed(text, start, text.Lines[first].End);
                    if (Verbatim(text, start, end, mapped.Text, at) < 0)
                    {
                        // the mapping's code is dropped: each site in it is counted (`line-remap`)
                        Program.Log("razor-mapping-not-verbatim " + Tsv.Escape(mapped.Rel) + ":" + (lm.MappedSpan.StartLinePosition.Line + 1));
                        owner.Dropped.Add((tree, start, text.Lines[last].End));
                        continue;
                    }
                    for (int ln = first + 1; ln <= last; ln++)
                    {
                        var lt = text.ToString(text.Lines[ln].Span).TrimStart();
                        if (GeneratorDirective.IsMatch(lt)) break;      // the generator's own: the copy ends
                        int next = Trimmed(text, start, text.Lines[ln].End);
                        if (next > end && Verbatim(text, start, next, mapped.Text, at) < 0) break;
                        end = Math.Max(end, next);
                    }
                }
                owner.Ranges.Add((tree, start, end, path, lm.MappedSpan.StartLinePosition));
            }
        }
        foreach (var v in views.Where(v => v.Trees.Count == 0 && !v.Import)) Program.Log("razor-no-tree " + Tsv.Escape(v.Rel));
        return (CSharpCompilation)updated;
    }

    // the line directives the generator writes around each mapping (`#line`, `#nullable`)
    static readonly Regex GeneratorDirective = new(@"\A#\s*(line|nullable)\b", RegexOptions.CultureInvariant);

    static int Trimmed(SourceText text, int start, int end)
    {
        while (end > start && char.IsWhiteSpace(text[end - 1])) end--;
        return end;
    }

    // the view length of generated text [from, to) copied verbatim from the view at `at`, a CR
    // in either skipped; -1 when the texts differ
    public static int Verbatim(SourceText gen, int from, int to, SourceText view, int at)
    {
        int i = from, j = at;
        while (i < to)
        {
            if (gen[i] == '\r') { i++; continue; }
            if (j < view.Length && view[j] == '\r') { j++; continue; }
            if (j >= view.Length || gen[i] != view[j]) return -1;
            i++; j++;
        }
        return j - at;
    }

    static View HintOwner(SyntaxTree tree, List<View> views, string dir)
    {
        var hint = Path.GetFileName(tree.FilePath);
        return views.FirstOrDefault(v => !v.Import && hint.StartsWith(Path.GetRelativePath(dir, v.Full).Replace('/', '_').Replace('.', '_'), StringComparison.Ordinal));
    }

    static void Bad(View v, Oracle.Out o)
    {
        if (!v.Ok) return;
        v.Ok = false;
        o.Count("razor-error-file", Tsv.Escape(v.Rel));
    }

    static int Offset(SourceText t, LinePosition p) =>
        p.Line >= t.Lines.Count ? t.Length : Math.Min(t.Lines[p.Line].Start + p.Character, t.Lines[p.Line].EndIncludingLineBreak);

    // ── the shadow writer ───────────────────────────────────────────────────────────────────

    public sealed class Writer
    {
        readonly string dir, root;
        readonly List<string[]> rows = new();
        int next;
        readonly SortedDictionary<string, View> pending = new(StringComparer.Ordinal);
        readonly Dictionary<View, CSharpCompilation> comps = new();

        // per shadowed view (its escaped path), the lines a recorded span covers (C90)
        public readonly Dictionary<string, HashSet<int>> Covered = new(StringComparer.Ordinal);
        // per shadowed view, the view offsets the writer blanked (View.Blanked)
        public readonly Dictionary<string, List<(int Start, int End)>> Blanked = new(StringComparer.Ordinal);

        // C90 with review round 1 item 1: a view site is unreached when no recorded span covers its
        // line, or when every place it was found lies in C# the writer blanked
        public bool Unreached(string file, int line, List<int> at) =>
            Covered.TryGetValue(file, out var lines)
            && (!lines.Contains(line) || at is { Count: > 0 } && Blanked.TryGetValue(file, out var b) && at.All(x => b.Any(r => x >= r.Start && x < r.End)));

        public Writer(string dir, string root) { this.dir = dir; this.root = root; }

        // views are numbered in path order over the whole corpus: collected, written at Finish
        public void Write(View v, CSharpCompilation comp)
        {
            if (Path.GetFileName(v.Full) == "_ViewImports.cshtml") return;
            pending[v.Rel] = v;
            comps[v] = comp;
        }

        public string Finish(Oracle.Out o)
        {
            foreach (var v in pending.Values)
            {
                var name = $"{next++}.cs";
                var (text, spans) = Shadow(v, comps[v], o);
                using (var fs = new FileStream(Path.Combine(dir, name), FileMode.CreateNew, FileAccess.Write))
                using (var w = new StreamWriter(fs, new UTF8Encoding(false)))
                    w.Write(text);
                rows.Add(new[] { "view", name, Tsv.Escape(v.Rel), v.LineCount.ToString(CultureInfo.InvariantCulture) });
                var covered = Covered[Tsv.Escape(v.Rel)] = new HashSet<int>();
                Blanked[Tsv.Escape(v.Rel)] = v.Blanked;
                foreach (var s in spans)
                {
                    rows.Add(new[] { "span", name, I(s.Line), I(s.Col + 1), I(s.EndLine), I(s.EndCol + 1), s.Kind });
                    for (int l = s.Line; l <= s.EndLine; l++) covered.Add(l);
                }
            }
            var path = Path.Combine(dir, "manifest.tsv");
            using (var tsv = new Tsv(path))
                foreach (var r in rows) tsv.Row(r);
            return path;
        }

        static string I(int n) => n.ToString(CultureInfo.InvariantCulture);
    }

    sealed class Line
    {
        public char[] Chars;
        public bool[] Painted;
        public bool Directive;
        public string Prefix = "";
        public readonly List<(string Text, string Kind)> Appends = new();
        public readonly List<(int Col, string Text)> Inserts = new();
    }

    // `@using (…)` is a using statement, C#, not the directive
    static readonly Regex DirectiveRx = new(@"\A\s*@(using(?!\s*\()|model|inherits|inject|page|attribute|namespace|implements|layout|typeparam|addTagHelper|removeTagHelper|tagHelperPrefix|preservewhitespace|rendermode)\b",
        RegexOptions.CultureInvariant);
    static readonly Regex PageRx = new(@"\A\s*@page\s+""([^""\\\r\n]*)""\s*\z", RegexOptions.CultureInvariant);
    static readonly Regex AttributeRx = new(@"\A\s*@attribute\s+(\[[^\r\n]*\])\s*\z", RegexOptions.CultureInvariant);
    static readonly Regex TypeTextRx = new(@"\A[A-Za-z0-9_.:<>,\[\]?() ]+\z", RegexOptions.CultureInvariant);

    // Discard: an expression the engine's C# grammar refuses as a statement (a name, a member or
    // element read, an operator), written as `_ = <expr>;` (slice-4.md: `Name;` is PartialParsing)
    // MemberExpr and MemberDiscard: the same, inside a `@functions`/`@code` method's markup, at class
    // level like Member (BTCPay ConfirmModal.cshtml)
    enum Kind { Using, Render, Expr, Discard, Member, MemberExpr, MemberDiscard, Skip }

    static bool Statement(SyntaxNode e) => (e is ArgumentSyntax a ? a.Expression : e) switch
    {
        InvocationExpressionSyntax or AwaitExpressionSyntax or BaseObjectCreationExpressionSyntax or AssignmentExpressionSyntax => true,
        PostfixUnaryExpressionSyntax pu => pu.IsKind(SyntaxKind.PostIncrementExpression) || pu.IsKind(SyntaxKind.PostDecrementExpression),
        PrefixUnaryExpressionSyntax pr => pr.IsKind(SyntaxKind.PreIncrementExpression) || pr.IsKind(SyntaxKind.PreDecrementExpression),
        ConditionalAccessExpressionSyntax ca => Statement(ca.WhenNotNull),
        _ => false,
    };

    static (string Text, List<(int Line, int Col, int EndLine, int EndCol, string Kind)> Spans) Shadow(View v, CSharpCompilation comp, Oracle.Out o)
    {
        var vt = v.Text;
        var lines = new List<Line>();
        for (int i = 0; i < v.LineCount; i++)
        {
            var s = i < vt.Lines.Count ? vt.ToString(vt.Lines[i].Span) : "";
            if (i == 0 && s.Length > 0 && s[0] == '\uFEFF') s = " " + s[1..];
            var chars = s.Select(c => c == '\t' ? '\t' : ' ').ToArray();
            lines.Add(new Line { Chars = chars, Painted = new bool[chars.Length] });
        }
        var spans = new List<(int Line, int Col, int EndLine, int EndCol, string Kind)>();
        if (lines.Count == 0) return ("", spans);
        if (v.Import || v.Trees.Count == 0 || !v.Ok) return (new string('\n', lines.Count), spans);

        // the view's class (one partial class over its trees)
        INamedTypeSymbol sym = null;
        foreach (var t in v.Trees)
            if (t.GetRoot().DescendantNodes().OfType<ClassDeclarationSyntax>().FirstOrDefault() is ClassDeclarationSyntax c0)
            { sym = comp.GetSemanticModel(t).GetDeclaredSymbol(c0) as INamedTypeSymbol; if (sym != null) break; }

        // the C# spans, classified by the generated syntax that holds them
        var code = new List<(int Start, int End, Kind K, int Semi)>();   // view offsets; Semi: where `;` goes, or -1
        var usings = new List<string>();
        foreach (var r in Merged(v))
        {
            var root = r.Tree.GetRoot();
            var cls = root.DescendantNodes().OfType<ClassDeclarationSyntax>().FirstOrDefault();
            var gen = r.Tree.GetText();
            int at = r.Start;
            while (at < r.End && char.IsWhiteSpace(gen[at])) at++;
            if (at >= r.End) continue;
            int to = r.End;
            while (to > at && char.IsWhiteSpace(gen[to - 1])) to--;
            var node = root.FindToken(at).Parent ?? root;
            Kind k;
            int semi = -1;
            if (node.FirstAncestorOrSelf<UsingDirectiveSyntax>() is UsingDirectiveSyntax u)
            {
                // C42, C52: a using is copied only from checked names; an import's other usings are
                // `viewimports-skipped`, a view's own are logged
                var ns = u.NamespaceOrType?.ToString() ?? "";
                var alias = u.Alias?.Name.Identifier.ValueText;
                string text = !Dotted(ns) ? null
                    : !u.StaticKeyword.IsKind(SyntaxKind.None) ? $"using static {ns};"
                    : alias == null ? $"using {ns};"
                    : Dotted(alias) && !alias.Contains('.') && !alias.Contains(':') ? $"using {alias} = {ns};" : null;
                if (text != null) usings.Add(text);
                else if (r.Path != v.Full) o.Count("viewimports-skipped", Tsv.Escape(v.Rel));
                else Program.Log("shadow-dropped-using " + Tsv.Escape(v.Rel));
                continue;
            }
            if (r.Path != v.Full || cls == null) continue;
            // a directive's tokens (`@model`, `@inject`, `@page`'s route, ...) wherever the
            // generator puts them: the line is blanked and its text generated from checks
            if (r.At.Line < lines.Count && DirectiveRx.IsMatch(LineText(vt, r.At.Line))) continue;
            // outside the class body (its attributes, its base list): generated text only
            if (at <= cls.OpenBraceToken.SpanStart || at >= cls.CloseBraceToken.SpanStart) continue;
            var member = node.AncestorsAndSelf().OfType<MemberDeclarationSyntax>().FirstOrDefault(m => m.Parent == cls);
            // a span between members (a `@code` block's whole lines): class level
            if (member == null && node.AncestorsAndSelf().Contains(cls)) k = Kind.Member;
            else if (member == null) continue;
            else if (member is MethodDeclarationSyntax md && md.Identifier.ValueText is "ExecuteAsync" or "BuildRenderTree")
            {
                var span = TextSpan.FromBounds(at, to);
                var whole = root.FindNode(span, getInnermostNodeForTie: false);
                // a name the generator wraps in its own `nameof`/`typeof` (a component
                // parameter's attribute name): not the view's C#
                if (Wrapped(whole, span)) continue;
                (k, semi) = Expression(root, span, gen) ?? (Kind.Render, -1);
            }
            // the generator's own holders of directive tokens (`@model`, `@inject`, `@page`'s
            // route, `@typeparam`): the directive line is blanked, its text generated from checks
            else if (member is MethodDeclarationSyntax { Identifier.ValueText: "__RazorDirectiveTokenHelpers__" }) continue;
            else if (member is PropertyDeclarationSyntax pd && pd.AttributeLists.SelectMany(a => a.Attributes).Any(a => a.Name.ToString().Contains("RazorInject"))) continue;
            else
            {
                // markup inside a member's body (`@functions { void F() { <a id="@x"> } }`): its
                // expressions are discards too, at class level
                var span = TextSpan.FromBounds(at, to);
                var whole = root.FindNode(span, getInnermostNodeForTie: false);
                var ex = !Wrapped(whole, span) && whole.Ancestors().Any(x => x is BlockSyntax) ? Expression(root, span, gen) : null;
                k = ex is (Kind e0, _) ? (e0 == Kind.Expr ? Kind.MemberExpr : Kind.MemberDiscard) : Kind.Member;
                semi = ex?.End ?? -1;
            }
            int vs = Offset(vt, r.At);
            // the `;` offset in the view: just past the expression itself, before any trailing
            // comment, through the unmerged mapping of its last character
            int vsemi = semi > 0 && v.ViewOffset(r.Tree, at + semi - 1) is int last && last + 1 > vs && last + 1 <= vs + r.ViewLength ? last + 1 : -1;
            code.Add((vs, vs + r.ViewLength, k, vsemi));
        }
        foreach (var (s, e, _, _) in code) Paint(lines, vt, s, e);

        // directive lines: wholly blanked when no C# of theirs was painted
        for (int i = 0; i < lines.Count; i++)
        {
            if (DirectiveRx.IsMatch(LineText(vt, i)) && !lines[i].Painted.Any(b => b)) lines[i].Directive = true;
        }
        var first = code.Where(c => c.K != Kind.Using).Select(c => FirstChar(vt, c.Start, c.End)).Where(x => x >= 0).DefaultIfEmpty(-1).Min();
        var firstPos = first < 0 ? new LinePosition(lines.Count - 1, 0) : vt.Lines.GetLinePosition(first);
        int header = first < 0 ? lines.Count - 1 : firstPos.Line - 1;     // -1: the first span is on line 1

        // line 1: the usings; then each attribute and route on its own line, before the header
        var pre = string.Concat(usings.Distinct().Select(u => u + " "));
        var attrs = new List<(int Line, string Text)>();
        for (int i = 0; i < lines.Count; i++)
        {
            var text = i < vt.Lines.Count ? vt.ToString(vt.Lines[i].Span).TrimStart('\uFEFF') : "";
            if (!lines[i].Directive) continue;
            string gen = null;
            if (v.Component && PageRx.Match(text) is { Success: true } pm) gen = $"[global::Microsoft.AspNetCore.Components.RouteAttribute(\"{pm.Groups[1].Value}\")]";
            else if (AttributeRx.Match(text) is { Success: true } am) gen = am.Groups[1].Value;
            if (gen == null) continue;
            if (header >= 0 && i <= header) attrs.Add((i, gen));
            else Program.Log("shadow-dropped-directive " + Tsv.Escape(v.Rel) + ":" + (i + 1));
        }
        var name = sym?.Name is string n && SyntaxFacts.IsValidIdentifier(n) ? n : "__Shadow";
        var baseText = sym?.BaseType is INamedTypeSymbol bt && bt.SpecialType != SpecialType.System_Object
            ? bt.ToDisplayString(SymbolDisplayFormat.FullyQualifiedFormat) : null;
        if (baseText != null && !TypeTextRx.IsMatch(baseText)) baseText = null;
        baseText ??= v.Component ? "global::Microsoft.AspNetCore.Components.ComponentBase" : "global::Microsoft.AspNetCore.Mvc.Razor.RazorPage<dynamic>";
        string Open(int k) => v.Component
            ? $"protected override void BuildRenderTree{(k == 0 ? "" : "__" + k)}(global::Microsoft.AspNetCore.Components.Rendering.RenderTreeBuilder __builder) {{"
            : $"public {(k == 0 ? "override " : "")}async global::System.Threading.Tasks.Task ExecuteAsync{(k == 0 ? "" : "__" + k)}() {{";
        var head = $"public partial class {name} : {baseText} {{ {Open(0)}";

        if (header >= 0)
        {
            if (pre.Length > 0) lines[0].Appends.Add((pre.TrimEnd(), "directive"));
            foreach (var (i, t) in attrs) lines[i].Appends.Add((t, "directive"));
            lines[header].Appends.Add((head, "header"));
        }
        else lines[0].Prefix = pre + head + " ";

        // `;` after each expression; `}` before a member block, the render method reopened after it
        bool open = true;
        int reopened = 0;
        foreach (var (s, e, k, semi) in code.Where(c => c.K != Kind.Using).OrderBy(c => c.Start))
        {
            int fc = FirstChar(vt, s, e);
            if (fc < 0) continue;
            var pos = vt.Lines.GetLinePosition(fc);
            string reopen = null;
            bool atClass = k is Kind.Member or Kind.MemberExpr or Kind.MemberDiscard, discard = k is Kind.Discard or Kind.MemberDiscard;
            if (atClass && open) { Before(lines, pos, "}"); open = false; }
            else if (!atClass && !open) { reopen = Open(++reopened); open = true; }
            // the reopened method's header and the discard as one text, so the discard never lands
            // before the header (BTCPay VueLight.cshtml)
            if (reopen != null && discard) Before(lines, pos, reopen + " _ =");
            else
            {
                if (reopen != null) Before(lines, pos, reopen);
                if (discard && !Before(lines, pos, "_ =", optional: true))
                {
                    // no room for even `_=` (`@a.B @c`, whose `;` takes the gap): the expression is
                    // blanked, and its view range kept, so a site in it is the oracle's
                    // `shadow-unreached` (C90) even when other code keeps the line's span (review
                    // round 1 item 1; Views.test_CS_S39, Shapes.cshtml:17)
                    Program.Log("shadow-no-discard " + Tsv.Escape(v.Rel) + ":" + (pos.Line + 1));
                    Unpaint(lines, vt, s, e);
                    v.Blanked.Add((s, e));
                    continue;
                }
            }
            if (discard || k is Kind.Expr or Kind.MemberExpr)
            {
                // a trailing comment (`asp-for="A.B // c`) is blanked, so the `;` is never inside it
                // (security review, LOW 7)
                if (semi >= 0 && semi < e) Unpaint(lines, vt, semi, e);
                After(lines, vt.Lines.GetLinePosition(semi >= 0 ? semi : LastChar(vt, s, e) + 1), ";");
            }
        }

        // past the last line: the render method's and class's closing, the injected properties
        var tail = new List<string>();
        if (open) tail.Add("}");
        if (sym != null)
            foreach (var p in sym.GetMembers().OfType<IPropertySymbol>())
                if (p.GetAttributes().Any(a => a.AttributeClass?.Name == "RazorInjectAttribute") && SyntaxFacts.IsValidIdentifier(p.Name))
                {
                    var t = p.Type.ToDisplayString(SymbolDisplayFormat.FullyQualifiedFormat);
                    if (TypeTextRx.IsMatch(t)) tail.Add($"public {t} {p.Name} {{ get; private set; }}");
                }
        tail.Add("}");

        var sb = new StringBuilder();
        for (int i = 0; i < lines.Count; i++)
        {
            var l = lines[i];
            var chars = (char[])l.Chars.Clone();
            foreach (var (c, t) in l.Inserts) for (int j = 0; j < t.Length; j++) chars[c + j] = t[j];
            var body = l.Directive ? "" : l.Prefix + new string(chars).TrimEnd();
            if (!l.Directive)
            {
                foreach (var (c0, c1) in Runs(l.Painted)) spans.Add((i + 1, l.Prefix.Length + c0, i + 1, l.Prefix.Length + c1, "code"));
                foreach (var (c, t) in l.Inserts) spans.Add((i + 1, l.Prefix.Length + c, i + 1, l.Prefix.Length + c + t.Length, "header"));
            }
            if (l.Prefix.Length > 0) spans.Add((i + 1, 0, i + 1, l.Prefix.Length, "header"));
            foreach (var (t, kind) in l.Appends)
            {
                if (body.Length > 0) body += " ";
                spans.Add((i + 1, body.Length, i + 1, body.Length + t.Length, kind));
                body += t;
            }
            sb.Append(body).Append('\n');
        }
        foreach (var t in tail) sb.Append(t).Append('\n');
        return (sb.ToString(), spans);
    }

    // a view's mappings, each tree's in order, with mappings that continue one another in the view
    // and are apart only by whitespace and directive lines in the generated text joined (the
    // generator maps `@(a, b)` in a tag helper attribute as `(`, `a, b` and `)`)
    static List<(SyntaxTree Tree, int Start, int End, string Path, LinePosition At, int ViewLength)> Merged(View v)
    {
        var out_ = new List<(SyntaxTree Tree, int Start, int End, string Path, LinePosition At, int ViewLength)>();
        foreach (var r in v.Ranges.OrderBy(r => r.Tree.FilePath, StringComparer.Ordinal).ThenBy(r => r.Start))
        {
            if (out_.Count > 0)
            {
                var p = out_[^1];
                if (p.Tree == r.Tree && p.Path == r.Path && p.Path == v.Full && r.Start >= p.End
                    && Offset(v.Text, r.At) == Offset(v.Text, p.At) + p.ViewLength && Trivia(r.Tree.GetText(), p.End, r.Start))
                {
                    out_[^1] = (p.Tree, p.Start, r.End, p.Path, p.At, p.ViewLength + Length(v, r));
                    continue;
                }
            }
            out_.Add((r.Tree, r.Start, r.End, r.Path, r.At, Length(v, r)));
        }
        return out_;
    }

    static int Length(View v, (SyntaxTree Tree, int Start, int End, string Path, LinePosition At) r) =>
        r.Path == v.Full ? Math.Max(0, Verbatim(r.Tree.GetText(), r.Start, r.End, v.Text, Offset(v.Text, r.At))) : r.End - r.Start;

    static bool Trivia(SourceText gen, int from, int to) =>
        gen.ToString(TextSpan.FromBounds(from, to)).Split('\n').All(l => l.Trim().Length == 0 || l.TrimStart().StartsWith('#'));

    static string LineText(SourceText vt, int i) => i < vt.Lines.Count ? vt.ToString(vt.Lines[i].Span).TrimStart('\uFEFF') : "";

    static IEnumerable<(int, int)> Runs(bool[] painted)
    {
        for (int i = 0; i < painted.Length; i++)
            if (painted[i])
            {
                int j = i;
                while (j < painted.Length && painted[j]) j++;
                yield return (i, j);
                i = j;
            }
    }

    static void Paint(List<Line> lines, SourceText vt, int s, int e)
    {
        for (int p = s; p < e && p < vt.Length; p++)
        {
            var lp = vt.Lines.GetLinePosition(p);
            if (lp.Line >= lines.Count) break;
            var l = lines[lp.Line];
            if (lp.Character >= l.Chars.Length) continue;
            var c = vt[p];
            if (c == '\uFEFF') continue;
            l.Chars[lp.Character] = c;
            if (!char.IsWhiteSpace(c)) l.Painted[lp.Character] = true;
        }
    }

    // a painted span blanked again: the view's tabs kept, every other character a space
    static void Unpaint(List<Line> lines, SourceText vt, int s, int e)
    {
        for (int p = s; p < e && p < vt.Length; p++)
        {
            var lp = vt.Lines.GetLinePosition(p);
            if (lp.Line >= lines.Count) break;
            var l = lines[lp.Line];
            if (lp.Character >= l.Chars.Length) continue;
            l.Chars[lp.Character] = vt[p] == '\t' ? '\t' : ' ';
            l.Painted[lp.Character] = false;
        }
    }

    static bool Wrapped(SyntaxNode whole, TextSpan span) => whole.Ancestors().Any(x => x.Span != span && (x is TypeOfExpressionSyntax
        || x is InvocationExpressionSyntax { Expression: IdentifierNameSyntax { Identifier.ValueText: "nameof" } }));

    // Expr or Discard for a span that is a whole generated expression or argument, or a part of
    // one that is an expression on its own (a tag helper's `asp-for="A.B"`, which the generator
    // writes as `__model => __model.A.B`; bare, the engine reads `A.B` as PartialParsing,
    // slice-6.md); else null
    // `End`: the offset in the span's text just past the expression, where its `;` goes; a trailing
    // comment is outside the expression (security review, LOW 7), so the node is found without it
    static (Kind K, int End)? Expression(SyntaxNode root, TextSpan span, SourceText gen)
    {
        var lone = Lone(gen.ToString(span));
        var core = lone != null ? new TextSpan(span.Start + lone.SpanStart, lone.Span.Length) : span;
        var whole = root.FindNode(core, getInnermostNodeForTie: false);
        int end = core.End - span.Start;
        if (whole.Span == core && whole is ArgumentSyntax or ExpressionSyntax) return (Statement(whole) ? Kind.Expr : Kind.Discard, end);
        if (whole is ExpressionSyntax && lone != null) return (Statement(lone) ? Kind.Expr : Kind.Discard, end);
        return null;
    }

    // `text` parsed alone as one whole expression with no diagnostic, its trivia only whitespace
    // and comments (no directive, no disabled text), else null
    static ExpressionSyntax Lone(string text)
    {
        var e = SyntaxFactory.ParseExpression(text);
        if (e.ContainsDiagnostics || e.FullSpan.Length != text.Length) return null;
        return e.GetLeadingTrivia().Concat(e.GetTrailingTrivia()).Any(x => x.IsDirective || x.IsKind(SyntaxKind.DisabledTextTrivia)
            || x.IsKind(SyntaxKind.SkippedTokensTrivia)) ? null : e;
    }

    static int FirstChar(SourceText vt, int s, int e)
    {
        for (int p = s; p < e && p < vt.Length; p++) if (!char.IsWhiteSpace(vt[p]) && vt[p] != '\uFEFF') return p;
        return -1;
    }

    static int LastChar(SourceText vt, int s, int e)
    {
        for (int p = Math.Min(e, vt.Length) - 1; p >= s; p--) if (!char.IsWhiteSpace(vt[p])) return p;
        return s;
    }

    static bool Free(Line l, int c) => c >= 0 && c < l.Chars.Length && !l.Painted[c] && l.Chars[c] == ' ' && !l.Inserts.Any(x => c >= x.Col && c < x.Col + x.Text.Length);

    // generated text before a position: into the blanked columns before it on its line, else past
    // the end of the line before
    static bool Before(List<Line> lines, LinePosition at, string text, bool optional = false)
    {
        var l = lines[at.Line];
        int start = at.Character - text.Length - 1;
        if (start >= 0 && Enumerable.Range(start, text.Length + 1).All(c => Free(l, c))) { l.Inserts.Add((start, text)); return true; }
        if (at.Line > 0 && !Enumerable.Range(0, at.Character).Any(c => c < l.Painted.Length && l.Painted[c]))
        { lines[at.Line - 1].Appends.Add((text, "header")); return true; }
        if (optional)
        {
            // the discard written tight, `_=` against the expression, where `_ =` has no room
            var tight = text.Replace(" ", "");
            start = at.Character - tight.Length;
            if (start >= 0 && Enumerable.Range(start, tight.Length).All(c => Free(l, c))) { l.Inserts.Add((start, tight)); return true; }
            return false;
        }
        Program.Log("shadow-misplaced " + text.Length);
        (at.Line > 0 ? lines[at.Line - 1] : l).Appends.Add((text, "header"));
        return true;
    }

    // generated text at a position: into blanked columns from it, else past the line's end
    static void After(List<Line> lines, LinePosition at, string text)
    {
        if (at.Line >= lines.Count) { lines[^1].Appends.Add((text, "header")); return; }
        var l = lines[at.Line];
        if (Enumerable.Range(at.Character, text.Length).All(c => Free(l, c))) { l.Inserts.Add((at.Character, text)); return; }
        if (!Enumerable.Range(at.Character, Math.Max(0, l.Painted.Length - at.Character)).Any(c => l.Painted[c]))
        { l.Appends.Add((text, "header")); return; }
        Program.Log("shadow-misplaced " + text.Length);
        l.Appends.Add((text, "header"));
    }
}

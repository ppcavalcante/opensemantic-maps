// The oracle mode (csharp-map 03 `CsMap/` `oracle` mode; C20, C21, C24, C29, C30, C42, C43, C45,
// C49, C50, C52, C56, C58, C59, C63, C67, C89, C90, C104): every use of a surface name in one
// corpus, read through Roslyn as data. No corpus or package code runs: package DLLs and packs are
// metadata references only, and the Razor generator is the SDK's, constructed directly.
//
// Manifest keys (beside mode, out and the load set): `root`; `dotnet` (`<sha256> <sdk version>`,
// the launcher's, C82 (4)); `surface`; `shadows` (the directory to create, 0700); one `file` per
// `corpus.py files` line (absolute); one `project` per in-scope project file (absolute); one
// `dep` per package compile DLL, `<project index> <absolute path>` (0-based, in `project`
// order); one `netcore` and one `aspnet` per reference DLL of the analysed TFM's two packs; and
// optionally `tree-deadline-ms`, the per-tree cancellation deadline (C45; 300000 by default).
//
// Per in-scope project, one CSharpCompilation (C50): its files the SDK's default glob (every
// listed `.cs` under its directory and not under a nested project's, nor matched by a literal
// `Compile Remove`), its in-root ProjectReference closure as compilation references, the
// NETCore pack, the AspNetCore pack for Microsoft.NET.Sdk.Web or a FrameworkReference to
// Microsoft.AspNetCore.App, and the packages of its own closure (a package DLL whose simple name
// is a pack assembly's is dropped, `package-overridden`, C43). The SDK's implicit usings and
// defined symbols for net10.0 Debug are added. A listed file under no read project is compiled
// on its own, with both packs and no package. Views go through the Razor generator (C42); the
// shadows are Razor.cs's.
//
// The TSV, through C44's writer: `#dotnet`, `#shadows`, then `#file`, the sites, `#fact`,
// `#extra` and `#count` lines, each sorted. A site is `<id>\t<kind>\t<file>\t<line>`, with a
// fifth `shape=<tag>` column on `handler` and `param` sites (C49 (c), C58, C89).
using System;
using System.Collections.Generic;
using System.Collections.Immutable;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

namespace CsMap;

static class Oracle
{
    // C67's categories, in order; `shadow-unreached` is C90's reported, non-fatal one
    public static readonly string[] Categories = {
        "not-in-surface", "refused-path", "syntax-error-file", "razor-error-file", "timeout-file", "semantic-error",
        "unbound", "unbound-surface-name", "expression-too-complex", "shadowed", "package-overridden",
        "escaped-spelling", "fact-name-skipped", "line-remap", "viewimports-skipped", "import-skipped",
        "unevaluated-property", "unevaluated-condition", "shadow-unreached" };
    const string Netcore = "netcore", Aspnet = "aspnet";
    static readonly string[] Views = { ".cshtml", ".razor" };

    public sealed class Out
    {
        public readonly SortedSet<string> Files = new(StringComparer.Ordinal);
        public readonly HashSet<(string Id, string Kind, string File, int Line, string Tag)> Sites = new();
        // a view site's places, as view offsets: C90's count tells a site in blanked C# (Razor.View.Blanked)
        public readonly Dictionary<(string Id, string Kind, string File, int Line, string Tag), List<int>> ViewAt = new();

        public void ViewSite((string Id, string Kind, string File, int Line, string Tag) site, int? at)
        {
            if (at is not int x) return;
            if (!ViewAt.TryGetValue(site, out var l)) ViewAt[site] = l = new List<int>();
            l.Add(x);
        }
        public readonly SortedDictionary<(string Kind, string File, string Name), SortedSet<string>> Facts = new();
        public readonly HashSet<(string Id, string File, int Line)> Extras = new();
        public readonly Dictionary<(string Cat, string File), int> Counts = new();
        public readonly Dictionary<string, int> Diagnostics = new(StringComparer.Ordinal);

        public void Count(string cat, string file, int n = 1)
        {
            if (Array.IndexOf(Categories, cat) < 0) throw new Refusal(3, "a count outside C67's categories: " + cat);
            if (n > 0) Counts[(cat, file)] = Counts.TryGetValue((cat, file), out var c) ? c + n : n;
        }
    }

    public sealed class Project
    {
        public string Full, Rel, Dir, Sdk, Name;
        public Projects.Proj P;
        public readonly List<string> Deps = new();
        public readonly List<string> Cs = new(), ViewFiles = new();
        public List<Project> Closure = new();
        public CSharpCompilation Comp;
        public bool AspNet;
    }

    // C41, C42: a manifest input is an absolute, normalised path (under `root` when one is given)
    // that is a regular file and not a link; the launcher wrote real paths, so anything else is a
    // tampered manifest
    static string Input(string path, string root, string key)
    {
        if (!Path.IsPathFullyQualified(path) || Path.GetFullPath(path) != path)
            throw new Refusal(2, $"a manifest {key} path that is not absolute and normalised");
        if (root != null && !path.StartsWith(root + "/", StringComparison.Ordinal))
            throw new Refusal(2, $"a manifest {key} outside the root");
        var fi = new FileInfo(path);
        if (fi.LinkTarget != null || (fi.Exists && fi.Attributes.HasFlag(FileAttributes.ReparsePoint)))
            throw new Refusal(2, $"a manifest {key} that is a link");
        if (!fi.Exists) throw new Refusal(2, $"a manifest {key} that is not a regular file");
        return path;
    }

    public static int Run(Manifest m)
    {
        var root = m.Path("root").TrimEnd('/');
        var dotnet = m.One("dotnet").Split(' ');
        if (dotnet.Length != 2) throw new Refusal(2, "the manifest's dotnet is not <sha256> <version>");
        var surface = ReadSurface(m.Path("surface"));
        int deadline = m.All("tree-deadline-ms").Select(v => int.Parse(v, CultureInfo.InvariantCulture)).DefaultIfEmpty(300_000).Last();
        var o = new Out();
        var files = new List<string>();
        foreach (var f in m.All("file")) files.Add(Input(f, root, "file"));
        if (files.Count == 0) throw new Refusal(2, "an oracle manifest with no file");
        var packs = new Dictionary<string, List<MetadataReference>> { [Netcore] = new(), [Aspnet] = new() };
        var packNames = new Dictionary<string, HashSet<string>> { [Netcore] = new(StringComparer.OrdinalIgnoreCase), [Aspnet] = new(StringComparer.OrdinalIgnoreCase) };
        foreach (var k in packs.Keys.ToList())
            foreach (var p in m.All(k))
            {
                Input(p, null, k);
                packs[k].Add(MetadataReference.CreateFromFile(p));
                packNames[k].Add(Path.GetFileNameWithoutExtension(p));
            }
        if (packs[Netcore].Count == 0) throw new Refusal(2, "an oracle manifest with no netcore reference");
        var pinned = new HashSet<MetadataReference>(packs.Values.SelectMany(v => v));

        // the projects, read by the one reader (C84), then their files
        var listed = m.All("project").Select(p => Input(p, root, "project")).ToList();
        var projs = new List<Project>();
        if (listed.Count > 0)
        {
            var (read, pc) = Projects.Evaluate(root, new SortedSet<string>(listed.Select(Path.GetFullPath), StringComparer.Ordinal));
            foreach (var ((name, file), n) in pc.N)
                if (name is "import-skipped" or "unevaluated-property" or "unevaluated-condition") o.Count(name, file, n);
            for (int i = 0; i < listed.Count; i++)
                if (read.TryGetValue(Path.GetFullPath(listed[i]), out var p))
                    projs.Add(new Project { Full = p.Full, Rel = p.Rel, Dir = Path.GetDirectoryName(p.Full), Sdk = p.Sdk, P = p,
                        Name = Path.GetFileNameWithoutExtension(p.Full) });
            foreach (var d in m.All("dep"))
            {
                var sp = d.IndexOf(' ');
                if (sp <= 0 || !int.TryParse(d[..sp], NumberStyles.None, CultureInfo.InvariantCulture, out var ix) || ix >= listed.Count
                    || !Path.IsPathFullyQualified(d[(sp + 1)..])) throw new Refusal(2, "a manifest dep line is not <index> <absolute path>");
                Input(d[(sp + 1)..], null, "dep");
                var owner = projs.FirstOrDefault(p => p.Full == Path.GetFullPath(listed[ix]));
                owner?.Deps.Add(d[(sp + 1)..]);
            }
            foreach (var p in projs)
            {
                var closure = Projects.Closure(p.P, read).ToHashSet(StringComparer.Ordinal);
                p.Closure = projs.Where(q => closure.Contains(q.Rel)).ToList();
                p.AspNet = p.Sdk == "Microsoft.NET.Sdk.Web" || p.P.Other.Any(x => x.Kind == "FrameworkReference.Include"
                    && x.Value.Trim().Equals("Microsoft.AspNetCore.App", StringComparison.OrdinalIgnoreCase));
            }
        }
        var orphan = new Project { Full = root + "/<none>.csproj", Rel = "-", Dir = root, Sdk = "Microsoft.NET.Sdk.Web", Name = "Orphan",
            AspNet = true, P = null };
        foreach (var f in files)
        {
            var owner = projs.Where(p => f.StartsWith(p.Dir + "/", StringComparison.Ordinal))
                .OrderByDescending(p => p.Dir.Length).FirstOrDefault();
            if (owner != null && Removed(owner, f)) owner = null;
            owner ??= orphan;
            (Views.Contains(Path.GetExtension(f)) ? owner.ViewFiles : owner.Cs).Add(f);
        }
        if (orphan.Cs.Count + orphan.ViewFiles.Count > 0)
        {
            projs.Add(orphan);
            Program.Log($"orphan-files {orphan.Cs.Count + orphan.ViewFiles.Count}");
        }

        // in reference order: a project after its closure (a cycle is cut where it closes)
        var order = new List<Project>();
        var seen = new HashSet<Project>();
        void Visit(Project p) { if (!seen.Add(p)) return; foreach (var q in p.Closure) Visit(q); order.Add(p); }
        foreach (var p in projs) Visit(p);

#pragma warning disable CA1416 // macOS only, as the launcher
        Directory.CreateDirectory(m.Path("shadows"), UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
#pragma warning restore CA1416
        var shadows = new Razor.Writer(m.Path("shadows"), root);
        var cache = new Dictionary<string, MetadataReference>(StringComparer.Ordinal);
        foreach (var p in order)
            Compile(p, root, packs, packNames, pinned, cache, surface, deadline, shadows, o);

        // the shadows' manifest first: its sha256 binds the TSV to it (C81 (3))
        var manifest = shadows.Finish(o);
        // C90: a view site on a line no recorded span covers, or only in C# the writer blanked,
        // stays a site, and is counted
        foreach (var site in o.Sites)
            if (shadows.Unreached(site.File, site.Line, o.ViewAt.GetValueOrDefault(site))) o.Count("shadow-unreached", site.File);
        var sha = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(manifest))).ToLowerInvariant();
        foreach (var (id, n) in o.Diagnostics.OrderBy(kv => kv.Key, StringComparer.Ordinal)) Program.Log($"semantic-error {id} {n}");
        Write(m.Path("out"), dotnet, sha, surface, o);
        return 0;
    }

    static bool Removed(Project p, string f)
    {
        var rel = Path.GetRelativePath(p.Dir, f);
        foreach (var (kind, v, _) in p.P.Other)
            if (kind == "Compile.Remove")
                foreach (var g in v.Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
                {
                    var rx = "^" + Regex.Escape(g.Replace('\\', '/')).Replace(@"\*\*/", "(.*/)?").Replace(@"\*\*", ".*").Replace(@"\*", "[^/]*") + "$";
                    // C45: no backtracking, so a glob like `*a*a*…*b` costs linear time in the name
                    if (Regex.IsMatch(rel, rx, RegexOptions.CultureInvariant | RegexOptions.NonBacktracking)) return true;
                }
        return false;
    }

    public sealed class SurfaceSet
    {
        public readonly Dictionary<string, string> Kinds = new(StringComparer.Ordinal);
        public readonly HashSet<string> Members = new(StringComparer.Ordinal);
    }

    static SurfaceSet ReadSurface(string path)
    {
        var s = new SurfaceSet();
        foreach (var line in File.ReadLines(path))
        {
            if (line.Length == 0 || line[0] == '#') continue;
            var f = line.Split('\t');
            if (f.Length < 2) throw new Refusal(2, "a surface line with no kind");
            s.Kinds[f[0]] = f[1];
            if (f[1] is "method" or "property" or "field" or "event") s.Members.Add(f[0][(f[0].LastIndexOf('.') + 1)..]);
        }
        if (s.Kinds.Count == 0) throw new Refusal(2, "an empty surface");
        return s;
    }

    // the SDK's implicit usings (Microsoft.NET.Sdk.CSharp.props, Sdk.Server.props, Worker.props at
    // 11.0.101) for net10.0, when ImplicitUsings is true or enable
    static readonly string[] BaseUsings = { "System", "System.Collections.Generic", "System.IO", "System.Linq", "System.Net.Http",
        "System.Threading", "System.Threading.Tasks" };
    static readonly string[] WebUsings = { "System.Net.Http.Json", "Microsoft.AspNetCore.Builder", "Microsoft.AspNetCore.Hosting",
        "Microsoft.AspNetCore.Http", "Microsoft.AspNetCore.Routing", "Microsoft.Extensions.Configuration",
        "Microsoft.Extensions.DependencyInjection", "Microsoft.Extensions.Hosting", "Microsoft.Extensions.Logging" };
    static readonly string[] WorkerUsings = { "Microsoft.Extensions.Configuration", "Microsoft.Extensions.DependencyInjection",
        "Microsoft.Extensions.Hosting", "Microsoft.Extensions.Logging" };

    static string Prop(Project p, string name) => p.P?.Props != null && p.P.Props.TryGetValue(name, out var v) ? v.Trim() : null;

    // the deepest bracket nesting a file is parsed at. Measured with the guard off, on one
    // expression-bodied member of N nested parentheses (SDK 11.0.101, slice-4.md): up to 19000
    // the file is read; 19500 to 21500 it is counted expression-too-complex; from 22000 the
    // parser overflows the main thread's stack and the process aborts. 4000 is a margin below
    // both; other shapes ([ and {, statements) were not measured
    public const int MaxNesting = 4000;

    // the deepest nesting of ( [ { in the file's tokens, from the lexer alone (a view's text
    // too: its markup lexes as C# tokens, so this bounds the C# the generator parses from it)
    public static int Nesting(SourceText text, CSharpParseOptions po)
    {
        int depth = 0, max = 0;
        foreach (var t in SyntaxFactory.ParseTokens(text.ToString(), options: po))
        {
            var k = t.Kind();
            if (k is SyntaxKind.OpenParenToken or SyntaxKind.OpenBracketToken or SyntaxKind.OpenBraceToken) max = Math.Max(max, ++depth);
            else if (k is SyntaxKind.CloseParenToken or SyntaxKind.CloseBracketToken or SyntaxKind.CloseBraceToken) depth = Math.Max(0, depth - 1);
        }
        return max;
    }

    public static CSharpParseOptions ParseOptions(Project p)
    {
        var lang = LanguageVersion.CSharp14;
        if (Prop(p, "LangVersion") is string lv && LanguageVersionFacts.TryParse(lv, out var parsed)) lang = parsed;
        // net10.0 Debug (Microsoft.NET.Sdk.BeforeCommon.targets, C50)
        var symbols = new List<string> { "DEBUG", "TRACE", "NET", "NETCOREAPP", "NET10_0" };
        for (int v = 5; v <= 10; v++) symbols.Add($"NET{v}_0_OR_GREATER");
        symbols.AddRange(new[] { "NETCOREAPP1_0_OR_GREATER", "NETCOREAPP1_1_OR_GREATER", "NETCOREAPP2_0_OR_GREATER",
            "NETCOREAPP2_1_OR_GREATER", "NETCOREAPP2_2_OR_GREATER", "NETCOREAPP3_0_OR_GREATER", "NETCOREAPP3_1_OR_GREATER" });
        if (Prop(p, "DefineConstants") is string dc)
            symbols.AddRange(dc.Split(';', ',').Select(s => s.Trim()).Where(s => Regex.IsMatch(s, @"\A[A-Za-z_][A-Za-z0-9_]*\z")));
        return new CSharpParseOptions(lang, DocumentationMode.None, SourceCodeKind.Regular, symbols.Distinct())
            .WithFeatures(new[] { new KeyValuePair<string, string>("use-roslyn-tokenizer", "true") });
    }

    static void Compile(Project p, string root, Dictionary<string, List<MetadataReference>> packs,
        Dictionary<string, HashSet<string>> packNames, HashSet<MetadataReference> pinned, Dictionary<string, MetadataReference> cache,
        SurfaceSet surface, int deadline, Razor.Writer shadows, Out o)
    {
        var po = ParseOptions(p);
        var trees = new List<SyntaxTree>();
        var corpus = new Dictionary<SyntaxTree, string>();
        foreach (var f in p.Cs)
        {
            var rel = Path.GetRelativePath(root, f);
            SourceText text;
            try { using var fs = File.OpenRead(f); text = SourceText.From(fs, Encoding.UTF8, SourceHashAlgorithm.Sha256); }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException) { o.Count("refused-path", Tsv.Escape(rel)); continue; }
            // C45: Roslyn's parser recurses unguarded through nested tuple types (ScanTupleType), so
            // a file nested past MaxNesting brackets would overflow the stack and end the run; the
            // lexer, which does not recurse, measures the depth first
            if (Nesting(text, po) > MaxNesting) { o.Count("expression-too-complex", Tsv.Escape(rel)); continue; }
            var tree = CSharpSyntaxTree.ParseText(text, po, f);
            trees.Add(tree);
            var errors = tree.GetDiagnostics().Where(d => d.Severity == DiagnosticSeverity.Error).ToList();
            // CS8078: an expression too long or complex to compile (C45)
            if (errors.Any(d => d.Id == "CS8078")) o.Count("expression-too-complex", Tsv.Escape(rel));
            else if (errors.Count > 0) o.Count("syntax-error-file", Tsv.Escape(rel));
            else corpus[tree] = rel;
        }
        // the implicit usings and <Using> items, as the SDK's GenerateGlobalUsings writes them
        var usings = new List<string>();
        var iu = Prop(p, "ImplicitUsings");
        if (iu != null && (iu.Equals("true", StringComparison.OrdinalIgnoreCase) || iu.Equals("enable", StringComparison.OrdinalIgnoreCase)))
        {
            usings.AddRange(BaseUsings);
            if (p.Sdk == "Microsoft.NET.Sdk.Web") usings.AddRange(WebUsings);
            if (p.Sdk == "Microsoft.NET.Sdk.Worker") usings.AddRange(WorkerUsings);
        }
        if (p.P != null)
            foreach (var (kind, v, item) in p.P.Other)
            {
                if (kind == "Using.Include" && Razor.Dotted(v.Trim()) && item.Attribute("Alias") == null && item.Attribute("Static") == null) usings.Add(v.Trim());
                if (kind == "Using.Remove") usings.RemoveAll(u => u == v.Trim());
            }
        if (usings.Count > 0)
            trees.Add(CSharpSyntaxTree.ParseText(string.Concat(usings.Distinct().Select(u => $"global using global::{u};\n")), po, "<implicit-usings>.cs"));

        var refs = new List<MetadataReference>(packs[Netcore]);
        var names = new HashSet<string>(packNames[Netcore], StringComparer.OrdinalIgnoreCase);
        if (p.AspNet) { refs.AddRange(packs[Aspnet]); names.UnionWith(packNames[Aspnet]); }
        foreach (var d in p.Deps)
        {
            if (names.Contains(Path.GetFileNameWithoutExtension(d))) { o.Count("package-overridden", Tsv.Escape(p.Rel)); continue; }
            if (!cache.TryGetValue(d, out var r)) cache[d] = r = MetadataReference.CreateFromFile(d);
            refs.Add(r);
        }
        foreach (var q in p.Closure) if (q.Comp != null) refs.Add(q.Comp.ToMetadataReference());
        var options = new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary, allowUnsafe: true,
            nullableContextOptions: Prop(p, "Nullable")?.ToLowerInvariant() switch
            {
                "enable" => NullableContextOptions.Enable, "warnings" => NullableContextOptions.Warnings,
                "annotations" => NullableContextOptions.Annotations, _ => NullableContextOptions.Disable,
            }, concurrentBuild: false, metadataImportOptions: MetadataImportOptions.Public);
        var comp = CSharpCompilation.Create(p.Name, trees, refs, options);

        // the views (C42): the SDK's generator over every view of the project, imports included
        var views = new List<Razor.View>();
        if (p.ViewFiles.Count > 0)
            comp = Razor.Generate(comp, p, root, po, Prop(p, "RazorLangVersion") ?? "10.0", Prop(p, "RootNamespace") ?? p.Name, o, views, deadline);
        p.Comp = comp;
        var read = views.Where(v => v.Ok && !v.Import && v.Trees.Count > 0).ToList();

        // a non-pack declaration of a surface full name (C43)
        foreach (var (tree, rel) in corpus.Select(kv => (kv.Key, kv.Value)).Concat(read.SelectMany(v => v.Trees.Select(t => (t, v.Rel)))))
            foreach (var t in tree.GetRoot().DescendantNodes().OfType<BaseTypeDeclarationSyntax>())
                if (comp.GetSemanticModel(tree).GetDeclaredSymbol(t) is INamedTypeSymbol nt && !nt.ContainingNamespace.IsGlobalNamespace
                    && surface.Kinds.ContainsKey(Surface.TypeId(nt))) o.Count("shadowed", Tsv.Escape(rel));
        foreach (var r in refs.Where(r => !pinned.Contains(r) && r is not CompilationReference))
            if (comp.GetAssemblyOrModuleSymbol(r) is IAssemblySymbol asm)
                foreach (var t in Walk(asm.GlobalNamespace))
                    if (Surface.Visible(t, out _) && !Surface.Outer(t).ContainingNamespace.IsGlobalNamespace && surface.Kinds.ContainsKey(Surface.TypeId(t)))
                        o.Count("shadowed", Tsv.Escape(Path.GetFileName(((PortableExecutableReference)r).FilePath ?? "-")));

        var ctx = new Ctx(comp, pinned, surface, o);
        foreach (var (tree, rel) in corpus) ctx.Trees[tree] = (Tsv.Escape(rel), null);
        foreach (var v in read) foreach (var t in v.Trees) ctx.Trees[t] = (Tsv.Escape(v.Rel), v);
        foreach (var (tree, rel) in corpus) Read(ctx, new[] { tree }, rel, null, deadline);
        foreach (var v in views.Where(v => v.Ok))
            if (read.Contains(v)) Read(ctx, v.Trees, v.Rel, v, deadline);
            else o.Files.Add(Tsv.Escape(v.Rel));                       // an import-only view: a file, no site (C54 (4))
        foreach (var tree in ctx.Trees.Keys.ToList())
            if (ctx.O.Files.Contains(ctx.Trees[tree].File)) Handlers.Find(ctx, tree);
        foreach (var v in views) shadows.Write(v, comp);
    }

    static IEnumerable<INamedTypeSymbol> Walk(INamespaceSymbol ns)
    {
        foreach (var t in ns.GetTypeMembers()) foreach (var x in Nested(t)) yield return x;
        foreach (var n in ns.GetNamespaceMembers()) foreach (var x in Walk(n)) yield return x;
    }

    static IEnumerable<INamedTypeSymbol> Nested(INamedTypeSymbol t)
    {
        yield return t;
        foreach (var n in t.GetTypeMembers()) foreach (var x in Nested(n)) yield return x;
    }

    // one tree's sites, facts and counts, kept only when the tree finishes inside its deadline
    // one file's trees (a corpus file's one, a view's generated ones) under one deadline
    static void Read(Ctx ctx, IEnumerable<SyntaxTree> trees, string rel, Razor.View view, int deadline)
    {
        var shown = Tsv.Escape(rel);
        using var cts = new CancellationTokenSource(deadline);
        var buf = new Out();
        try
        {
            foreach (var tree in trees)
            {
                var model = ctx.Comp.GetSemanticModel(tree);
                var errs = model.GetDiagnostics(cancellationToken: cts.Token).Where(d => d.Severity == DiagnosticSeverity.Error).ToList();
                if (errs.Any(d => d.Id == "CS8078")) throw new InsufficientExecutionStackException();
                buf.Count("semantic-error", shown, errs.Count);
                foreach (var d in errs) buf.Diagnostics[d.Id] = buf.Diagnostics.TryGetValue(d.Id, out var n) ? n + 1 : 1;
                new Walker(ctx, model, shown, view, buf, cts.Token).Visit(tree.GetRoot(cts.Token));
            }
        }
        catch (OperationCanceledException)
        {
            ctx.O.Count("timeout-file", shown);
            return;
        }
        catch (InsufficientExecutionStackException)
        {
            ctx.O.Count("expression-too-complex", shown);
            return;
        }
        ctx.O.Files.Add(shown);
        ctx.O.Sites.UnionWith(buf.Sites);
        foreach (var (s, at) in buf.ViewAt) foreach (var x in at) ctx.O.ViewSite(s, x);
        ctx.O.Extras.UnionWith(buf.Extras);
        foreach (var (k, v) in buf.Facts)
        {
            if (!ctx.O.Facts.TryGetValue(k, out var set)) ctx.O.Facts[k] = set = new(StringComparer.Ordinal);
            set.UnionWith(v);
        }
        foreach (var (k, v) in buf.Counts) ctx.O.Count(k.Cat, k.File, v);
        foreach (var (k, v) in buf.Diagnostics) ctx.O.Diagnostics[k] = ctx.O.Diagnostics.TryGetValue(k, out var n) ? n + v : v;
    }

    public sealed class Ctx
    {
        public readonly CSharpCompilation Comp;
        public readonly HashSet<MetadataReference> Pinned;
        public readonly SurfaceSet Surface;
        public readonly Out O;
        // the trees read: the file each prints as, and its view
        public readonly Dictionary<SyntaxTree, (string File, Razor.View View)> Trees = new();
        public Ctx(CSharpCompilation c, HashSet<MetadataReference> p, SurfaceSet s, Out o) { Comp = c; Pinned = p; Surface = s; O = o; }

        // a symbol from a pinned pack reference (C43), never by name
        public bool FromPack(ISymbol s) =>
            s?.ContainingAssembly is IAssemblySymbol a && Comp.GetMetadataReference(a) is MetadataReference r && Pinned.Contains(r);

        // the surface member a symbol is, or overrides or implements (C24), or null
        public ISymbol Credited(ISymbol s)
        {
            s = s.OriginalDefinition;
            if (s is IMethodSymbol { ReducedFrom: IMethodSymbol red }) s = red.OriginalDefinition;
            if (FromPack(s)) return s;
            for (var x = s; x != null; x = Overridden(x))
                if (FromPack(x)) return x.OriginalDefinition;
            var t = s.ContainingType;
            if (t != null && s is IMethodSymbol or IPropertySymbol or IEventSymbol)
                foreach (var i in t.AllInterfaces.Where(FromPack))
                    foreach (var im in i.GetMembers(s.Name))
                        if (SymbolEqualityComparer.Default.Equals(t.FindImplementationForInterfaceMember(im)?.OriginalDefinition, s))
                            return im.OriginalDefinition;
            return null;
        }

        static ISymbol Overridden(ISymbol s) => s switch
        {
            IMethodSymbol m => m.OverriddenMethod,
            IPropertySymbol p => p.OverriddenProperty,
            IEventSymbol e => e.OverriddenEvent,
            _ => null,
        };

        // a pack symbol's id (C43): namespace, the type's metadata name chain, the member's
        // metadata name; a constructor is its type's id
        public static string Id(ISymbol s)
        {
            if (s is INamedTypeSymbol t) return CsMap.Surface.TypeId(t.OriginalDefinition);
            if (s is IMethodSymbol { MethodKind: MethodKind.Constructor } c) return CsMap.Surface.TypeId(c.ContainingType.OriginalDefinition);
            if (s.ContainingType == null) return null;
            return CsMap.Surface.TypeId(s.ContainingType.OriginalDefinition) + "." + s.MetadataName;
        }
    }

    // writes the TSV (C30, C44, C68, C81 (3)): an id outside the surface exits 3
    static void Write(string path, string[] dotnet, string sha, SurfaceSet surface, Out o)
    {
        using var tsv = new Tsv(path);
        tsv.Row("#dotnet", dotnet[0], dotnet[1], "0");
        tsv.Row("#shadows", sha);
        foreach (var f in o.Files) tsv.Row("#file", "-", f, "1");
        var cmp = StringComparer.Ordinal;
        foreach (var s in o.Sites.OrderBy(s => s.File, cmp).ThenBy(s => s.Line).ThenBy(s => s.Id, cmp).ThenBy(s => s.Kind, cmp).ThenBy(s => s.Tag ?? "", cmp))
        {
            if (!surface.Kinds.ContainsKey(s.Id)) throw new Refusal(3, "a site id outside the surface: " + Tsv.Escape(s.Id));
            var line = s.Line.ToString(CultureInfo.InvariantCulture);
            if (s.Tag == null) tsv.Row(s.Id, s.Kind, s.File, line);
            else tsv.Row(s.Id, s.Kind, s.File, line, "shape=" + s.Tag);
        }
        foreach (var ((kind, file, name), ids) in o.Facts) tsv.Row("#fact", kind, file, name, string.Join(",", ids));
        foreach (var e in o.Extras.OrderBy(e => e.File, cmp).ThenBy(e => e.Line).ThenBy(e => e.Id, cmp))
            tsv.Row("#extra", e.Id, e.File, e.Line.ToString(CultureInfo.InvariantCulture));
        foreach (var ((cat, file), n) in o.Counts.OrderBy(kv => Array.IndexOf(Categories, kv.Key.Cat)).ThenBy(kv => kv.Key.File, cmp))
            tsv.Row("#count", cat, file, n.ToString(CultureInfo.InvariantCulture));
    }
}

// C49's site rule over one tree: one site per in-kind use of a pack member, at the first line of
// the expression where the match begins
sealed class Walker
{
    readonly Oracle.Ctx ctx;
    readonly SemanticModel model;
    readonly string file;
    readonly Razor.View view;
    readonly Oracle.Out o;
    readonly CancellationToken ct;

    public Walker(Oracle.Ctx ctx, SemanticModel model, string file, Razor.View view, Oracle.Out o, CancellationToken ct)
    { this.ctx = ctx; this.model = model; this.file = file; this.view = view; this.o = o; this.ct = ct; }

    // the C# language constructs (constructs.tsv; C76): the syntax kinds that spell each
    static readonly Dictionary<SyntaxKind, string> Constructs = new()
    {
        [SyntaxKind.ArgListKeyword] = "csharp.__arglist", [SyntaxKind.ArgListExpression] = "csharp.__arglist",
        [SyntaxKind.MakeRefKeyword] = "csharp.__makeref", [SyntaxKind.MakeRefExpression] = "csharp.__makeref",
        [SyntaxKind.RefTypeKeyword] = "csharp.__reftype", [SyntaxKind.RefTypeExpression] = "csharp.__reftype",
        [SyntaxKind.RefValueKeyword] = "csharp.__refvalue", [SyntaxKind.RefValueExpression] = "csharp.__refvalue",
        [SyntaxKind.FixedStatement] = "csharp.fixed", [SyntaxKind.FixedKeyword] = "csharp.fixed",
        [SyntaxKind.FunctionPointerType] = "csharp.function_pointer",
        [SyntaxKind.PointerType] = "csharp.pointer", [SyntaxKind.PointerIndirectionExpression] = "csharp.pointer",
        [SyntaxKind.PointerMemberAccessExpression] = "csharp.pointer", [SyntaxKind.AddressOfExpression] = "csharp.pointer",
        [SyntaxKind.StackAllocArrayCreationExpression] = "csharp.stackalloc",
        [SyntaxKind.ImplicitStackAllocArrayCreationExpression] = "csharp.stackalloc",
        [SyntaxKind.UnsafeStatement] = "csharp.unsafe", [SyntaxKind.UnsafeKeyword] = "csharp.unsafe",
    };

    public void Visit(SyntaxNode node)
    {
        ct.ThrowIfCancellationRequested();
        System.Runtime.CompilerServices.RuntimeHelpers.EnsureSufficientExecutionStack();
        if (IsNameof(node)) return;                                   // C49 (d): nameof is out
        foreach (var tok in node.ChildTokens())
            if (Constructs.TryGetValue(tok.Kind(), out var cid)) Construct(cid, tok.GetLocation());
        if (Constructs.TryGetValue(node.Kind(), out var nid)) Construct(nid, node.GetLocation());
        switch (node)
        {
            case InvocationExpressionSyntax inv: Invocation(inv); break;
            case MemberAccessExpressionSyntax ma when !IsInvoked(ma): Member(ma.Name, ma); break;
            case MemberBindingExpressionSyntax mb when !IsInvoked(mb): Member(mb.Name, mb); break;
            case IdentifierNameSyntax id: Identifier(id); break;
            case BaseObjectCreationExpressionSyntax oc: Creation(oc); break;
            case ElementAccessExpressionSyntax ea: Element(ea, ea); break;
            case ElementBindingExpressionSyntax eb: Element(eb, eb); break;
            case ImplicitElementAccessSyntax iea: ImplicitElement(iea); break;
            case AttributeSyntax at: Attribute(at); break;
        }
        foreach (var c in node.ChildNodes()) Visit(c);
    }

    bool IsNameof(SyntaxNode n) =>
        n is InvocationExpressionSyntax { Expression: IdentifierNameSyntax { Identifier.ValueText: "nameof" } } inv
        && model.GetSymbolInfo(inv, ct).Symbol == null;

    static bool IsInvoked(ExpressionSyntax e) => e.Parent is InvocationExpressionSyntax inv && inv.Expression == e;

    // C49 (a): the start of the expression where the match begins: a chain's head, and through
    // a conditional access whose bound part starts where the use does, that access's head
    static SyntaxNode Head(SyntaxNode n)
    {
        var start = n.SpanStart;
        for (var p = n.Parent; p != null; p = p.Parent)
        {
            if (p is ConditionalAccessExpressionSyntax ca && ca.WhenNotNull.SpanStart == start) { n = ca; start = ca.SpanStart; }
            else if (p.SpanStart != start) break;
        }
        return n;
    }

    // C49 (d) against the map's NOT_TARGET (build/lang/csharp.py): a write is a simple
    // assignment's target, a deconstruction's element (at any depth) and an `out` operand; a
    // compound assignment (`+=`, `??=`) and `++`/`--` read their target, as the map's read form
    // matches them (the engine on tests/csharp/oracle/s25, slice-4.md), so they are reads
    static bool IsWrite(SyntaxNode n)
    {
        while (n.Parent is ConditionalAccessExpressionSyntax ca && ca.WhenNotNull == n) n = ca;
        if (n.Parent is AssignmentExpressionSyntax a) return a.Left == n && a.IsKind(SyntaxKind.SimpleAssignmentExpression);
        if (n.Parent is ArgumentSyntax arg)
        {
            if (arg.RefKindKeyword.IsKind(SyntaxKind.OutKeyword)) return true;
            SyntaxNode t = arg.Parent;
            while (t is TupleExpressionSyntax && t.Parent is ArgumentSyntax up && up.Parent is TupleExpressionSyntax) t = up.Parent;
            return t is TupleExpressionSyntax && t.Parent is AssignmentExpressionSyntax d && d.Left == t
                && d.IsKind(SyntaxKind.SimpleAssignmentExpression);
        }
        return false;
    }

    // an event's site kind: a subscription (`+=`) is its write; an unsubscription (`-=`) is no
    // site, since C49 (d) lists subscription only and the map's event form is `+=` alone; any
    // other use is a read
    static string EventKind(SyntaxNode n)
    {
        while (n.Parent is ConditionalAccessExpressionSyntax ca && ca.WhenNotNull == n) n = ca;
        if (n.Parent is AssignmentExpressionSyntax a && a.Left == n)
            return a.IsKind(SyntaxKind.AddAssignmentExpression) ? "write" : a.IsKind(SyntaxKind.SubtractAssignmentExpression) ? null : "write";
        return "ref";
    }

    static string KindOf(ISymbol sym, SyntaxNode n) => sym is IEventSymbol ? EventKind(n) : IsWrite(n) ? "write" : "ref";

    void Invocation(InvocationExpressionSyntax inv)
    {
        var info = model.GetSymbolInfo(inv, ct);
        var sym = info.Symbol ?? Single(info);
        var name = inv.Expression switch
        {
            MemberAccessExpressionSyntax ma => ma.Name, MemberBindingExpressionSyntax mb => mb.Name,
            SimpleNameSyntax sn => sn, _ => null,
        };
        if (sym == null)
        {
            if (name != null && info.CandidateSymbols.IsEmpty) Unbound(name, inv.Expression);
            return;
        }
        if (sym is not IMethodSymbol ms) return;
        // a delegate's implicit Invoke is not a site (its field or property is); `d.Invoke()` is
        if (ms.MethodKind == MethodKind.DelegateInvoke && name?.Identifier.ValueText != "Invoke")
        {
            if (inv.Expression is MemberAccessExpressionSyntax ma) Member(ma.Name, ma);
            else if (inv.Expression is MemberBindingExpressionSyntax mb) Member(mb.Name, mb);
            else if (inv.Expression is IdentifierNameSyntax id) Reference(id);
            return;
        }
        if (ms.MethodKind is not (MethodKind.Ordinary or MethodKind.ReducedExtension or MethodKind.DelegateInvoke)) return;
        Site(ms, "call", inv, name?.Identifier, ReceiverOf(inv.Expression));
    }

    // a symbol all candidates of a failed overload resolution share, as one id (overloads collapse)
    static ISymbol Single(SymbolInfo info)
    {
        if (info.CandidateSymbols.IsEmpty || info.CandidateReason is not (CandidateReason.OverloadResolutionFailure
            or CandidateReason.Ambiguous or CandidateReason.Inaccessible or CandidateReason.NotInvocable)) return null;
        var ids = info.CandidateSymbols.Select(s => Oracle.Ctx.Id(s.OriginalDefinition)).Distinct().ToList();
        return ids.Count == 1 && ids[0] != null ? info.CandidateSymbols[0] : null;
    }

    static ExpressionSyntax ReceiverOf(ExpressionSyntax e) => e is MemberAccessExpressionSyntax ma ? ma.Expression : null;

    void Member(SimpleNameSyntax name, ExpressionSyntax at)
    {
        var info = model.GetSymbolInfo(name, ct);
        var sym = info.Symbol ?? Single(info);
        if (sym == null)
        {
            if (info.CandidateSymbols.IsEmpty) Unbound(name, at);
            return;
        }
        if (sym is not (IPropertySymbol or IFieldSymbol or IEventSymbol)) return;
        if (InInitializer(at)) return;
        if (KindOf(sym, at) is string kind) Site(sym, kind, at, name.Identifier, ReceiverOf(at));
    }

    void Identifier(IdentifierNameSyntax id)
    {
        if (id.Parent is MemberAccessExpressionSyntax ma && ma.Name == id) return;
        if (id.Parent is MemberBindingExpressionSyntax) return;
        if (id.Parent is InvocationExpressionSyntax inv && inv.Expression == id) return;
        if (id.Parent is QualifiedNameSyntax or AliasQualifiedNameSyntax or NameColonSyntax or NameEqualsSyntax) return;
        Reference(id);
    }

    void Reference(IdentifierNameSyntax id)
    {
        var info = model.GetSymbolInfo(id, ct);
        var sym = info.Symbol ?? Single(info);
        if (sym == null)
        {
            if (info.CandidateSymbols.IsEmpty && SyntaxFacts.IsInNamespaceOrTypeContext(id) == false && !id.IsVar
                && id.Identifier.ValueText != "dynamic" && id.Parent is not (TypeArgumentListSyntax or ParameterSyntax))
                Unbound(id, id);
            return;
        }
        if (sym is ITypeSymbol { TypeKind: TypeKind.Dynamic } && id.Identifier.ValueText == "dynamic")
        {
            Construct("csharp.dynamic", id.GetLocation());
            return;
        }
        if (sym is not (IPropertySymbol or IFieldSymbol or IEventSymbol)) return;
        // an object initializer's member, nested initializers included: a write at the
        // outermost `new` (C91; the map's construction form, FORMS["nested-initializer"]). A
        // member that holds a nested initializer (`StartInfo = { … }`) is one too: the map's
        // `StartInfo = $V` matches it there (slice-4.md)
        if (id.Parent is AssignmentExpressionSyntax a && a.Left == id && a.Parent is InitializerExpressionSyntax init)
        {
            if (Outermost(init) is BaseObjectCreationExpressionSyntax oc) Site(sym, "write", oc, id.Identifier, null);
            return;
        }
        if (InInitializer(id)) return;
        if (KindOf(sym, id) is string kind) Site(sym, kind, id, id.Identifier, null);
    }

    // the `new` an object initializer belongs to, through nested member initializers
    // (`new A { B = { C = v } }`): null for a `with` or collection initializer
    static BaseObjectCreationExpressionSyntax Outermost(InitializerExpressionSyntax init)
    {
        while (init.IsKind(SyntaxKind.ObjectInitializerExpression) && init.Parent is AssignmentExpressionSyntax a && a.Right == init
               && a.Parent is InitializerExpressionSyntax outer && outer.IsKind(SyntaxKind.ObjectInitializerExpression))
            init = outer;
        return init.IsKind(SyntaxKind.ObjectInitializerExpression) && init.Parent is BaseObjectCreationExpressionSyntax oc ? oc : null;
    }

    static bool InInitializer(SyntaxNode n) =>
        n.Parent is AssignmentExpressionSyntax a && a.Left == n && a.Parent is InitializerExpressionSyntax
        { RawKind: (int)SyntaxKind.ObjectInitializerExpression or (int)SyntaxKind.WithInitializerExpression };

    void Creation(BaseObjectCreationExpressionSyntax oc)
    {
        var info = model.GetSymbolInfo(oc, ct);
        var sym = info.Symbol ?? Single(info);
        var name = oc is ObjectCreationExpressionSyntax o2 ? LastName(o2.Type) : null;
        if (sym is IMethodSymbol { MethodKind: MethodKind.Constructor } ctor) Site(ctor, "call", oc, name?.Identifier, null);
        else if (sym == null && info.CandidateSymbols.IsEmpty && name != null && model.GetTypeInfo(oc, ct).Type is not { TypeKind: not TypeKind.Error })
            Unbound(name, oc);
    }

    // an index initializer's indexer (`[k] = v`), nested initializers included: a write at the
    // outermost `new` (C91)
    void ImplicitElement(ImplicitElementAccessSyntax iea)
    {
        if (iea.Parent is AssignmentExpressionSyntax a && a.Left == iea && a.Parent is InitializerExpressionSyntax init
            && Outermost(init) is BaseObjectCreationExpressionSyntax oc && model.GetSymbolInfo(iea, ct).Symbol is IPropertySymbol ix)
            Site(ix, "write", oc, null, null);
    }

    static SimpleNameSyntax LastName(TypeSyntax t) => t switch
    {
        SimpleNameSyntax s => s, QualifiedNameSyntax q => q.Right, AliasQualifiedNameSyntax a => a.Name, _ => null,
    };

    void Element(ExpressionSyntax e, ExpressionSyntax at)
    {
        if (model.GetSymbolInfo(e, ct).Symbol is IPropertySymbol { IsIndexer: true } ix)
            Site(ix, IsWrite(at) ? "write" : "ref", at, null, e is ElementAccessExpressionSyntax ea ? ea.Expression : null);
    }

    void Attribute(AttributeSyntax at)
    {
        var info = model.GetSymbolInfo(at, ct);
        var sym = info.Symbol ?? Single(info);
        if (sym is IMethodSymbol { MethodKind: MethodKind.Constructor } ctor) Site(ctor, "attr", at.Name, LastName(at.Name)?.Identifier, null);
        else if (sym == null && info.CandidateSymbols.IsEmpty && LastName(at.Name) is SimpleNameSyntax n) Unbound(n, at.Name);
    }

    void Construct(string id, Location loc)
    {
        if (!ctx.Surface.Kinds.ContainsKey(id)) { o.Count("not-in-surface", file); return; }
        // a construct is scored as a call, as 03's forms_for gives `construct` call and attr
        if (Line(loc.SourceSpan.Start) is int line)
        {
            o.Sites.Add((id, "call", file, line, null));
            o.ViewSite((id, "call", file, line, null), view?.ViewOffset(model.SyntaxTree, loc.SourceSpan.Start));
        }
    }

    // an unbound name, counted once per chain: only when its receiver, if any, binds (C45, C50)
    void Unbound(SimpleNameSyntax name, SyntaxNode at)
    {
        if (view != null && !view.Mapped(model.SyntaxTree, at.SpanStart)) return;
        ExpressionSyntax recv = name.Parent switch
        {
            MemberAccessExpressionSyntax ma when ma.Name == name => ma.Expression,
            MemberBindingExpressionSyntax mb => mb.FirstAncestorOrSelf<ConditionalAccessExpressionSyntax>()?.Expression,
            _ => null,
        };
        if (recv != null)
        {
            var rt = model.GetTypeInfo(recv, ct).Type;
            var rs = model.GetSymbolInfo(recv, ct).Symbol;
            bool bound = (rt != null && rt.TypeKind != TypeKind.Error) || rs is INamespaceSymbol
                || rs is INamedTypeSymbol { TypeKind: not TypeKind.Error };
            if (!bound || rt?.TypeKind == TypeKind.Dynamic) return;
        }
        o.Count("unbound", file);
        if (ctx.Surface.Members.Contains(name.Identifier.ValueText)) o.Count("unbound-surface-name", file);
    }

    // one site of a pack member (C43): credited per C24, its id in the surface, no fixed value
    // (C63), its name token spelled as its value (else escaped-spelling)
    void Site(ISymbol sym, string kind, SyntaxNode at, SyntaxToken? name, ExpressionSyntax receiver)
    {
        if (sym is IFieldSymbol f && Surface.Fixed(f)) return;
        var credited = ctx.Credited(sym);
        if (credited == null || credited is IFieldSymbol f2 && Surface.Fixed(f2)) return;
        var id = Oracle.Ctx.Id(credited);
        if (id == null) return;
        if (!ctx.Surface.Kinds.ContainsKey(id)) { o.Count("not-in-surface", file); return; }
        var head = Head(at);
        if (Line(head.SpanStart) is not int line) return;
        if (name is SyntaxToken t && t.Text != t.ValueText) { o.Count("escaped-spelling", file); return; }
        o.Sites.Add((id, kind, file, line, null));
        o.ViewSite((id, kind, file, line, null), view?.ViewOffset(model.SyntaxTree, head.SpanStart));
        if (receiver != null && !credited.IsStatic && credited.ContainingType != null) Fact(receiver, Surface.TypeId(credited.ContainingType.OriginalDefinition));
    }

    // the line of a position: in a corpus tree its own (never #line, C42); in a view's generated
    // tree the view line its mapping gives, else no site (generated code) or `line-remap`
    int? Line(int pos)
    {
        if (view == null) return model.SyntaxTree.GetLineSpan(new TextSpan(pos, 0)).StartLinePosition.Line + 1;
        return view.LineOf(model.SyntaxTree, pos, o, file);
    }

    // C44, C57: a receiver fact, when its text is a dotted name in the fact grammar
    void Fact(ExpressionSyntax receiver, string typeId)
    {
        var text = receiver.ToString();
        if (receiver is not (IdentifierNameSyntax or MemberAccessExpressionSyntax or ThisExpressionSyntax)) return;
        if (!FactName(text)) { o.Count("fact-name-skipped", file); return; }
        var k = ("receiver", file, text);
        if (!o.Facts.TryGetValue(k, out var set)) o.Facts[k] = set = new(StringComparer.Ordinal);
        set.Add(typeId);
    }

    public static bool FactName(string text)
    {
        if (text.Length == 0 || Encoding.UTF8.GetByteCount(text) > 256) return false;
        var segs = text.Split('.');
        if (segs.Length > 8) return false;
        for (int i = 0; i < segs.Length; i++)
        {
            var s = segs[i];
            if (!Regex.IsMatch(s, @"\A[A-Za-z_][A-Za-z0-9_]*\z")) return false;
            if (s == "this") { if (i != 0) return false; continue; }
            if (SyntaxFacts.GetKeywordKind(s) != SyntaxKind.None) return false;      // reserved, `base` among them
        }
        return true;
    }
}

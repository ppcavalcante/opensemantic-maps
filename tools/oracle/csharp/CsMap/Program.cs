// CsMap: our C# tool (csharp-map 03 `tools/oracle/csharp/CsMap/`). Run only through
// tools/oracle/csharp/launch.py, as `dotnet exec ... CsMap.dll <manifest>`, inside the profile.
//
// The manifest is one `<key>\t<value>` line per input, every path absolute (C41): `mode`, `out`,
// `tool`, `bcl`, `roslyn`, `razor`, then the mode's inputs. It reads only the manifest's paths,
// pack DLLs only through MetadataReference.CreateFromFile (never loaded), and writes only `out`,
// through one writer (C44). Diagnostics go to stderr, prefixed `CsMap: `; stdout stays empty.
//
// Exit: 0 written; 2 a field the writer refuses, a manifest it cannot read, or an assembly
// loaded from outside our load set (C41, C99 (1)); 3 a refusal of what it read (Surface.cs).
//
// Modes: `surface` (Surface.cs), `oracle` (Oracle.cs, Razor.cs, Handlers.cs) and `projects` (the Projects class below, C84's one reader of
// project files; it lives in this file because `launch.py build` compiles the committed files).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;
using System.Xml.Linq;

namespace CsMap;

static class Program
{
    static int Main(string[] args)
    {
        Manifest m;
        LoadSet load;
        try
        {
            if (args.Length != 1) throw new Refusal(2, "usage: CsMap.dll <manifest>");
            m = Manifest.Read(args[0]);
            load = new LoadSet(m);
        }
        catch (Refusal r) { Log(r.Message); return r.Code; }
        AssemblyLoadContext.Default.Resolving += load.Resolve;
        int rc = Run(m);
        if (rc == 0 && !load.Check()) rc = 2;
        // the oracle's loaded-assembly list, which launch.py checks again at exit (C41)
        if (m.All("loaded").FirstOrDefault() is string loaded)
            try
            {
                using var w = new Tsv(loaded);
                foreach (var a in AppDomain.CurrentDomain.GetAssemblies())
                    w.Row("loaded", Tsv.Escape(a.GetName().Name ?? "-"), Tsv.Escape(a.IsDynamic ? "<dynamic>" : a.Location));
            }
            catch (Exception e) when (e is IOException or Refusal) { Log("cannot write the loaded list"); rc = 2; }
        return rc;
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static int Run(Manifest m)
    {
        try
        {
            switch (m.One("mode"))
            {
                case "surface": return Surface.Run(m);
                case "projects": return Projects.Run(m);
                case "oracle": return Oracle.Run(m);
                default: throw new Refusal(2, "unknown mode");
            }
        }
        catch (Refusal r) { Log(r.Message); return r.Code; }
    }

    public static void Log(string msg) => Console.Error.WriteLine("CsMap: " + Tsv.Escape(msg));
}

sealed class Refusal : Exception
{
    public readonly int Code;
    public Refusal(int code, string msg) : base(msg) { Code = code; }
}

sealed class Manifest
{
    readonly List<KeyValuePair<string, string>> lines = new();

    public static Manifest Read(string path)
    {
        var m = new Manifest();
        string text;
        try { text = File.ReadAllText(path); }
        catch (Exception e) { throw new Refusal(2, "cannot read the manifest: " + e.GetType().Name); }
        foreach (var line in text.Split('\n'))
        {
            if (line.Length == 0) continue;
            var tab = line.IndexOf('\t');
            if (tab <= 0 || line.IndexOf('\t', tab + 1) >= 0 || line.IndexOf('\r') >= 0)
                throw new Refusal(2, "a manifest line is not <key>\\t<value>");
            m.lines.Add(new(line[..tab], line[(tab + 1)..]));
        }
        return m;
    }

    public IEnumerable<string> All(string key) => lines.Where(l => l.Key == key).Select(l => l.Value);

    public string One(string key)
    {
        var v = All(key).ToList();
        if (v.Count != 1) throw new Refusal(2, $"the manifest has {v.Count} `{key}` lines, not one");
        return v[0];
    }

    public string Path(string key)
    {
        var p = One(key);
        if (!System.IO.Path.IsPathFullyQualified(p)) throw new Refusal(2, $"the manifest's `{key}` is not absolute");
        return p;
    }
}

// C41, C99 (1): Roslyn and the Razor generator are found by absolute path through this handler;
// any other request (a `*.resources` satellite probe among them) is refused, without failing the
// run. At exit every loaded assembly must be ours, the BCL's or one of the allowed SDK DLLs.
sealed class LoadSet
{
    static readonly string[] Sdk = {
        "Microsoft.CodeAnalysis", "Microsoft.CodeAnalysis.CSharp",
        "Microsoft.CodeAnalysis.Razor.Compiler", "Microsoft.AspNetCore.Razor.Utilities.Shared" };
    readonly string tool, bcl, roslyn, razor;

    public LoadSet(Manifest m)
    {
        tool = m.Path("tool"); bcl = Dir(m.Path("bcl")); roslyn = Dir(m.Path("roslyn")); razor = Dir(m.Path("razor"));
    }

    static string Dir(string d) => d.TrimEnd('/') + "/";

    string Allowed(string name) => name switch
    {
        "Microsoft.CodeAnalysis" or "Microsoft.CodeAnalysis.CSharp" => roslyn + name + ".dll",
        "Microsoft.CodeAnalysis.Razor.Compiler" or "Microsoft.AspNetCore.Razor.Utilities.Shared" => razor + name + ".dll",
        _ => null,
    };

    public Assembly Resolve(AssemblyLoadContext ctx, AssemblyName name)
    {
        var p = name.Name == null ? null : Allowed(name.Name);
        if (p != null && name.CultureName is null or "" && File.Exists(p)) return ctx.LoadFromAssemblyPath(p);
        Program.Log("refused-load " + name.Name + (string.IsNullOrEmpty(name.CultureName) ? "" : " " + name.CultureName));
        return null;
    }

    public bool Check()
    {
        bool ok = true;
        foreach (var a in AppDomain.CurrentDomain.GetAssemblies())
        {
            var loc = a.IsDynamic ? "" : a.Location;
            var n = a.GetName().Name;
            bool fine = loc == tool || (loc.StartsWith(bcl, StringComparison.Ordinal) && !loc[bcl.Length..].Contains('/'))
                || (n != null && Allowed(n) == loc && Sdk.Contains(n));
            if (!fine) { Program.Log("loaded outside the load set: " + n); ok = false; }
        }
        return ok;
    }
}

// The projects mode (csharp-map 03 `CsMap/` `projects` mode; C38, C40, C44, C50, C84): the one
// reader of corpus project files. Manifest keys: `out`, `root` (the corpus root, a real path) and
// one `project` per in-scope project file (an absolute path under the root).
//
// Every file is read as data: no DTD (refused, `dtd-refused`), no resolver, at most 1 MiB and 32
// element levels (`xml-refused`), and only a regular file under the root whose every component
// below the root is no link and is an entry of its parent spelled exactly as stored, compared
// ordinally (a case or NFD spelling that a case- or normalization-insensitive volume would open
// is not plain, as on a case-sensitive host; review round 2). A project is read when its path matches C84's grammar and its `Sdk`
// attribute is one of SDKS (else `project-skipped`). Before its body comes the nearest
// `Directory.Build.props` from its directory up to the root, never above, which may chain to the
// next one up through the fixed `GetPathOfFileAbove('Directory.Build.props', ...)` import; the
// project and those files follow a literal `<Import>` that resolves to a file under the root
// (C50: BTCPay's Build/Common.csproj); any other import, and a second import of a file already
// read for the project, is `import-skipped`.
//
// Properties are set in document order, each value expanded when it is set, as MSBuild does,
// from the properties these files set (an unset one is empty) and capped at 4 KiB; a value
// holding `$([`, `@(` or `%(`, or a `$(` left after expansion, is never evaluated
// (`unevaluated-property`) and the earlier value stays. TargetFramework (net10.0, C50) and
// Configuration (Debug) are global: the files cannot set them. A `Condition` is read through
// C40's closed grammar, `'<a>' == '<b>'` and `!=` joined by `and` and `or`, each operand a
// literal or exactly `$(TargetFramework)` or `$(Configuration)`; any other is
// `unevaluated-condition` and its element is ignored.
//
// Items: a `PackageReference` with an `Include` and a `Version` (attribute or element) is kept
// when both, expanded, match C38's grammar, a later one of the same id replacing it; else it is a
// `refused` line, its text escaped and capped (C44, C84 (3)). Update and Remove forms are
// `package-skipped`. A `ProjectReference` resolves from the project's directory and counts only
// when it names a listed project under the root that was read (else `reference-skipped`).
//
// No project read is exit 3 with one stderr line, never an empty TSV.
// The TSV, through C44's writer: `#evaluated`, then per read project in path order `project
// <path> <sdk>`, its `package <path> <id> <version>`, `refused <path> <id> <version>`, its
// in-root ProjectReference closure `reference <path> <path>` and the files read for it beside
// itself, `import <path> <file>`; then `#count <name> <file> <n>`, the file being the one whose
// element was counted. Paths are root-relative.
static class Projects
{
    public const string Framework = "net10.0", Configuration = "Debug";
    const int MaxBytes = 1 << 20, MaxDepth = 32, MaxValue = 4096, MaxImports = 16, MaxShown = 200;
    const string MsbuildNs = "http://schemas.microsoft.com/developer/msbuild/2003";
    static readonly HashSet<string> Sdks = new(StringComparer.Ordinal) {
        "Microsoft.NET.Sdk", "Microsoft.NET.Sdk.Web", "Microsoft.NET.Sdk.Razor", "Microsoft.NET.Sdk.Worker",
        "Microsoft.NET.Sdk.BlazorWebAssembly", "Microsoft.NET.Sdk.WindowsDesktop" };
    // C38
    static readonly Regex Id = new(@"\A[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}\z", RegexOptions.CultureInvariant);
    static readonly Regex Version = new(@"\A[0-9]+(\.[0-9]+){0,3}(-[0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*)?\z", RegexOptions.CultureInvariant);
    // C84 (2)
    static readonly Regex ProjectPath = new(@"\A[A-Za-z0-9_.][A-Za-z0-9_./-]*\.csproj\z", RegexOptions.CultureInvariant);
    static readonly Regex Property = new(@"\$\(([A-Za-z_][A-Za-z0-9_-]*)\)", RegexOptions.CultureInvariant);
    static readonly Regex Above = new(@"\A\s*\$\(\[MSBuild\]::GetPathOfFileAbove\(\s*'Directory\.Build\.props'\s*,\s*'\$\(MSBuildThisFileDirectory\)\.\./?'\s*\)\)\s*\z",
        RegexOptions.CultureInvariant);

    public sealed class Counts
    {
        public readonly SortedDictionary<(string Name, string File), int> N = new(Comparer<(string, string)>.Create((a, b) =>
        {
            int c = string.CompareOrdinal(a.Item1, b.Item1);
            return c != 0 ? c : string.CompareOrdinal(a.Item2, b.Item2);
        }));
        public void Add(string name, string file) => N[(name, file)] = N.TryGetValue((name, file), out var n) ? n + 1 : 1;
    }

    public sealed class Proj
    {
        public string Full, Rel, Sdk;
        // for the oracle (C50): the evaluated properties, and the Compile Remove, Using and
        // FrameworkReference items, each (kind, include, the item element)
        public Dictionary<string, string> Props;
        public readonly List<(string Kind, string Value, XElement Item)> Other = new();
        public readonly SortedDictionary<string, (string Id, string Version)> Packages = new(StringComparer.OrdinalIgnoreCase);
        public readonly List<(string Id, string Version)> Refused = new();
        public readonly SortedSet<string> Direct = new(StringComparer.Ordinal), Imports = new(StringComparer.Ordinal);
    }

    public static int Run(Manifest m)
    {
        var root = m.Path("root").TrimEnd('/');
        var listed = new SortedSet<string>(StringComparer.Ordinal);
        foreach (var p in m.All("project"))
        {
            if (!Path.IsPathFullyQualified(p)) throw new Refusal(2, "a manifest project path that is not absolute");
            listed.Add(Path.GetFullPath(p));
        }
        var (read, counts) = Evaluate(root, listed);
        using var tsv = new Tsv(m.Path("out"));
        tsv.Row("#evaluated", "TargetFramework=" + Framework, "Configuration=" + Configuration);
        foreach (var p in read.Values.OrderBy(p => p.Rel, StringComparer.Ordinal))
        {
            tsv.Row("project", p.Rel, p.Sdk);
            foreach (var (id, v) in p.Packages.Values) tsv.Row("package", p.Rel, id, v);
            foreach (var (id, v) in p.Refused) tsv.Row("refused", p.Rel, id, v);
            foreach (var r in Closure(p, read)) tsv.Row("reference", p.Rel, r);
            foreach (var i in p.Imports) tsv.Row("import", p.Rel, i);
        }
        foreach (var ((name, file), n) in counts.N) tsv.Row("#count", name, file, n.ToString(CultureInfo.InvariantCulture));
        return 0;
    }

    // the listed projects read by the one reader -> (path -> project, counts); a refusal when the
    // root is not a directory, nothing is listed, or nothing was read
    public static (Dictionary<string, Proj> Read, Counts Counts) Evaluate(string root, SortedSet<string> listed)
    {
        if (root.Length == 0 || !Directory.Exists(root)) throw new Refusal(2, "the manifest's root is not a directory");
        if (listed.Count == 0) throw new Refusal(2, "a projects manifest with no project");
        var counts = new Counts();
        var reader = new Reader(root, counts, listed);
        var read = new Dictionary<string, Proj>(StringComparer.Ordinal);
        foreach (var full in listed)
            if (reader.Read(full) is Proj p) read[full] = p;
        // a TSV with no project line would let make-lock report success on zero work (CLAUDE.md)
        if (read.Count == 0)
            throw new Refusal(3, $"none of the {listed.Count} listed projects was read: each was skipped or refused (C40)");
        foreach (var p in read.Values)
            foreach (var d in p.Direct.ToList())
                if (!read.ContainsKey(d)) { p.Direct.Remove(d); counts.Add("reference-skipped", p.Rel); }
        return (read, counts);
    }

    // the in-root ProjectReference closure, transitive and bounded by a visited set (a cycle ends)
    public static IEnumerable<string> Closure(Proj p, Dictionary<string, Proj> read)
    {
        var seen = new HashSet<string>(StringComparer.Ordinal) { p.Full };
        var todo = new Queue<string>(p.Direct);
        var outv = new SortedSet<string>(StringComparer.Ordinal);
        while (todo.Count > 0)
        {
            var d = todo.Dequeue();
            if (!seen.Add(d)) continue;
            outv.Add(read[d].Rel);
            foreach (var n in read[d].Direct) todo.Enqueue(n);
        }
        return outv;
    }

    // corpus text for a line of the TSV: escaped as C44 escapes, at most MaxShown characters
    static string Show(string s)
    {
        s = Tsv.Escape(s ?? "");
        return s.Length <= MaxShown ? s : s[..MaxShown] + "...";
    }

    sealed class Reader
    {
        readonly string root;
        readonly Counts counts;
        readonly SortedSet<string> listed;

        public Reader(string root, Counts counts, SortedSet<string> listed) { this.root = root; this.counts = counts; this.listed = listed; }

        public string Rel(string full) => Path.GetRelativePath(root, full);
        public string Shown(string full) => Show(Rel(full));
        public void Count(string name, string file) => counts.Add(name, Shown(file));

        // each directory's entry names as stored, read once
        readonly Dictionary<string, HashSet<string>> listings = new(StringComparer.Ordinal);

        // whether `name` is an entry of `dir` spelled exactly as stored, compared ordinally: APFS
        // opens `D.props` for `d.props` and an NFD spelling for an NFC name, a case-sensitive
        // volume neither
        bool Listed(string dir, string name)
        {
            if (!listings.TryGetValue(dir, out var names))
            {
                try
                {
                    names = new HashSet<string>(Directory.EnumerateFileSystemEntries(dir).Select(Path.GetFileName),
                                                StringComparer.Ordinal);
                }
                catch (Exception e) when (e is IOException or UnauthorizedAccessException) { names = new(); }
                listings[dir] = names;
            }
            return names.Contains(name);
        }

        // a regular file under the root, each component below the root an entry of its parent
        // spelled exactly as stored, and no link
        public bool Plain(string full)
        {
            if (!full.StartsWith(root + "/", StringComparison.Ordinal)) return false;
            var parts = full[(root.Length + 1)..].Split('/');
            var cur = root;
            for (int i = 0; i < parts.Length; i++)
            {
                if (parts[i].Length == 0 || parts[i] is "." or ".." || !Listed(cur, parts[i])) return false;
                cur += "/" + parts[i];
                FileSystemInfo fi = i == parts.Length - 1 ? new FileInfo(cur) : new DirectoryInfo(cur);
                if (!fi.Exists || fi.LinkTarget != null) return false;
            }
            return true;
        }

        // the first file named exactly Directory.Build.props from dir up to the root, or null: a
        // directory of that name is stepped over, as MSBuild's GetPathOfFileAbove does
        public string AboveFrom(string dir)
        {
            while (dir != null && (dir == root || dir.StartsWith(root + "/", StringComparison.Ordinal)))
            {
                var c = dir + "/Directory.Build.props";
                if (Listed(dir, "Directory.Build.props") && File.Exists(c)) return c;
                if (dir == root) break;
                dir = Path.GetDirectoryName(dir);
            }
            return null;
        }

        static readonly XmlReaderSettings Settings = new()
        {
            DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null, MaxCharactersInDocument = MaxBytes,
            MaxCharactersFromEntities = 0, IgnoreComments = true, IgnoreProcessingInstructions = true,
        };

        // the file's <Project> element, or null (counted)
        public XElement Load(string full)
        {
            try
            {
                if (new FileInfo(full).Length > MaxBytes) { Count("xml-refused", full); return null; }
                using (var fs = File.OpenRead(full))
                using (var r = XmlReader.Create(fs, Settings))
                    while (r.Read())
                        if (r.Depth > MaxDepth) { Count("xml-refused", full); return null; }
                XDocument doc;
                using (var fs = File.OpenRead(full))
                using (var r = XmlReader.Create(fs, Settings))
                    doc = XDocument.Load(r);
                if (doc.Root == null || doc.Root.Name.LocalName != "Project" || !Ours(doc.Root)) { Count("xml-refused", full); return null; }
                return doc.Root;
            }
            catch (XmlException e)
            {
                Count(e.Message.Contains("DTD", StringComparison.Ordinal) ? "dtd-refused" : "xml-refused", full);
                return null;
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                Count("xml-refused", full);
                return null;
            }
        }

        public Proj Read(string full)
        {
            var rel = Rel(full);
            if (!ProjectPath.IsMatch(rel) || !Plain(full)) { Count("project-skipped", full); return null; }
            var x = Load(full);
            if (x == null) return null;
            var sdk = ((string)x.Attribute("Sdk"))?.Trim();
            if (sdk == null || !Sdks.Contains(sdk)) { Count("project-skipped", full); return null; }
            var p = new Proj { Full = full, Rel = rel, Sdk = sdk };
            var e = new Eval(this, full);
            if (AboveFrom(Path.GetDirectoryName(full)) is string props) e.Import(props, full);
            e.Walk(x, full);
            e.Items(p, listed);
            foreach (var i in e.Imports) p.Imports.Add(i);
            p.Props = e.Props;
            return p;
        }
    }

    static bool Ours(XElement e) => e.Name.NamespaceName is "" or MsbuildNs;

    sealed class Eval
    {
        readonly Reader r;
        readonly string project;
        readonly Dictionary<string, string> props = new(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, string> Props => props;
        readonly List<(string File, XElement Item)> items = new();
        readonly List<string> stack = new();
        readonly HashSet<string> read = new(StringComparer.Ordinal);    // every file read for this project
        public readonly SortedSet<string> Imports = new(StringComparer.Ordinal);

        public Eval(Reader r, string project) { this.r = r; this.project = project; }

        // a file already read for this project (a diamond, the same import twice; MSBuild's MSB4011),
        // a cycle, an import past MaxImports deep or a file that is not plain is `import-skipped`:
        // each file is read at most once per project, so the reads are bounded by the root's files
        public void Import(string target, string from)
        {
            if (stack.Count >= MaxImports || read.Contains(target) || target == project || !r.Plain(target))
            {
                r.Count("import-skipped", from);
                return;
            }
            read.Add(target);
            var x = r.Load(target);
            if (x == null) return;
            Imports.Add(r.Shown(target));
            stack.Add(target);
            Walk(x, target);
            stack.RemoveAt(stack.Count - 1);
        }

        public void Walk(XElement container, string file)
        {
            foreach (var e in container.Elements())
            {
                if (!Ours(e)) continue;
                switch (e.Name.LocalName)
                {
                    case "PropertyGroup":
                        if (Cond(e, file))
                            foreach (var p in e.Elements())
                                if (Ours(p) && Cond(p, file)) Set(p, file);
                        break;
                    case "ItemGroup":
                        if (Cond(e, file))
                            foreach (var i in e.Elements())
                                if (Ours(i) && Cond(i, file)) items.Add((file, i));
                        break;
                    case "Import":
                        if (Cond(e, file)) ImportElement(e, file);
                        break;
                    case "ImportGroup":
                        if (Cond(e, file))
                            foreach (var i in e.Elements())
                                if (Ours(i) && i.Name.LocalName == "Import" && Cond(i, file)) ImportElement(i, file);
                        break;
                    case "Choose":
                        Choose(e, file);
                        break;
                }
            }
        }

        void Choose(XElement e, string file)
        {
            foreach (var w in e.Elements())
            {
                if (!Ours(w)) continue;
                if (w.Name.LocalName == "When")
                {
                    var c = (string)w.Attribute("Condition");
                    bool? v = c == null ? false : Condition.Eval(c);
                    if (v == null) { r.Count("unevaluated-condition", file); return; }
                    if (v.Value) { Walk(w, file); return; }
                }
                else if (w.Name.LocalName == "Otherwise") { Walk(w, file); return; }
            }
        }

        void ImportElement(XElement e, string file)
        {
            var raw = (string)e.Attribute("Project") ?? "";
            var dir = Path.GetDirectoryName(file);
            if (e.Attribute("Sdk") == null && Above.IsMatch(raw) && Path.GetFileName(file) == "Directory.Build.props")
            {
                // the next one up, from the parent of this file's directory; none above the root
                if (r.AboveFrom(Path.GetDirectoryName(dir)) is string next) Import(next, file);
                return;
            }
            var rel = raw.Trim().Replace('\\', '/');
            if (e.Attribute("Sdk") != null || rel.Length == 0 || rel.IndexOfAny(new[] { '$', '@', '%', '*', '?', ';' }) >= 0
                || rel.StartsWith('/'))
            {
                r.Count("import-skipped", file);
                return;
            }
            Import(Path.GetFullPath(Path.Combine(dir, rel)), file);
        }

        bool Cond(XElement e, string file)
        {
            var c = (string)e.Attribute("Condition");
            if (c == null) return true;
            var v = Condition.Eval(c);
            if (v == null) { r.Count("unevaluated-condition", file); return false; }
            return v.Value;
        }

        static bool Global(string name) =>
            name.Equals("TargetFramework", StringComparison.OrdinalIgnoreCase) || name.Equals("Configuration", StringComparison.OrdinalIgnoreCase);

        void Set(XElement p, string file)
        {
            var name = p.Name.LocalName;
            if (Global(name)) return;
            if (p.HasElements) { r.Count("unevaluated-property", file); return; }
            if (Expand(p.Value, file) is string v) props[name] = v;
        }

        string Lookup(string name) =>
            name.Equals("TargetFramework", StringComparison.OrdinalIgnoreCase) ? Framework
            : name.Equals("Configuration", StringComparison.OrdinalIgnoreCase) ? Configuration
            : props.TryGetValue(name, out var v) ? v : "";

        // `$(Name)` expanded, or null (counted): a property function or item, or over MaxValue
        string Expand(string raw, string file)
        {
            if (raw.Contains("$([", StringComparison.Ordinal) || raw.Contains("@(", StringComparison.Ordinal)
                || raw.Contains("%(", StringComparison.Ordinal) || raw.Length > MaxValue)
            {
                r.Count("unevaluated-property", file);
                return null;
            }
            var b = new StringBuilder();
            int at = 0;
            foreach (Match mm in Property.Matches(raw))
            {
                b.Append(raw, at, mm.Index - at).Append(Lookup(mm.Groups[1].Value));
                at = mm.Index + mm.Length;
                if (b.Length > MaxValue) break;
            }
            if (b.Length <= MaxValue) b.Append(raw, at, raw.Length - at);
            var s = b.ToString();
            if (s.Length > MaxValue || s.Contains("$(", StringComparison.Ordinal))
            {
                r.Count("unevaluated-property", file);
                return null;
            }
            return s;
        }

        public void Items(Proj p, SortedSet<string> listed)
        {
            foreach (var (file, i) in items)
            {
                if (i.Name.LocalName == "PackageReference") Package(p, file, i);
                else if (i.Name.LocalName == "ProjectReference") Reference(p, file, i, listed);
                else if (i.Name.LocalName is "Compile" or "Using" or "FrameworkReference")
                {
                    // the oracle's items (C50): a literal Compile Remove glob, a Using, a FrameworkReference
                    var attr = i.Name.LocalName == "Compile" ? "Remove" : (string)i.Attribute("Include") != null ? "Include" : "Remove";
                    var raw = (string)i.Attribute(attr);
                    if (raw == null) continue;
                    var v = Expand(raw, file);
                    if (v != null) p.Other.Add((i.Name.LocalName + "." + attr, v, i));
                }
            }
        }

        void Package(Proj p, string file, XElement i)
        {
            var inc = (string)i.Attribute("Include");
            if (inc == null) { r.Count("package-skipped", file); return; }
            var raw = (string)i.Attribute("Version")
                ?? i.Elements().FirstOrDefault(c => Ours(c) && c.Name.LocalName == "Version" && Cond(c, file))?.Value;
            var id = Expand(inc, file)?.Trim();
            var version = raw == null ? null : Expand(raw, file)?.Trim();
            if (id == null || version == null || !Id.IsMatch(id) || !Version.IsMatch(version))
            {
                p.Refused.Add((Show(id ?? inc), Show(version ?? raw)));
                return;
            }
            p.Packages[id] = (id, version);
        }

        void Reference(Proj p, string file, XElement i, SortedSet<string> listed)
        {
            var inc = (string)i.Attribute("Include");
            var v = inc == null ? null : Expand(inc, file);
            if (v == null) { r.Count("reference-skipped", file); return; }
            foreach (var part in v.Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                var rel = part.Replace('\\', '/');
                if (rel.StartsWith('/') || rel.IndexOfAny(new[] { '*', '?' }) >= 0) { r.Count("reference-skipped", file); continue; }
                var target = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(project), rel));
                if (!listed.Contains(target) || !r.Plain(target)) { r.Count("reference-skipped", file); continue; }
                p.Direct.Add(target);
            }
        }
    }

    // C40's closed Condition grammar -> its value, or null when the text is outside it
    static class Condition
    {
        public static bool? Eval(string text)
        {
            var toks = new List<string>();      // a quoted operand as `'…`, else the operator or word
            int i = 0;
            while (i < text.Length)
            {
                char c = text[i];
                if (c is ' ' or '\t' or '\r' or '\n') { i++; continue; }
                if (c == '\'')
                {
                    int end = text.IndexOf('\'', i + 1);
                    if (end < 0) return null;
                    toks.Add(text.Substring(i, end - i));
                    i = end + 1;
                }
                else if ((c == '=' || c == '!') && i + 1 < text.Length && text[i + 1] == '=') { toks.Add(text.Substring(i, 2)); i += 2; }
                else if (char.IsAsciiLetter(c))
                {
                    int s = i;
                    while (i < text.Length && char.IsAsciiLetter(text[i])) i++;
                    var w = text[s..i].ToLowerInvariant();
                    if (w is not ("and" or "or")) return null;
                    toks.Add(w);
                }
                else return null;
            }
            if (toks.Count == 0) return true;
            bool any = false, all = true;
            for (int k = 0; ; k += 4)
            {
                if (k + 3 > toks.Count) return null;
                var a = Operand(toks[k]);
                var b = Operand(toks[k + 2]);
                if (a == null || b == null || toks[k + 1] is not ("==" or "!=")) return null;
                bool eq = string.Equals(a, b, StringComparison.OrdinalIgnoreCase);
                all &= toks[k + 1] == "==" ? eq : !eq;
                if (k + 3 == toks.Count) { any |= all; return any; }
                if (toks[k + 3] == "or") { any |= all; all = true; }
                else if (toks[k + 3] != "and") return null;
            }
        }

        static string Operand(string tok)
        {
            if (!tok.StartsWith('\'')) return null;
            var s = tok[1..];
            if (s.IndexOfAny(new[] { '$', '@', '%' }) < 0) return s;
            if (s.Equals("$(TargetFramework)", StringComparison.OrdinalIgnoreCase)) return Framework;
            if (s.Equals("$(Configuration)", StringComparison.OrdinalIgnoreCase)) return Configuration;
            return null;
        }
    }
}

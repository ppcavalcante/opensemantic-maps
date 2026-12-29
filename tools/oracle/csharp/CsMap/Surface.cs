// The surface mode (csharp-map 03 `CsMap/` `surface` mode; C15, C26, C53, C63, C76): one
// release's reference packs, read through Roslyn as metadata, to one TSV row per item:
// `<id>\t<kind>\t<namespace>\t<assembly>\t<detail>`.
//
// Manifest keys: `out`; one `framework-list` per pack (its `data/FrameworkList.xml`); one `ref`
// per reference DLL (`<pack>/ref/<release>/<name>.dll`); `syntaxkind` per C76 construct kind.
//
// An item is a visible type (public, or a nested protected or protected-internal one) of a
// named namespace, or a member of one: a method (ordinary, operator, conversion, a delegate's
// Invoke), property (an indexer by its metadata name), field or event that is public,
// protected or protected internal. Not items (C53, C63): constructors and static constructors
// (construction is the type's id), finalizers, accessors, explicit implementations, private,
// internal and private protected members, compiler-generated names (holding `<` or `>`), and a
// field whose IFieldSymbol.IsConst is true (a const field, an enum member, a decimal constant).
// Overloads collapse to one id. Detail keys: bases=, returns=, type= (surface ids of the named
// types only), extension[=<receiver>], static or static-mixed, protected.
//
// Exit 3: a FrameworkList whose managed files differ from the pack's ref DLLs; an id read
// twice with two kinds; a SyntaxKind name the pinned Roslyn lacks; a pack DLL Roslyn cannot read.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

namespace CsMap;

static class Surface
{
    sealed class Row
    {
        public string Kind;
        public readonly SortedSet<string> Ns = new(StringComparer.Ordinal), Asm = new(StringComparer.Ordinal),
            Bases = new(StringComparer.Ordinal), Returns = new(StringComparer.Ordinal), Type = new(StringComparer.Ordinal);
        public SortedSet<string> Ext;
        public int Static;          // 1 static, 2 instance, 3 both
        public bool Protected;
    }

    public static int Run(Manifest m)
    {
        var refs = m.All("ref").ToList();
        var lists = m.All("framework-list").ToList();
        if (refs.Count == 0 || lists.Count == 0) throw new Refusal(2, "a surface manifest with no ref or no framework-list");
        foreach (var p in refs.Concat(lists))
            if (!Path.IsPathFullyQualified(p)) throw new Refusal(2, "a manifest path that is not absolute");
        foreach (var k in m.All("syntaxkind"))
            if (!Enum.TryParse<SyntaxKind>(k, false, out _) || int.TryParse(k, out _))
                throw new Refusal(3, "SyntaxKind " + k + " is not in the pinned Roslyn (C76)");
        CheckFrameworkLists(lists, refs);

        var mrefs = refs.Select(p => (MetadataReference)MetadataReference.CreateFromFile(p)).ToList();
        var comp = CSharpCompilation.Create("surface", references: mrefs,
            options: new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary, metadataImportOptions: MetadataImportOptions.Public));
        var rows = new SortedDictionary<string, Row>(StringComparer.Ordinal);
        var counts = new SortedDictionary<string, int>(StringComparer.Ordinal);
        void Count(string k) => counts[k] = counts.TryGetValue(k, out var n) ? n + 1 : 1;

        for (int i = 0; i < mrefs.Count; i++)
        {
            if (comp.GetAssemblyOrModuleSymbol(mrefs[i]) is not IAssemblySymbol asm)
                throw new Refusal(3, "Roslyn cannot read " + Path.GetFileName(refs[i]));
            var an = asm.Identity.Name;
            foreach (var t in Types(asm.GlobalNamespace))
            {
                if (!Visible(t, out var tprot)) { Count("type-not-visible"); continue; }
                var outer = Outer(t);
                if (outer.ContainingNamespace.IsGlobalNamespace) { Count("global-namespace-type"); continue; }
                var ns = outer.ContainingNamespace.ToDisplayString();
                var tid = TypeId(t);
                Add(rows, tid, Kind(t), ns, an, Bases(t), null, null, null, tprot, null);
                foreach (var mem in t.GetMembers())
                {
                    if (mem is INamedTypeSymbol) continue;
                    var acc = mem.DeclaredAccessibility;
                    if (acc is not (Accessibility.Public or Accessibility.Protected or Accessibility.ProtectedOrInternal))
                    { Count("not-visible-" + acc); continue; }
                    bool prot = tprot || acc != Accessibility.Public;
                    var name = mem.MetadataName;
                    if (name.Contains('<') || name.Contains('>')) { Count("compiler-generated"); continue; }
                    var id = tid + "." + name;
                    switch (mem)
                    {
                        case IMethodSymbol ms:
                            if (ms.MethodKind is MethodKind.Constructor or MethodKind.StaticConstructor) { Count("constructor"); continue; }
                            if (ms.MethodKind is MethodKind.Destructor) { Count("finalizer"); continue; }
                            if (ms.MethodKind is MethodKind.PropertyGet or MethodKind.PropertySet or MethodKind.EventAdd
                                or MethodKind.EventRemove or MethodKind.EventRaise) { Count("accessor"); continue; }
                            if (ms.MethodKind is MethodKind.ExplicitInterfaceImplementation) { Count("explicit"); continue; }
                            if (ms.MethodKind is not (MethodKind.Ordinary or MethodKind.UserDefinedOperator
                                or MethodKind.Conversion or MethodKind.DelegateInvoke)) { Count("method-kind-" + ms.MethodKind); continue; }
                            Add(rows, id, "method", ns, an, null, Id(ms.ReturnType), null, ms.IsStatic, prot,
                                ms.IsExtensionMethod ? (Id(ms.Parameters[0].Type) ?? "") : null);
                            break;
                        case IPropertySymbol ps:
                            if (!ps.ExplicitInterfaceImplementations.IsEmpty) { Count("explicit"); continue; }
                            Add(rows, id, "property", ns, an, null, null, Id(ps.Type), ps.IsStatic, prot, null);
                            break;
                        case IFieldSymbol fs:
                            if (Fixed(fs)) { Count("const"); continue; }
                            if (fs.AssociatedSymbol != null) { Count("backing-field"); continue; }
                            Add(rows, id, "field", ns, an, null, null, Id(fs.Type), fs.IsStatic, prot, null);
                            break;
                        case IEventSymbol es:
                            if (!es.ExplicitInterfaceImplementations.IsEmpty) { Count("explicit"); continue; }
                            Add(rows, id, "event", ns, an, null, null, Id(es.Type), es.IsStatic, prot, null);
                            break;
                        default:
                            Count("other-" + mem.Kind);
                            break;
                    }
                }
            }
        }

        using (var w = new Tsv(m.Path("out")))
            foreach (var (id, r) in rows)
            {
                var d = new List<string>();
                // bases= names only ids of this release's items (a base outside the packs is dropped)
                var bases = r.Bases.Where(rows.ContainsKey).ToList();
                if (bases.Count > 0) d.Add("bases=" + string.Join(",", bases));
                if (r.Returns.Count > 0) d.Add("returns=" + string.Join(",", r.Returns));
                if (r.Type.Count > 0) d.Add("type=" + string.Join(",", r.Type));
                if (r.Ext != null) d.Add(r.Ext.Count > 0 ? "extension=" + string.Join(",", r.Ext) : "extension");
                if (r.Static == 3) d.Add("static-mixed"); else if (r.Static == 1) d.Add("static");
                if (r.Protected) d.Add("protected");
                w.Row(id, r.Kind, string.Join(",", r.Ns), string.Join(",", r.Asm), d.Count > 0 ? string.Join(";", d) : "-");
            }
        foreach (var (k, v) in counts) Program.Log($"count {k} {v}");
        Program.Log($"rows {rows.Count}");
        return 0;
    }

    // each pack's FrameworkList.xml lists, as Type="Managed", exactly the pack's ref DLLs
    static void CheckFrameworkLists(List<string> lists, List<string> refs)
    {
        foreach (var list in lists)
        {
            var pack = Path.GetDirectoryName(Path.GetDirectoryName(list)) + "/";
            var have = refs.Where(r => r.StartsWith(pack + "ref/", StringComparison.Ordinal))
                .Select(Path.GetFileName).ToHashSet(StringComparer.Ordinal);
            var listed = new HashSet<string>(StringComparer.Ordinal);
            var settings = new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null };
            try
            {
                using var x = XmlReader.Create(list, settings);
                while (x.Read())
                    if (x.NodeType == XmlNodeType.Element && x.Name == "File" && x.GetAttribute("Type") == "Managed")
                        listed.Add(Path.GetFileName(x.GetAttribute("Path") ?? ""));
            }
            catch (XmlException) { throw new Refusal(3, "a FrameworkList.xml that is not XML or holds a DTD"); }
            if (!listed.SetEquals(have))
                throw new Refusal(3, $"a FrameworkList.xml lists {listed.Count} managed files, the pack holds {have.Count} other ref DLLs");
        }
    }

    static void Add(SortedDictionary<string, Row> rows, string id, string kind, string ns, string asm,
        IEnumerable<string> bases, string ret, string type, bool? isStatic, bool prot, string ext)
    {
        if (!rows.TryGetValue(id, out var r)) rows[id] = r = new Row { Kind = kind };
        else if (r.Kind != kind) throw new Refusal(3, $"{id} read twice, as {r.Kind} and {kind}");
        r.Ns.Add(ns); r.Asm.Add(asm);
        if (bases != null) foreach (var b in bases) r.Bases.Add(b);
        if (ret != null) r.Returns.Add(ret);
        if (type != null) r.Type.Add(type);
        if (isStatic is bool s) r.Static |= s ? 1 : 2;
        r.Protected |= prot;
        if (ext != null) { r.Ext ??= new(StringComparer.Ordinal); if (ext != "") r.Ext.Add(ext); }
    }

    static IEnumerable<INamedTypeSymbol> Types(INamespaceSymbol ns)
    {
        foreach (var t in ns.GetTypeMembers()) foreach (var x in Nested(t)) yield return x;
        foreach (var n in ns.GetNamespaceMembers()) foreach (var x in Types(n)) yield return x;
    }

    static IEnumerable<INamedTypeSymbol> Nested(INamedTypeSymbol t)
    {
        yield return t;
        foreach (var n in t.GetTypeMembers()) foreach (var x in Nested(n)) yield return x;
    }

    // C63's one predicate of a fixed value, for the surface and the oracle alike: a const field,
    // an enum member or a decimal constant (the compiler inlines its value)
    public static bool Fixed(IFieldSymbol f) => f.IsConst;

    public static INamedTypeSymbol Outer(INamedTypeSymbol t)
    {
        while (t.ContainingType != null) t = t.ContainingType;
        return t;
    }

    // public, or nested protected / protected internal (then its members are protected too)
    public static bool Visible(INamedTypeSymbol t, out bool prot)
    {
        prot = false;
        for (var x = t; x != null; x = x.ContainingType)
        {
            var a = x.DeclaredAccessibility;
            if (a == Accessibility.Public) continue;
            if (x.ContainingType != null && a is Accessibility.Protected or Accessibility.ProtectedOrInternal) { prot = true; continue; }
            return false;
        }
        return !t.MetadataName.Contains('<') && !t.MetadataName.Contains('>');
    }

    public static string TypeId(INamedTypeSymbol t)
    {
        var parts = new List<string>();
        for (var x = t; x != null; x = x.ContainingType) parts.Insert(0, x.MetadataName);
        return Outer(t).ContainingNamespace.ToDisplayString() + "." + string.Join(".", parts);
    }

    // a named type's id (its original definition), or null: void, a type parameter, an array,
    // a pointer, an unresolved or a global-namespace type
    static string Id(ITypeSymbol t)
    {
        if (t is not INamedTypeSymbol n || n.TypeKind == TypeKind.Error || n.SpecialType == SpecialType.System_Void) return null;
        var o = n.OriginalDefinition;
        if (Outer(o).ContainingNamespace.IsGlobalNamespace || !Visible(o, out _)) return null;
        return TypeId(o);
    }

    static IEnumerable<string> Bases(INamedTypeSymbol t)
    {
        if (t.BaseType != null && t.BaseType.SpecialType != SpecialType.System_Object)
            if (Id(t.BaseType) is string b) yield return b;
        foreach (var i in t.Interfaces)
            if (Id(i) is string b) yield return b;
    }

    static string Kind(INamedTypeSymbol t)
    {
        switch (t.TypeKind)
        {
            case TypeKind.Struct: return "struct";
            case TypeKind.Interface: return "interface";
            case TypeKind.Enum: return "enum";
            case TypeKind.Delegate: return "delegate";
            case TypeKind.Class:
                for (var b = t.BaseType; b != null; b = b.BaseType)
                    if (b.ContainingNamespace?.ToDisplayString() == "System" && b.MetadataName == "Attribute") return "attribute";
                return "class";
            default: throw new Refusal(3, $"{TypeId(t)}: type kind {t.TypeKind} has no surface kind");
        }
    }
}

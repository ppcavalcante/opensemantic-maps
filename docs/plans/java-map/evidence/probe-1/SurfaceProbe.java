// Java API surface probe (java-map Gate 2, C3/C10 measurement).
//
// Usage: java --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED SurfaceProbe.java <release> <out.tsv> [--modules-only]
//
// Runs javac (JavacTask) with --release <N> on a trivial source, never generates
// class files (analyze() only), and walks the platform API javac exposes for N
// from ct.sym. For N >= 9 every system module is added (--add-modules ALL-SYSTEM)
// so modules outside the default root set are seen too; a second task without
// --add-modules records which modules an unnamed-module program resolves by default.
// For N = 8 there are no modules: packages are listed from ct.sym entries for release 8
// and resolved through javac --release 8 (module column = "8:<ct.sym group>").
//
// --modules-only (N >= 9): write M, R and P rows only, no member walk.
//
// Output TSV, one row per record:
//   M  module  resolvedByDefault(Y/N: in the module graph of an unnamed-module compile without --add-modules)  moduleForRemoval(Y/N)
//   R  module  requiredModule  transitive(Y/N)
//   P  module  package  export(U = unqualified, Q:<targets> = qualified only, N = not exported)
//   T  module  package  binaryName  kind  access  forRemoval(Y/N)  preview(Y/N)  directSupertypes(binary names, comma-separated)
//   D  module  package  binaryName#method  forRemoval(any overload Y/N)  overloads  preview(Y/N)
//   F  module  package  binaryName.field  constant(Y/N)  kind(FIELD/ENUM_CONSTANT)  static final flags  forRemoval  preview
// C5: overloads collapsed per (type, method name). Constructors are not listed
// (C6: calling a constructor counts as using the class). Only public/protected
// types reachable through public/protected enclosing types are walked.
import javax.lang.model.element.*;
import javax.lang.model.util.Elements;
import javax.tools.*;
import com.sun.source.util.JavacTask;
import java.io.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class SurfaceProbe {
    static Elements els;
    static boolean modulesOnly;
    static PrintWriter out;
    static long types, methodNames, fieldsConst, fieldsNonConst, enumConsts, completionFailures;
    static long typesForRemoval, methodsForRemoval, fieldsForRemoval, previewItems;

    static JavacTask task(String release, List<String> extra) {
        JavaCompiler c = ToolProvider.getSystemJavaCompiler();
        JavaFileObject src = new SimpleJavaFileObject(URI.create("string:///P.java"), JavaFileObject.Kind.SOURCE) {
            @Override public CharSequence getCharContent(boolean b) { return "class P {}"; }
        };
        List<String> opts = new ArrayList<>(List.of("--release", release, "-proc:none", "-Xlint:-options", "-nowarn"));
        opts.addAll(extra);
        StringWriter diag = new StringWriter();
        JavacTask t = (JavacTask) c.getTask(diag, null, null, opts, null, List.of(src));
        try { t.analyze(); } catch (IOException e) { throw new UncheckedIOException(e); }
        return t;
    }

    public static void main(String[] a) throws Exception {
        String rel = a[0];
        modulesOnly = a.length > 2 && a[2].equals("--modules-only");
        int n = Integer.parseInt(rel);
        out = new PrintWriter(new BufferedWriter(new OutputStreamWriter(new FileOutputStream(a[1]), StandardCharsets.UTF_8)));
        if (n == 8) {
            JavacTask t = task(rel, List.of());
            els = t.getElements();
            // Release 8 has no module graph: take the package list from ct.sym itself,
            // every *.sig entry under a release directory whose code contains '8'
            // (ct.sym groups release-8 data by the module the package later went to).
            SortedMap<String, String> pkgs = new TreeMap<>();
            Path ct = Path.of(System.getProperty("java.home"), "lib", "ct.sym");
            try (FileSystem zfs = FileSystems.newFileSystem(ct)) {
                for (Path root : zfs.getRootDirectories())
                    try (var st = Files.walk(root)) {
                        st.filter(x -> x.toString().endsWith(".sig")).forEach(x -> {
                            // /<releases>/<module>/<pkg path>/<Class>.sig
                            if (x.getNameCount() < 4) return;
                            if (x.getName(0).toString().indexOf('8') < 0) return;
                            String mod = x.getName(1).toString();
                            String pkg = x.subpath(2, x.getNameCount() - 1).toString().replace('/', '.');
                            pkgs.put(pkg, mod);
                        });
                    }
            }
            for (var en : pkgs.entrySet()) {
                String p = en.getKey(), ctMod = "8:" + en.getValue(); // module column = ct.sym grouping, not a module
                PackageElement pe = els.getPackageElement(p);
                if (pe == null) { out.println("P\t" + ctMod + "\t" + p + "\tMISSING"); continue; }
                out.println("P\t" + ctMod + "\t" + p + "\tU");
                walkPackage(ctMod, pe);
            }
        } else {
            JavacTask def = task(rel, List.of());
            Set<String> defaultRoots = new TreeSet<>();
            for (ModuleElement m : def.getElements().getAllModuleElements()) defaultRoots.add(m.getQualifiedName().toString());
            JavacTask t = task(rel, List.of("--add-modules", "ALL-SYSTEM"));
            els = t.getElements();
            List<ModuleElement> mods = new ArrayList<>(els.getAllModuleElements());
            mods.sort(Comparator.comparing(m -> m.getQualifiedName().toString()));
            for (ModuleElement m : mods) {
                String mn = m.getQualifiedName().toString();
                if (mn.isEmpty()) continue; // unnamed
                out.println("M\t" + mn + "\t" + (defaultRoots.contains(mn) ? "Y" : "N") + "\t" + (forRemoval(m) ? "Y" : "N"));
                Map<String, String> exp = new TreeMap<>();
                for (ModuleElement.Directive d : m.getDirectives()) {
                    if (d instanceof ModuleElement.RequiresDirective r) {
                        out.println("R\t" + mn + "\t" + r.getDependency().getQualifiedName() + "\t" + (r.isTransitive() ? "Y" : "N"));
                    } else if (d instanceof ModuleElement.ExportsDirective e) {
                        String pn = e.getPackage().getQualifiedName().toString();
                        if (e.getTargetModules() == null) exp.put(pn, "U");
                        else {
                            StringJoiner sj = new StringJoiner(",");
                            for (ModuleElement tm : e.getTargetModules()) sj.add(tm.getQualifiedName());
                            exp.merge(pn, "Q:" + sj, (x, y) -> x.equals("U") ? x : x + "," + y.substring(2));
                        }
                    }
                }
                List<PackageElement> pkgs = new ArrayList<>();
                for (Element e : m.getEnclosedElements()) if (e instanceof PackageElement p) pkgs.add(p);
                pkgs.sort(Comparator.comparing(p -> p.getQualifiedName().toString()));
                for (PackageElement p : pkgs) {
                    String pn = p.getQualifiedName().toString();
                    String ex = exp.getOrDefault(pn, "N");
                    out.println("P\t" + mn + "\t" + pn + "\t" + ex);
                    if (!modulesOnly) walkPackage(mn, p);
                }
            }
        }
        out.close();
        System.err.printf("release=%s types=%d methodNames=%d fieldsNonConst=%d fieldsConst=%d enumConsts=%d " +
                "forRemoval(types=%d methods=%d fields=%d) preview=%d completionFailures=%d%n",
                rel, types, methodNames, fieldsNonConst, fieldsConst, enumConsts,
                typesForRemoval, methodsForRemoval, fieldsForRemoval, previewItems, completionFailures);
    }

    // @Deprecated(forRemoval=true): read javac's DEPRECATED_REMOVAL flag (the
    // annotation proxy throws on release-8 data, whose @Deprecated has no forRemoval).
    static boolean forRemoval(Element e) {
        return (((com.sun.tools.javac.code.Symbol) e).flags() & com.sun.tools.javac.code.Flags.DEPRECATED_REMOVAL) != 0;
    }

    // Preview APIs: javac turns @jdk.internal.javac.PreviewFeature into the PREVIEW_API
    // symbol flag and keeps no annotation mirror, so read the flag (needs
    // --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED).
    static boolean preview(Element e) {
        return (((com.sun.tools.javac.code.Symbol) e).flags() & com.sun.tools.javac.code.Flags.PREVIEW_API) != 0;
    }

    static String access(Element e) {
        Set<Modifier> m = e.getModifiers();
        return m.contains(Modifier.PUBLIC) ? "public" : m.contains(Modifier.PROTECTED) ? "protected" : null;
    }

    static void walkPackage(String mn, PackageElement p) {
        List<? extends Element> enc;
        try { enc = p.getEnclosedElements(); } catch (RuntimeException ex) { completionFailures++; return; }
        for (Element e : enc) if (e instanceof TypeElement te) walkType(mn, p.getQualifiedName().toString(), te);
    }

    static void walkType(String mn, String pn, TypeElement t) {
        String acc;
        List<? extends Element> members;
        try { acc = access(t); if (acc == null) return; members = t.getEnclosedElements(); }
        catch (RuntimeException ex) { completionFailures++; return; }
        String bn = els.getBinaryName(t).toString();
        boolean tfr = forRemoval(t), tpv = preview(t);
        types++; if (tfr) typesForRemoval++; if (tpv) previewItems++;
        StringJoiner sup = new StringJoiner(",");
        List<javax.lang.model.type.TypeMirror> sts = new ArrayList<>();
        sts.add(t.getSuperclass()); sts.addAll(t.getInterfaces());
        for (var tm : sts)
            if (tm instanceof javax.lang.model.type.DeclaredType dt) sup.add(els.getBinaryName((TypeElement) dt.asElement()));
        out.println("T\t" + mn + "\t" + pn + "\t" + bn + "\t" + t.getKind() + "\t" + acc + "\t" + (tfr ? "Y" : "N") + "\t" + (tpv ? "Y" : "N") + "\t" + sup);
        Map<String, int[]> meth = new TreeMap<>(); // name -> {overloads, anyForRemoval, anyPreview}
        for (Element e : members) {
            if (access(e) == null) continue;
            switch (e.getKind()) {
                case METHOD -> {
                    int[] v = meth.computeIfAbsent(e.getSimpleName().toString(), k -> new int[3]);
                    v[0]++; if (forRemoval(e)) v[1] = 1; if (preview(e)) v[2] = 1;
                }
                case FIELD, ENUM_CONSTANT -> {
                    VariableElement ve = (VariableElement) e;
                    Set<Modifier> m = ve.getModifiers();
                    boolean sf = m.contains(Modifier.STATIC) && m.contains(Modifier.FINAL);
                    boolean isConst = sf && ve.getConstantValue() != null;
                    boolean fr = forRemoval(e), pv = preview(e);
                    if (e.getKind() == ElementKind.ENUM_CONSTANT) enumConsts++;
                    else if (isConst) fieldsConst++; else fieldsNonConst++;
                    if (fr) fieldsForRemoval++; if (pv) previewItems++;
                    out.println("F\t" + mn + "\t" + pn + "\t" + bn + "." + e.getSimpleName() + "\t" + (isConst ? "Y" : "N") + "\t"
                            + e.getKind() + "\t" + (sf ? "SF" : "-") + "\t" + (fr ? "Y" : "N") + "\t" + (pv ? "Y" : "N"));
                }
                case CLASS, INTERFACE, ENUM, RECORD, ANNOTATION_TYPE -> walkType(mn, pn, (TypeElement) e);
                default -> {}
            }
        }
        for (var en : meth.entrySet()) {
            methodNames++; if (en.getValue()[1] == 1) methodsForRemoval++; if (en.getValue()[2] == 1) previewItems++;
            out.println("D\t" + mn + "\t" + pn + "\t" + bn + "#" + en.getKey() + "\t" + (en.getValue()[1] == 1 ? "Y" : "N") + "\t"
                    + en.getValue()[0] + "\t" + (en.getValue()[2] == 1 ? "Y" : "N"));
        }
    }
}

// The Java-side resolver of the java-map plan (03-program-design.md, C10, C34).
//
//   java --class-path <empty dir> --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED \
//        tools/oracle/java/JavaMap.java surface --release N        (8 <= N <= 27)
//
// surface mode lists the public and protected API that javac exposes for release
// N from the running JDK's ct.sym. stdout, written only after the whole walk:
//   #fingerprint <vendor> <runtime version> <sha256 lib/ct.sym> <sha256 lib/modules>
//   #package     <package> <module or ->
//   <id> <kind> <package> <module or -> <detail>          (tab-separated, sorted by id)
//
//   ... JavaMap.java oracle --root DIR --files LIST --classpath CP --jars DIR \
//        --surface FILE --spans OUT --shapes OUT
//   ... JavaMap.java oracle --print-options --classpath CP
//
// oracle mode resolves every JDK use in the listed corpus files with javac
// (03-program-design "oracle mode"): stdout is the 4-column oracle contract
// (<id> <form> <file> <line>; #file; #count <category>; one #jdk line), the
// spans (C51) and shapes (C40) files are renamed into place only on success.
// Exit 4 when the JDK is not the --surface's, 2 on a refused --files line, 1 on a
// refused classpath entry. --print-options prints the fixed javac option list.
//
// Exit 1 on any failure, with one `JavaMap: <exception class> at <position>`
// line (or a fixed refusal line) on stderr and nothing on stdout. Exit 3, before any work, while one of
// ENV_REFUSED is set (C16): a detective check only, since the JVM and the
// launcher have acted on them before main; the guard is the caller's allowlist
// environment and empty --class-path (C41).
import com.sun.source.tree.*;
import com.sun.source.util.*;
import java.io.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import javax.lang.model.element.*;
import javax.lang.model.type.*;
import javax.lang.model.util.*;
import javax.tools.*;

public class JavaMap {
    static final List<String> ENV_REFUSED = List.of(
            "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH", "JDK_JAVAC_OPTIONS");

    public static void main(String[] args) {
        for (String v : ENV_REFUSED)
            if (System.getenv(v) != null) {
                System.err.println("JavaMap: " + v + " is set");
                System.exit(3);
            }
        Oracle oracle = null;
        try {
            String out;
            if (args.length > 0 && args[0].equals("oracle")) {
                oracle = new Oracle(Arrays.copyOfRange(args, 1, args.length));
                out = oracle.run();
            } else {
                out = run(args);
            }
            PrintStream ps = new PrintStream(new FileOutputStream(FileDescriptor.out), false, StandardCharsets.UTF_8);
            ps.print(out);
            ps.flush();
            if (ps.checkError()) throw new IOException();
            if (oracle != null) oracle.commitSideFiles();       // C48: only once stdout is complete
            System.exit(0);
        } catch (Refused r) {                     // a refusal: its own exit code and fixed text
            if (oracle != null) oracle.discardSideFiles();
            System.err.println("JavaMap: " + r.getMessage());
            System.exit(r.code);
        } catch (Throwable t) {
            if (oracle != null) oracle.discardSideFiles();
            StackTraceElement[] st = t.getStackTrace();
            System.err.println("JavaMap: " + t.getClass().getName() + " at " + (st.length > 0 ? st[0] : "?"));
            System.exit(1);
        }
    }

    // a refused input: exit `code` with a fixed message that holds no corpus text
    static final class Refused extends Exception {
        final int code;
        Refused(int code, String message) { super(message); this.code = code; }
    }

    static String run(String[] args) throws Exception {
        if (args.length != 3 || !args[0].equals("surface") || !args[1].equals("--release"))
            throw new IllegalArgumentException();
        int n = Integer.parseInt(args[2]);
        if (n < 8 || n > 27) throw new IllegalArgumentException();
        return new Surface(n).walk();
    }

    // ---- the admitted modules (C3) ---------------------------------------------

    // Every module exporting a package unqualified in some release 9-27 is admitted,
    // except these six tool modules; of jdk.jartool only jdk.security.jarsigner.
    static final Set<String> TOOL_MODULES = Set.of(
            "jdk.compiler", "jdk.javadoc", "jdk.jshell", "jdk.jdi", "jdk.attach", "jdk.jconsole");

    // `module` is a module name, or for release 8 the ct.sym group the package later joined
    static boolean admitted(String module, String pkg) {
        if (TOOL_MODULES.contains(module)) return false;
        return !module.equals("jdk.jartool") || pkg.equals("jdk.security.jarsigner");
    }

    // ---- surface mode ---------------------------------------------------------

    static final class Surface {
        final int release;
        Elements els;
        Types types;
        final SortedMap<String, String> packages = new TreeMap<>();   // package -> module or "-"
        final SortedMap<String, String> rows = new TreeMap<>();       // id -> rest of the line
        final Map<TypeElement, String[]> walked = new LinkedHashMap<>(); // surface type -> {package, module}

        Surface(int release) { this.release = release; }

        String walk() throws Exception {
            if (release == 8) {
                JavacTask t = task(List.of());
                els = t.getElements();
                types = t.getTypes();
                for (var en : release8Packages().entrySet()) {
                    String p = en.getKey();
                    if (!admitted(en.getValue(), p)) continue;
                    PackageElement pe = els.getPackageElement(p);
                    if (pe == null) throw new IllegalStateException();
                    packages.put(p, "-");
                    walkPackage(pe, "-");
                }
            } else {
                JavacTask t = task(List.of("--add-modules", "ALL-SYSTEM"));
                els = t.getElements();
                types = t.getTypes();
                for (ModuleElement m : els.getAllModuleElements()) {
                    String mn = m.getQualifiedName().toString();
                    if (mn.isEmpty()) continue;
                    for (ModuleElement.Directive d : m.getDirectives()) {
                        if (!(d instanceof ModuleElement.ExportsDirective e) || e.getTargetModules() != null) continue;
                        PackageElement pe = e.getPackage();
                        if (!admitted(mn, pe.getQualifiedName().toString())) continue;
                        packages.put(pe.getQualifiedName().toString(), mn);
                        walkPackage(pe, mn);
                    }
                }
            }
            if (packages.isEmpty() || rows.isEmpty()) throw new IllegalStateException();   // zero work is a failure
            for (var e : walked.entrySet()) inherited(e.getKey(), e.getValue()[0], e.getValue()[1]);
            StringBuilder sb = new StringBuilder();
            sb.append(fingerprint()).append('\n');
            for (var e : packages.entrySet()) sb.append("#package\t").append(e.getKey()).append('\t').append(e.getValue()).append('\n');
            for (var e : rows.entrySet()) sb.append(e.getKey()).append('\t').append(e.getValue()).append('\n');
            return sb.toString();
        }

        JavacTask task(List<String> extra) throws IOException {
            JavaCompiler c = ToolProvider.getSystemJavaCompiler();
            JavaFileObject src = new SimpleJavaFileObject(URI.create("string:///P.java"), JavaFileObject.Kind.SOURCE) {
                @Override public CharSequence getCharContent(boolean b) { return "class P {}"; }
            };
            List<String> opts = new ArrayList<>(List.of("--release", Integer.toString(release), "-proc:none", "-Xlint:-options", "-nowarn"));
            opts.addAll(extra);
            DiagnosticCollector<JavaFileObject> diags = new DiagnosticCollector<>();
            JavacTask t = (JavacTask) c.getTask(Writer.nullWriter(), null, diags, opts, null, List.of(src));
            t.analyze();
            for (var d : diags.getDiagnostics())
                if (d.getKind() == Diagnostic.Kind.ERROR) throw new IllegalStateException();
            return t;
        }

        // Release 8 has no module graph: its packages are the ct.sym entries under a
        // release directory whose code holds '8' (probe-1 "What the probe counts"),
        // each with the ct.sym group (the module it later joined) it is filed under.
        SortedMap<String, String> release8Packages() throws IOException {
            SortedMap<String, String> pkgs = new TreeMap<>();
            try (FileSystem zfs = FileSystems.newFileSystem(ctSym())) {
                for (Path root : zfs.getRootDirectories())
                    try (var st = Files.walk(root)) {
                        st.filter(x -> x.toString().endsWith(".sig") && x.getNameCount() >= 4
                                        && x.getName(0).toString().indexOf('8') >= 0)
                          .forEach(x -> pkgs.put(x.subpath(2, x.getNameCount() - 1).toString().replace('/', '.'), x.getName(1).toString()));
                    }
            }
            if (pkgs.isEmpty()) throw new IllegalStateException();
            return pkgs;
        }

        void walkPackage(PackageElement p, String module) {
            String pn = p.getQualifiedName().toString();
            for (Element e : p.getEnclosedElements())
                if (e instanceof TypeElement te) walkType(te, pn, module);
        }

        static boolean visible(Element e) {
            Set<Modifier> m = e.getModifiers();
            return m.contains(Modifier.PUBLIC) || m.contains(Modifier.PROTECTED);
        }

        void walkType(TypeElement t, String pn, String module) {
            if (!visible(t)) return;
            walked.put(t, new String[] {pn, module});
            String id = t.getQualifiedName().toString();
            List<String> bases = new ArrayList<>();
            List<TypeMirror> sup = new ArrayList<>();
            sup.add(t.getSuperclass());
            sup.addAll(t.getInterfaces());
            for (TypeMirror tm : sup)
                if (tm.getKind() == TypeKind.DECLARED) bases.add(erased(tm));
            Detail d = new Detail();
            if (!bases.isEmpty()) d.put("bases", String.join(",", bases));
            flags(d, List.of(t));
            add(id, kind(t), pn, module, d);

            Map<String, List<ExecutableElement>> methods = new TreeMap<>();
            Map<String, VariableElement> fields = new TreeMap<>();
            for (Element e : t.getEnclosedElements()) {
                if (!visible(e)) continue;
                switch (e.getKind()) {
                    case METHOD -> methods.computeIfAbsent(e.getSimpleName().toString(), k -> new ArrayList<>()).add((ExecutableElement) e);
                    case FIELD -> {
                        VariableElement v = (VariableElement) e;
                        if (!constant(v)) fields.put(v.getSimpleName().toString(), v);
                    }
                    case ENUM_CONSTANT -> {       // an object, not a C6 constant (C33)
                        Detail cd = new Detail();
                        cd.put("type", erased(e.asType()));
                        cd.flag("static");
                        flags(cd, List.of(e));
                        add(id + "." + e.getSimpleName(), "enum-constant", pn, module, cd);
                    }
                    case CLASS, INTERFACE, ENUM, RECORD, ANNOTATION_TYPE -> walkType((TypeElement) e, pn, module);
                    default -> {}
                }
            }
            SortedSet<String> names = new TreeSet<>(methods.keySet());
            names.addAll(fields.keySet());
            for (String name : names) member(id + "." + name, methods.get(name), fields.get(name), pn, module, false);
        }

        // C13: a public or protected member that `t` inherits from a type outside
        // the surface (java.lang.AbstractStringBuilder.length) is listed under `t`,
        // flagged `inherited`, unless `t` itself lists a member of that name.
        void inherited(TypeElement t, String pn, String module) {
            Set<String> declared = new HashSet<>();
            for (Element e : t.getEnclosedElements()) if (visible(e)) declared.add(e.getSimpleName().toString());
            Map<String, List<ExecutableElement>> methods = new TreeMap<>();
            Map<String, VariableElement> fields = new TreeMap<>();
            for (Element e : els.getAllMembers(t)) {
                if (!visible(e) || !(e.getEnclosingElement() instanceof TypeElement owner) || walked.containsKey(owner)) continue;
                String name = e.getSimpleName().toString();
                if (declared.contains(name)) continue;
                if (e.getKind() == ElementKind.METHOD)
                    methods.computeIfAbsent(name, k -> new ArrayList<>()).add((ExecutableElement) e);
                else if (e.getKind() == ElementKind.FIELD && !constant((VariableElement) e))
                    fields.put(name, (VariableElement) e);
            }
            SortedSet<String> names = new TreeSet<>(methods.keySet());
            names.addAll(fields.keySet());
            String id = t.getQualifiedName().toString();
            for (String name : names) member(id + "." + name, methods.get(name), fields.get(name), pn, module, true);
        }

        // One row per member name: a method (overloads collapsed, C5) or a field.
        // A type that declares a field and a method of the same name (a protected
        // field `mark` beside `mark()` in java.io.ByteArrayInputStream, 17 such
        // names per release) gets one `method` row carrying both returns= and type=.
        // `static` when every collapsed member (each overload, and a merged field)
        // is static; `static-mixed` when only some are (C66: Integer.toString).
        void member(String id, List<ExecutableElement> ms, VariableElement f, String pn, String module, boolean inherited) {
            Detail d = new Detail();
            if (ms != null) {
                SortedSet<String> returns = new TreeSet<>();
                for (ExecutableElement m : ms) returns.add(erased(m.getReturnType()));
                d.put("returns", String.join(",", returns));
            }
            if (f != null) d.put("type", erased(f.asType()));
            List<Element> all = new ArrayList<>();
            if (ms != null) all.addAll(ms);
            if (f != null) all.add(f);
            long stat = all.stream().filter(e -> e.getModifiers().contains(Modifier.STATIC)).count();
            if (stat == all.size()) d.flag("static");
            else if (stat > 0) d.flag("static-mixed");
            flags(d, all);
            if (inherited) d.flag("inherited");
            add(id, ms != null ? "method" : "field", pn, module, d);
        }

        // `removal` (deprecated for removal at N) and `preview` (a preview API at N,
        // C30) when any of `es` (a name's overloads) carries javac's symbol flag. The
        // annotations cannot be read: @Deprecated(forRemoval) throws on release-8
        // data and @PreviewFeature leaves no mirror (probe-1 "What the probe counts").
        static void flags(Detail d, List<? extends Element> es) {
            long f = 0;
            for (Element e : es) f |= ((com.sun.tools.javac.code.Symbol) e).flags();
            if ((f & com.sun.tools.javac.code.Flags.DEPRECATED_REMOVAL) != 0) d.flag("removal");
            if ((f & com.sun.tools.javac.code.Flags.PREVIEW_API) != 0) d.flag("preview");
        }

        // C6: a static final field with a compile-time constant value is left out
        static boolean constant(VariableElement v) {
            Set<Modifier> m = v.getModifiers();
            return m.contains(Modifier.STATIC) && m.contains(Modifier.FINAL) && v.getConstantValue() != null;
        }

        String erased(TypeMirror tm) {
            return types.erasure(tm).toString();
        }

        static String kind(TypeElement t) {
            return switch (t.getKind()) {
                case CLASS -> "class";
                case INTERFACE -> "interface";
                case ENUM -> "enum";
                case RECORD -> "record";
                case ANNOTATION_TYPE -> "annotation";
                default -> throw new IllegalStateException();
            };
        }

        void add(String id, String kind, String pn, String module, Detail d) {
            String prev = rows.put(id, kind + "\t" + pn + "\t" + module + "\t" + d);
            if (prev != null) throw new IllegalStateException();
        }
    }

    // ---- oracle mode ----------------------------------------------------------

    static final class Oracle {
        Path root, list, jars, surface, spansOut, shapesOut, bindingsOut;
        final List<Object> bindings = new ArrayList<>();
        List<Object> bindingDiagnostics=new ArrayList<>();
        String classpath;
        Trees trees;
        Elements els;
        Types types;
        SourcePositions pos;
        String ctSymPrefix;
        // stdout rows, sorted once at the end: a site once per (id, form, file, line),
        // a #count row once per use (03: counted per site), so it may repeat
        final List<String> out = new ArrayList<>();
        final Map<TypeElement, Origin> origins = new HashMap<>();
        final Map<TypeElement, Boolean> badSupers = new HashMap<>();
        final TreeSet<String> shapes = new TreeSet<>();
        final List<String[]> spans = new ArrayList<>();       // file, start, end, level, keys, other
        final Map<URI, Long> errorLine = new HashMap<>();     // file -> line of its first javac error
        int errors, sourceless;
        boolean printOptions;

        // C40: the shape class of every printed site, one fixed vocabulary, printed
        // as the shapes file's first line. A call is classed by its receiver: a type
        // name (static-call), none (static-import-call for a static method, this-call
        // otherwise, as for this./super.), a call result (chain-call), a JDK field
        // (holder-call), a local or parameter with no written type (var, or an
        // implicitly typed lambda parameter: var-receiver-call), else by the
        // receiver's static type: the id's own type, a JDK subtype of it, or a
        // project type. A class literal is no field: its receiver type is Class.
        // Slice 4 split three classes by what the engine can see in one file
        // (ENGINE-NOTES §9b): a chain-call whose producer is a project method or
        // returns a type variable is untyped-chain-call; a call or field use whose
        // receiver is a project field no enclosing class declares is
        // foreign-field-receiver; a member used with no receiver or on this/super
        // (or a call on a JDK field so used) that is inherited through a project
        // supertype is project-super-member; a call whose JDK-typed receiver's static
        // type is a type variable is typevar-receiver-call.
        static final List<String> SHAPES = List.of(
                "static-call", "static-import-call", "receiver-call", "subtype-receiver-call",
                "project-receiver-call", "chain-call", "holder-call", "var-receiver-call", "this-call",
                "new", "anonymous-new", "ctor-chain", "method-ref", "ctor-ref",
                "static-field-ref", "instance-field-ref", "field-write", "annotation",
                "untyped-chain-call", "foreign-field-receiver", "project-super-member", "typevar-receiver-call");

        // C45: a @SuppressFBWarnings value is written only when it is a key of this form
        static final java.util.regex.Pattern KEY = java.util.regex.Pattern.compile("[A-Z][A-Z0-9_]*");

        Oracle(String[] args) {
            if (args.length == 3 && args[0].equals("--print-options") && args[1].equals("--classpath")) {
                printOptions = true;
                classpath = args[2];
                return;
            }
            Map<String, String> a = new HashMap<>();
            for (int i = 0; i < args.length; i += 2) {
                if (i + 1 >= args.length || a.put(args[i], args[i + 1]) != null) throw new IllegalArgumentException();
            }
            for (String k : a.keySet())
                if (!Set.of("--root", "--files", "--classpath", "--jars", "--surface", "--spans", "--shapes", "--bindings").contains(k))
                    throw new IllegalArgumentException();
            if (a.size() - (a.containsKey("--bindings") ? 1 : 0) != 7) throw new IllegalArgumentException();
            root = Path.of(a.get("--root"));
            list = Path.of(a.get("--files"));
            classpath = a.get("--classpath");
            jars = Path.of(a.get("--jars"));
            surface = Path.of(a.get("--surface"));
            spansOut = Path.of(a.get("--spans"));
            shapesOut = Path.of(a.get("--shapes"));
            if (a.containsKey("--bindings")) bindingsOut = Path.of(a.get("--bindings"));
        }

        String run() throws Exception {
            if (printOptions) {                                  // the observable form of C16's list
                Path empty = Files.createTempDirectory("javamap");
                try {
                    return String.join("\n", javacOptions(classpath, empty)) + "\n";
                } finally {
                    Files.deleteIfExists(empty);
                }
            }
            String jdk = canonicalFingerprint();
            if (!jdk.equals(surfaceFingerprint(surface)))        // C42: the surface's JDK, or nothing
                throw new Refused(4, "the JDK fingerprint differs from the --surface header");
            List<String> rels = readList();
            checkClasspath();
            Path empty = Files.createTempDirectory("javamap");
            try {
                analyze(rels, empty);
            } finally {
                Files.deleteIfExists(empty);
            }
            out.add("#jdk\t" + jdk + "\t-\t0");
            writeSideFiles();
            Collections.sort(out);
            StringBuilder sb = new StringBuilder();
            for (String l : out) sb.append(l).append('\n');
            return sb.toString();
        }

        // C48: each side file is written as OUT.tmp here, and renamed by
        // commitSideFiles only once stdout is written; it is always created, with
        // its header line when it has no row
        void writeSideFiles() throws Exception {
            spans.sort(Comparator.<String[], String>comparing(r -> r[0])
                    .thenComparingLong(r -> Long.parseLong(r[1])).thenComparingLong(r -> Long.parseLong(r[2])));
            StringBuilder sp = new StringBuilder("#spans\t1\n");
            for (String[] r : spans) sp.append(String.join("\t", r)).append('\n');
            StringBuilder sh = new StringBuilder("#shapes\t" + String.join(",", SHAPES) + "\n");
            for (String l : shapes) sh.append(l).append('\n');
            Files.writeString(tmp(spansOut), sp, StandardCharsets.UTF_8, TMP_WRITE);
            Files.writeString(tmp(shapesOut), sh, StandardCharsets.UTF_8, TMP_WRITE);
            if (bindingsOut != null) Files.writeString(tmp(bindingsOut), bindingJson(Map.of("schemaVersion",1,"language","java","frames",bindings,"compilerDiagnostics",bindingDiagnostics)),StandardCharsets.UTF_8, TMP_WRITE);
        }

        // a side file's .tmp is written with O_NOFOLLOW: a link planted there fails the run
        // (exit 1, every .tmp discarded) instead of redirecting the write (release C54)
        static final OpenOption[] TMP_WRITE = {StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING,
                StandardOpenOption.WRITE, LinkOption.NOFOLLOW_LINKS};

        static Path tmp(Path out) { return Path.of(out + ".tmp"); }

        void commitSideFiles() throws IOException {
            if (spansOut == null) return;                        // --print-options writes none
            Files.move(tmp(spansOut), spansOut, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            Files.move(tmp(shapesOut), shapesOut, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            if (bindingsOut != null) Files.move(tmp(bindingsOut), bindingsOut, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        }

        // on any failure: no .tmp is left (a failed second rename can leave the spans file; the exit code reports it)
        void discardSideFiles() {
            if (spansOut == null) return;
            if (bindingsOut != null) try { Files.deleteIfExists(tmp(bindingsOut)); } catch (IOException e) { }
            for (Path p : List.of(tmp(spansOut), tmp(shapesOut)))
                try { Files.deleteIfExists(p); } catch (IOException e) { /* the exit code reports the run */ }
        }

        // C36, C45, C51: one row per declaration annotated @SuppressFBWarnings, from
        // the parse, so an error file has its rows too. Keys are the literal
        // `value` strings of the KEY form; any other value only adds to `other`;
        // `justification` is never read.
        void addSpans(CompilationUnitTree cu, String rel) {
            LineMap lm = cu.getLineMap();
            new TreeScanner<Void, Void>() {
                void span(Tree decl, ModifiersTree mods, String level) {
                    for (AnnotationTree a : mods.getAnnotations()) {
                        Tree at = a.getAnnotationType();
                        String name = at instanceof MemberSelectTree ms ? ms.getIdentifier().toString() : at.toString();
                        if (!name.equals("SuppressFBWarnings")) continue;
                        Set<String> keys = new LinkedHashSet<>();
                        int other = 0;
                        for (ExpressionTree arg : a.getArguments()) {
                            ExpressionTree v = arg;
                            if (arg instanceof AssignmentTree as) {
                                if (!(as.getVariable() instanceof IdentifierTree id && id.getName().contentEquals("value"))) continue;
                                v = as.getExpression();
                            }
                            List<? extends ExpressionTree> vals = v instanceof NewArrayTree na
                                    ? (na.getInitializers() == null ? List.of() : na.getInitializers()) : List.of(v);
                            for (ExpressionTree x : vals)
                                if (x instanceof LiteralTree lt && lt.getValue() instanceof String k && KEY.matcher(k).matches()) keys.add(k);
                                else other++;
                        }
                        long start = pos.getStartPosition(decl), end = pos.getEndPosition(decl);
                        if (start < 0 || end <= start) continue;
                        spans.add(new String[] {rel, Long.toString(lm.getLineNumber(start)), Long.toString(lm.getLineNumber(end - 1)),
                                level, keys.isEmpty() ? "-" : String.join(",", keys), Integer.toString(other)});
                    }
                }
                @Override public Void visitClass(ClassTree t, Void v) { span(t, t.getModifiers(), "type"); return super.visitClass(t, v); }
                @Override public Void visitMethod(MethodTree t, Void v) { span(t, t.getModifiers(), "member"); return super.visitMethod(t, v); }
                @Override public Void visitVariable(VariableTree t, Void v) { span(t, t.getModifiers(), "member"); return super.visitVariable(t, v); }
            }.scan(cu, null);
        }

        // the --files list: newline-separated paths relative to --root, each re-checked
        // as a regular .java file (not a link) whose real path is inside the root; a
        // refused line is named by its number only (C22). Zero lines is a failure.
        List<String> readList() throws Exception {
            List<String> lines;
            Path rootReal;
            try {
                lines = Files.readAllLines(list, StandardCharsets.UTF_8);
                rootReal = root.toRealPath();
            } catch (IOException e) {
                throw new Refused(1, "the file list or --root is not readable");
            }
            if (lines.isEmpty()) throw new Refused(2, "the file list is empty");
            Set<String> seen = new HashSet<>();
            for (int i = 0; i < lines.size(); i++)
                if (!listed(lines.get(i), rootReal) || !seen.add(lines.get(i)))
                    throw new Refused(2, "file list line " + (i + 1) + " is not a regular .java file inside the root");
            return lines;
        }

        // a character that cannot forge or hide a line in an output: no control, no
        // line or paragraph separator, no format character such as U+202E (as
        // corpus.py's str.isprintable() refuses them)
        static boolean printable(int c) {
            int t = Character.getType(c);
            return c >= 0x20 && c != 0x7f && !Character.isISOControl(c) && t != Character.LINE_SEPARATOR
                    && t != Character.PARAGRAPH_SEPARATOR && t != Character.FORMAT;
        }

        static boolean listed(String rel, Path rootReal) {
            if (rel.isEmpty() || rel.startsWith("#") || !rel.endsWith(".java") || !rel.codePoints().allMatch(JavaMap.Oracle::printable))
                return false;
            try {
                Path r = Path.of(rel);
                if (r.isAbsolute() || !r.normalize().toString().equals(rel) || r.startsWith("..")) return false;
                Path p = rootReal.resolve(r);
                return Files.isRegularFile(p, LinkOption.NOFOLLOW_LINKS) && p.toRealPath().startsWith(rootReal);
            } catch (InvalidPathException | IOException e) {
                return false;
            }
        }

        // C16, C46: every classpath entry is an absolute path to a regular file under
        // --jars and not under --root, and a jar whose manifest (read by javac's own
        // parser, java.util.jar) has no Class-Path; checked before javac starts.
        // An empty classpath is a sources-only run; an empty entry would be `.`.
        void checkClasspath() throws Exception {
            Path jarsReal, rootReal;
            try {
                jarsReal = jars.toRealPath();
                rootReal = root.toRealPath();
            } catch (IOException e) {
                throw new Refused(1, "--root or --jars is not readable");
            }
            if (!Files.isDirectory(jarsReal) || !Files.isDirectory(rootReal))
                throw new Refused(1, "--root or --jars is not a directory");
            if (classpath.isEmpty()) return;
            String[] entries = classpath.split(File.pathSeparator, -1);
            for (int i = 0; i < entries.length; i++) {
                String what = "classpath entry " + (i + 1) + " ";
                if (entries[i].isEmpty() || !Path.of(entries[i]).isAbsolute()) throw new Refused(1, what + "is relative");
                Path real;
                try {
                    real = Path.of(entries[i]).toRealPath();
                } catch (IOException e) {
                    throw new Refused(1, what + "does not exist");
                }
                if (!Files.isRegularFile(real, LinkOption.NOFOLLOW_LINKS)) throw new Refused(1, what + "is not a regular file");
                if (!real.startsWith(jarsReal)) throw new Refused(1, what + "is not under --jars");
                if (real.startsWith(rootReal)) throw new Refused(1, what + "is under --root");
                try (java.util.jar.JarFile j = new java.util.jar.JarFile(real.toFile())) {
                    java.util.jar.Manifest m = j.getManifest();
                    if (m != null && m.getMainAttributes().getValue("Class-Path") != null)
                        throw new Refused(1, what + "has a manifest Class-Path");
                } catch (IOException e) {
                    throw new Refused(1, what + "is not a readable jar");
                }
            }
        }

        // the `# jdk-fingerprint:` value of the surface's leading comment block, or null
        static String surfaceFingerprint(Path surface) throws IOException {
            try (BufferedReader r = Files.newBufferedReader(surface, StandardCharsets.UTF_8)) {
                for (String l; (l = r.readLine()) != null && l.startsWith("#"); )
                    if (l.startsWith("# jdk-fingerprint: ")) return l.substring("# jdk-fingerprint: ".length());
            }
            return null;
        }

        // the fixed javac option list (C16): nothing that loads code, one list for every
        // corpus. -Xmaxerrs (C62): past javac's default of 100 errors none reaches the
        // listener, and an error file would be printed as clean
        static List<String> javacOptions(String cp, Path empty) {
            return List.of("--release", "27", "-proc:none", "-processorpath", empty.toString(),
                    "-sourcepath", empty.toString(), "-implicit:none", "-encoding", "UTF-8",
                    "-Xmaxerrs", Integer.toString(Integer.MAX_VALUE), "-cp", cp);
        }

 static String bindingJson(Object value){
  if(value==null)return "null";
  if(value instanceof String s){StringBuilder b=new StringBuilder("\"");for(char c:s.toCharArray()){switch(c){case '"':b.append("\\\"");break;case '\\':b.append("\\\\");break;case '\n':b.append("\\n");break;case '\r':b.append("\\r");break;case '\t':b.append("\\t");break;default:if(c<32)b.append(String.format("\\u%04x",(int)c));else b.append(c);}}return b.append('"').toString();}
  if(value instanceof Map<?,?> m){List<String> values=new ArrayList<>();for(var e:m.entrySet())values.add(bindingJson(e.getKey().toString())+":"+bindingJson(e.getValue()));return "{"+String.join(",",values)+"}";}
  if(value instanceof Iterable<?> values){List<String> out=new ArrayList<>();for(var v:values)out.add(bindingJson(v));return "["+String.join(",",out)+"]";}
  return value.toString();
 }

        Map<String,Object> bindingSpan(CompilationUnitTree cu,Tree node,Map<URI,String> selected) {
            String file=selected.get(cu.getSourceFile().toUri());
            long start=trees.getSourcePositions().getStartPosition(node),end=trees.getSourcePositions().getEndPosition(node);
            if(file==null||start<0||end<=start) throw new IllegalStateException("No exact selected binding span");
            try {
                String source=cu.getSourceFile().getCharContent(false).toString();
                return Map.of("file",file,"start",source.substring(0,(int)start).getBytes(StandardCharsets.UTF_8).length,"end",source.substring(0,(int)end).getBytes(StandardCharsets.UTF_8).length);
            } catch(IOException e) {throw new java.io.UncheckedIOException(e);}
        }
        void collectBindings(CompilationUnitTree unit,Map<URI,String> selected) {
            new TreePathScanner<Void,Void>() {
                @Override public Void visitMethodInvocation(MethodInvocationTree call,Void ignored) {
                    if(trees.getSourcePositions().getStartPosition(call)<0||trees.getSourcePositions().getEndPosition(call)<0)return super.visitMethodInvocation(call,ignored);
                    var element=trees.getElement(getCurrentPath());Map<String,Object> target=null;List<String> gaps=new ArrayList<>();
                    if(element instanceof ExecutableElement method) {
                        TreePath tp=trees.getPath(method);
                        if(tp!=null&&tp.getLeaf() instanceof MethodTree declaration&&declaration.getBody()!=null&&selected.containsKey(tp.getCompilationUnit().getSourceFile().toUri())&&!errorLine.containsKey(tp.getCompilationUnit().getSourceFile().toUri())) {
                            List<Object> parameters=new ArrayList<>();int index=0;
                            for(var parameter:declaration.getParameters()){parameters.add(Map.of("name",parameter.getName().toString(),"kind",method.isVarArgs()&&index==declaration.getParameters().size()-1?"variadic":"positional","source",bindingSpan(tp.getCompilationUnit(),parameter,selected)));index++;}
                            target=Map.of("name",method.getEnclosingElement()+"."+method.getSimpleName(),"source",bindingSpan(tp.getCompilationUnit(),declaration,selected),"parameters",parameters);
                        }
                    }
                    boolean methodCandidate=target!=null&&element instanceof ExecutableElement method&&!method.getModifiers().contains(Modifier.STATIC);
                    if(methodCandidate)gaps.add("runtime-receiver-identity-unproven");
                    if(target==null)gaps.add("callee-is-not-a-direct-project-method-declaration");
                    if(errors>0)gaps.add("compiler-diagnostics-present");
                    List<Object> arguments=new ArrayList<>();for(var arg:call.getArguments())arguments.add(Map.of("kind","positional","source",bindingSpan(unit,arg,selected)));
                    Map<String,Object> frame=new LinkedHashMap<>();frame.put("language","java");frame.put("backend","javac-element");frame.put("dispatch",methodCandidate?"method-declaration-candidate":target!=null?"static-declaration":"unresolved");frame.put("receiver",methodCandidate?(call.getMethodSelect() instanceof MemberSelectTree?"explicit":"implicit"):target!=null?"none":"unresolved");
                    if((methodCandidate||target==null)&&call.getMethodSelect() instanceof MemberSelectTree select)frame.put("receiverSource",bindingSpan(unit,select.getExpression(),selected));frame.put("call",bindingSpan(unit,call,selected));frame.put("arguments",arguments);frame.put("target",target);frame.put("gaps",gaps);bindings.add(frame);
                    return super.visitMethodInvocation(call,ignored);
                }
            }.scan(unit,null);
        }

        void analyze(List<String> rels, Path empty) throws Exception {
            JavaCompiler c = ToolProvider.getSystemJavaCompiler();
            // API TSV retains kind/position; the optional binding sidecar also retains the diagnostic message.
            DiagnosticListener<JavaFileObject> dl = d -> {
                if (d.getKind() != Diagnostic.Kind.ERROR) return;
                errors++;
                if(bindingsOut!=null){
                    Map<String,Object> diagnostic=new LinkedHashMap<>();String file=null;
                    if(d.getSource()!=null&&"file".equals(d.getSource().toUri().getScheme())){Path path=Path.of(d.getSource().toUri());if(path.startsWith(root))file=root.relativize(path).toString().replace('\\','/');}
                    diagnostic.put("file",file);diagnostic.put("line",d.getLineNumber()>0?d.getLineNumber():null);diagnostic.put("column",d.getColumnNumber()>0?d.getColumnNumber():null);diagnostic.put("kind",d.getCode());diagnostic.put("message",d.getMessage(Locale.ROOT));bindingDiagnostics.add(diagnostic);
                }
                if (d.getSource() == null) sourceless++;
                else errorLine.putIfAbsent(d.getSource().toUri(), Math.max(1, d.getLineNumber()));
            };
            StandardJavaFileManager fm = c.getStandardFileManager(dl, Locale.ROOT, StandardCharsets.UTF_8);
            Map<URI, String> relOf = new HashMap<>();
            List<Path> paths = new ArrayList<>();
            List<String> compiled = new ArrayList<>();
            for (String rel : rels) {
                if (Path.of(rel).getFileName().toString().equals("module-info.java")) {
                    out.add("#count\tmodule-info\t" + rel + "\t1");      // C17: never compiled
                    continue;
                }
                compiled.add(rel);
                paths.add(root.resolve(rel));
            }
            if (compiled.isEmpty()) throw new IllegalStateException();       // nothing to analyze
            Iterable<? extends JavaFileObject> units = fm.getJavaFileObjectsFromPaths(paths);
            Iterator<String> ri = compiled.iterator();
            for (JavaFileObject u : units) relOf.put(u.toUri(), ri.next());
            JavacTask task = (JavacTask) c.getTask(Writer.nullWriter(), fm, dl, javacOptions(classpath, empty), null, units);
            trees = Trees.instance(task);
            els = task.getElements();
            types = task.getTypes();
            pos = trees.getSourcePositions();
            ctSymPrefix = "jar:" + ctSym().toUri() + "!/";
            Iterable<? extends CompilationUnitTree> cus = task.parse();
            task.analyze();
            if (sourceless > 0) throw new IllegalStateException();   // an error in no file: the run itself
            for (CompilationUnitTree cu : cus) {
                URI u = cu.getSourceFile().toUri();
                String rel = relOf.get(u);
                if (rel == null) throw new IllegalStateException();
                addSpans(cu, rel);
                Long err = errorLine.get(u);
                if (err != null) {                                   // C9: counted, no site printed
                    out.add("#count\terror-file\t" + rel + "\t" + err);
                    continue;
                }
                if (bindingsOut != null) collectBindings(cu, relOf);
                Scan s = new Scan(cu, rel);
                s.scan(cu, null);
                out.add("#file\t-\t" + rel + "\t1");
                out.addAll(s.lines);
                out.addAll(s.counts);
                shapes.addAll(s.siteShapes);
            }
        }

        // C17: does a supertype of `t`, transitively, fail to resolve? Only in such a
        // class can javac's recovery bind a name to the wrong declaration (probe-2 §3.1)
        boolean badSupers(TypeElement t) {
            Boolean b = badSupers.get(t);
            if (b != null) return b;
            badSupers.put(t, false);                             // cycle guard
            List<TypeMirror> sup = new ArrayList<>(t.getInterfaces());
            sup.add(t.getSuperclass());
            boolean r = false;
            for (TypeMirror m : sup)
                if (m.getKind() == TypeKind.ERROR
                        || m instanceof DeclaredType dt && dt.asElement() instanceof TypeElement s && badSupers(s)) {
                    r = true;
                    break;
                }
            badSupers.put(t, r);
            return r;
        }

        // ---- C17: a JDK element is one whose outermost class was read from the
        // pinned JDK (its ct.sym, or its image), in a module C3 admits; never by name
        enum Origin { NONE, JDK, EXCLUDED }

        // the surface's visibility (C6): the type and every enclosing type public or protected
        static boolean visibleType(TypeElement t) {
            for (Element x = t; x instanceof TypeElement; x = x.getEnclosingElement())
                if (!Surface.visible(x)) return false;
            return true;
        }

        Origin origin(Element e) {
            TypeElement outer = null;
            for (Element x = e; x != null; x = x.getEnclosingElement()) {
                if (x instanceof TypeElement t) outer = t;
                else if (x instanceof PackageElement) break;
                else if (outer != null) return Origin.NONE;          // a local or anonymous class
            }
            return outer == null ? Origin.NONE : origins.computeIfAbsent(outer, this::originOf);
        }

        Origin originOf(TypeElement t) {
            JavaFileObject fo = els.getFileObjectOf(t);
            if (fo == null || fo.getKind() != JavaFileObject.Kind.CLASS) return Origin.NONE;
            String u = fo.toUri().toString();
            if (!u.startsWith(ctSymPrefix) && !u.startsWith("jrt:/")) return Origin.NONE;
            ModuleElement m = els.getModuleOf(t);
            if (m == null || m.isUnnamed()) return Origin.NONE;
            String pkg = els.getPackageOf(t).getQualifiedName().toString();
            return admitted(m.getQualifiedName().toString(), pkg) ? Origin.JDK : Origin.EXCLUDED;
        }

        final class Scan extends TreePathScanner<Void, Void> {
            final CompilationUnitTree cu;
            final String file;
            final LineMap lineMap;
            final TreeSet<String> lines = new TreeSet<>();      // sites
            final List<String> counts = new ArrayList<>();      // #count rows, one per use
            final Set<Tree> selectors = Collections.newSetFromMap(new IdentityHashMap<>());
            final Set<Element> inferred = new HashSet<>();   // locals and parameters with no written type
            final TreeSet<String> siteShapes = new TreeSet<>();

            final Set<Long> escapeLines = new HashSet<>();
            final CharSequence text;

            Scan(CompilationUnitTree cu, String file) throws IOException {
                this.cu = cu;
                this.file = file;
                this.lineMap = cu.getLineMap();
                // C22, C47: a backslash-u that JLS 3.3 reads as an escape (an odd run of
                // backslashes before the u), anywhere in the file, no literal tracking
                text = cu.getSourceFile().getCharContent(true);
                for (int i = 0; i + 1 < text.length(); i++) {
                    if (text.charAt(i) != '\\' || text.charAt(i + 1) != 'u') continue;
                    int run = 0;
                    for (int j = i; j >= 0 && text.charAt(j) == '\\'; j--) run++;
                    if (run % 2 == 1) escapeLines.add(lineMap.getLineNumber(i));
                }
            }

            // does a line of `span` (its first through its last) hold an escape? The
            // whole lines, so code an escaped newline pulls out of a comment counts
            boolean escaped(Tree span) {
                if (escapeLines.isEmpty()) return false;
                long start = pos.getStartPosition(span), end = pos.getEndPosition(span);
                if (start < 0) return false;
                long last = lineMap.getLineNumber(Math.max(start, end - 1));
                for (long l = lineMap.getLineNumber(start); l <= last; l++)
                    if (escapeLines.contains(l)) return true;
                return false;
            }

            long line(Tree t) {
                long p = pos.getStartPosition(t);
                return p < 0 ? 0 : lineMap.getLineNumber(p);
            }

            // the line of a selected member's name, not of the receiver chain's start
            long nameLine(Tree t) {
                if (t instanceof MemberSelectTree) {
                    long end = pos.getEndPosition(t);
                    if (end > 0) return lineMap.getLineNumber(end - 1);
                }
                return line(t);
            }

            void count(String category, long line) {
                counts.add("#count\t" + category + "\t" + file + "\t" + line);
            }

            TreePath path(Tree t) { return new TreePath(getCurrentPath(), t); }

            boolean inErroneousClass() {
                for (TreePath p = getCurrentPath(); p != null; p = p.getParentPath())
                    if (p.getLeaf() instanceof ClassTree && trees.getElement(p) instanceof TypeElement t && badSupers(t))
                        return true;
                return false;
            }

            // one JDK use: `e` a member, or a type for constructors and annotations;
            // `recv` the receiver's static type, null for an unqualified member (C13)
            void use(Element e, String form, String shape, Tree span, long line) {
                use(e, form, t -> shape, span, line, null);
            }

            // `shape` gets the type the id is keyed on (a call's class depends on it)
            void use(Element e, String form, java.util.function.Function<TypeElement, String> shape, Tree span, long line, TypeMirror recv) {
                if (line <= 0) return;                               // synthetic: no source position
                Origin o = origin(e);
                if (o == Origin.NONE) return;
                if (inErroneousClass()) { count("erroneous-supertype", line); return; }
                if (o == Origin.EXCLUDED) { count("excluded-module", line); return; }
                if (e instanceof VariableElement v && Surface.constant(v)) { count("constant", line); return; }
                TypeElement owner = owner(e, recv);
                String id = e instanceof TypeElement || e.getKind() == ElementKind.CONSTRUCTOR
                        ? owner.getQualifiedName().toString() : owner.getQualifiedName() + "." + e.getSimpleName();
                lines.add(id + "\t" + form + "\t" + file + "\t" + line);
                siteShapes.add(id + "\t" + shape.apply(owner) + "\t" + file + "\t" + line);
                if (escaped(span)) count("unicode-escape", line);        // printed, and counted (C22)
            }

            // the type an id is keyed on: the type itself, a constructor's class, or a
            // member's declaring type as C13 maps it
            TypeElement owner(Element e, TypeMirror recv) {
                if (e instanceof TypeElement t) return t;
                TypeElement decl = (TypeElement) e.getEnclosingElement();
                return e.getKind() == ElementKind.CONSTRUCTOR ? decl : publicOwner(decl, recv);
            }

            ExpressionTree strip(ExpressionTree x) {
                while (x instanceof ParenthesizedTree p) x = p.getExpression();
                return x;
            }

            boolean isThis(ExpressionTree x) {
                Name n = x instanceof IdentifierTree i ? i.getName() : x instanceof MemberSelectTree m ? m.getIdentifier() : null;
                return n != null && (n.contentEquals("this") || n.contentEquals("super"));
            }

            // the C40 class of a method call; `owner` the type its id is keyed on
            String callShape(ExecutableElement e, ExpressionTree sel, TypeElement owner) {
                boolean stat = e.getModifiers().contains(Modifier.STATIC);
                if (!(sel instanceof MemberSelectTree ms))
                    return stat ? "static-import-call" : viaProjectSuper(e) ? "project-super-member" : "this-call";
                ExpressionTree x = strip(ms.getExpression());
                Element xe = trees.getElement(path(x));
                if (stat && xe instanceof TypeElement) return "static-call";
                if (isThis(x)) return viaProjectSuper(e) ? "project-super-member" : "this-call";
                if (x instanceof MethodInvocationTree mi) {
                    Element pe = trees.getElement(path(mi.getMethodSelect()));
                    return pe instanceof ExecutableElement p && origin(p) == Origin.JDK
                            && p.getReturnType().getKind() != TypeKind.TYPEVAR ? "chain-call" : "untyped-chain-call";
                }
                boolean classLiteral = x instanceof MemberSelectTree cl && cl.getIdentifier().contentEquals("class");
                if (!classLiteral && xe != null && (xe.getKind() == ElementKind.FIELD || xe.getKind() == ElementKind.ENUM_CONSTANT)
                        && origin(xe) != Origin.NONE)
                    return unqualified(x) && viaProjectSuper(xe) ? "project-super-member" : "holder-call";
                if (xe != null && inferred.contains(xe)) return "var-receiver-call";
                TypeMirror t = trees.getTypeMirror(path(x));
                if (t != null && types.erasure(t) instanceof DeclaredType dt && dt.asElement() instanceof TypeElement r) {
                    boolean jdk = r.equals(owner) || origin(r) != Origin.NONE;
                    if (jdk && foreignField(x)) return "foreign-field-receiver";
                    if (jdk && t.getKind() == TypeKind.TYPEVAR) return "typevar-receiver-call";
                    if (r.equals(owner)) return "receiver-call";
                    if (origin(r) != Origin.NONE) return "subtype-receiver-call";
                }
                return "project-receiver-call";
            }

            // a name used with no qualifier, or on this or super
            boolean unqualified(ExpressionTree x) {
                return x instanceof IdentifierTree || x instanceof MemberSelectTree m && isThis(strip(m.getExpression()));
            }

            // slice 4: is `m` inherited through a project supertype? The innermost
            // lexically enclosing class that has `m` as a member must name no JDK
            // supertype that declares or inherits it. java.lang.Object's members, and
            // a member no enclosing class inherits (a bare enum constant in a case
            // label), are not
            boolean viaProjectSuper(Element m) {
                if (!(m.getEnclosingElement() instanceof TypeElement d) || d.getQualifiedName().contentEquals("java.lang.Object"))
                    return false;
                TypeMirror dt = types.erasure(d.asType());
                for (TreePath p = getCurrentPath(); p != null; p = p.getParentPath()) {
                    if (!(p.getLeaf() instanceof ClassTree) || !(trees.getElement(p) instanceof TypeElement c)) continue;
                    if (!types.isSubtype(types.erasure(c.asType()), dt)) continue;
                    List<TypeMirror> sup = new ArrayList<>(c.getInterfaces());
                    sup.add(c.getSuperclass());
                    for (TypeMirror s : sup)
                        if (types.erasure(s) instanceof DeclaredType st && st.asElement() instanceof TypeElement se
                                && origin(se) != Origin.NONE && types.isSubtype(types.erasure(s), dt)) return false;
                    return true;
                }
                return false;
            }

            // slice 4: is `x` (or an array access's base) a project field that no
            // lexically enclosing class declares (an inherited field, another
            // class's field)? The engine types a field only from such a declaration
            boolean foreignField(ExpressionTree x) {
                x = strip(x);
                if (x instanceof ArrayAccessTree aa) return foreignField(aa.getExpression());
                if (!(x instanceof IdentifierTree || x instanceof MemberSelectTree)) return false;
                if (x instanceof MemberSelectTree cl && cl.getIdentifier().contentEquals("class")) return false;   // a class literal is no field
                Element f = trees.getElement(path(x));
                if (f == null || f.getKind() != ElementKind.FIELD || origin(f) != Origin.NONE) return false;
                for (TreePath p = getCurrentPath(); p != null; p = p.getParentPath())
                    if (p.getLeaf() instanceof ClassTree && f.getEnclosingElement().equals(trees.getElement(p))) return false;
                return true;
            }

            // C13: a member declared by a type outside the surface (a non-public class,
            // java.lang.AbstractStringBuilder) is keyed on the nearest public JDK
            // supertype of the receiver's static type (the enclosing class for an
            // unqualified use) that inherits it; the declaring type when none is found
            TypeElement publicOwner(TypeElement decl, TypeMirror recv) {
                if (visibleType(decl)) return decl;
                TypeMirror d = types.erasure(decl.asType());
                List<TypeMirror> queue = new ArrayList<>();
                if (recv != null) queue.add(recv);
                else
                    for (TreePath p = getCurrentPath(); p != null; p = p.getParentPath())
                        if (p.getLeaf() instanceof ClassTree && trees.getElement(p) instanceof TypeElement c
                                && types.isSubtype(types.erasure(c.asType()), d)) { queue.add(c.asType()); break; }
                Set<Element> seen = new HashSet<>();
                for (int i = 0; i < queue.size(); i++) {
                    TypeMirror t = types.erasure(queue.get(i));
                    if (!(t instanceof DeclaredType dt) || !(dt.asElement() instanceof TypeElement s) || !seen.add(s)) continue;
                    if (origin(s) == Origin.JDK && visibleType(s) && types.isSubtype(t, d)) return s;
                    queue.addAll(types.directSupertypes(t));
                }
                return decl;
            }

            boolean onArray(ExpressionTree receiver) {
                TypeMirror t = trees.getTypeMirror(path(receiver));
                return t != null && t.getKind() == TypeKind.ARRAY;
            }

            @Override public Void visitImport(ImportTree t, Void v) { return null; }

            @Override public Void visitVariable(VariableTree t, Void v) {
                // no written type: an implicit lambda parameter has no type tree, and a
                // `var` local one whose source text is `var` (javac's JCVarType)
                Tree ty = t.getType();
                long ts = ty == null ? -1 : pos.getStartPosition(ty), te = ty == null ? -1 : pos.getEndPosition(ty);
                if (ty == null || ts < 0 || te == ts + 3 && text.subSequence((int) ts, (int) te).toString().equals("var")) {
                    Element e = trees.getElement(getCurrentPath());
                    if (e != null) inferred.add(e);
                }
                return super.visitVariable(t, v);
            }

            @Override public Void visitPackage(PackageTree t, Void v) {
                return scan(t.getAnnotations(), v);
            }

            @Override public Void visitAnnotation(AnnotationTree t, Void v) {
                if (trees.getElement(path(t.getAnnotationType())) instanceof TypeElement te)
                    use(te, "ref", "annotation", t, line(t));
                return super.visitAnnotation(t, v);
            }

            @Override public Void visitMethodInvocation(MethodInvocationTree t, Void v) {
                ExpressionTree sel = t.getMethodSelect();
                selectors.add(sel);
                if (pos.getEndPosition(t) < 0) return super.visitMethodInvocation(t, v);   // implicit super()
                Element e = trees.getElement(path(sel));
                if (!(e instanceof ExecutableElement)) count("unresolved", nameLine(sel));
                else {
                    if (e.getKind() == ElementKind.CONSTRUCTOR) use(e, "call", "ctor-chain", t, line(t));      // this(..)/super(..)
                    else if (sel instanceof MemberSelectTree ms && onArray(ms.getExpression())) count("array-member", nameLine(sel));
                    else use(e, "call", owner -> callShape((ExecutableElement) e, sel, owner), t, nameLine(sel),
                            sel instanceof MemberSelectTree ms ? trees.getTypeMirror(path(ms.getExpression())) : null);
                }
                return super.visitMethodInvocation(t, v);
            }

            @Override public Void visitNewClass(NewClassTree t, Void v) {
                TypeElement type = null;
                if (t.getClassBody() != null) {                      // anonymous: its named supertype
                    if (trees.getElement(path(t.getIdentifier())) instanceof TypeElement te) type = te;
                } else if (trees.getElement(getCurrentPath()) instanceof ExecutableElement ce
                        && ce.getEnclosingElement() instanceof TypeElement te) {
                    type = te;
                }
                if (type == null || type.asType().getKind() == TypeKind.ERROR) count("unresolved", line(t.getIdentifier()));
                else use(type, "call", t.getClassBody() != null ? "anonymous-new" : "new", t, line(t.getIdentifier()));
                return super.visitNewClass(t, v);
            }

            @Override public Void visitMemberReference(MemberReferenceTree t, Void v) {
                Element e = trees.getElement(getCurrentPath());
                if (onArray(t.getQualifierExpression())) count("array-member", line(t));
                else if (!(e instanceof ExecutableElement)) count("unresolved", line(t));
                else {
                    String shape = e.getKind() == ElementKind.CONSTRUCTOR ? "ctor-ref" : "method-ref";
                    use(e, "ref", owner -> shape, t, line(t), trees.getTypeMirror(path(t.getQualifierExpression())));
                }
                return super.visitMemberReference(t, v);
            }

            String form(Tree t) {
                Tree p = getCurrentPath().getParentPath().getLeaf();
                if (p instanceof AssignmentTree a && a.getVariable() == t) return "write";
                if (p instanceof CompoundAssignmentTree a && a.getVariable() == t) return "write";
                if (p instanceof UnaryTree u && switch (u.getKind()) {
                    case PREFIX_INCREMENT, PREFIX_DECREMENT, POSTFIX_INCREMENT, POSTFIX_DECREMENT -> true;
                    default -> false; }) return "write";
                return "ref";
            }

            void field(Tree t) {
                Element e = trees.getElement(getCurrentPath());
                if (e == null || e.getKind() != ElementKind.FIELD && e.getKind() != ElementKind.ENUM_CONSTANT) return;
                if (t instanceof MemberSelectTree ms && onArray(ms.getExpression())) { count("array-member", nameLine(t)); return; }
                String form = form(t);
                ExpressionTree q = t instanceof MemberSelectTree ms ? ms.getExpression() : null;
                String shape = (q == null || isThis(strip(q))) && viaProjectSuper(e) ? "project-super-member"
                        : q != null && foreignField(q) ? "foreign-field-receiver"
                        : form.equals("write") ? "field-write"
                        : e.getModifiers().contains(Modifier.STATIC) ? "static-field-ref" : "instance-field-ref";
                use(e, form, owner -> shape, t, nameLine(t),
                        t instanceof MemberSelectTree ms ? trees.getTypeMirror(path(ms.getExpression())) : null);
            }

            @Override public Void visitMemberSelect(MemberSelectTree t, Void v) {
                String n = t.getIdentifier().toString();
                if (selectors.contains(t) || n.equals("class") || n.equals("this") || n.equals("super")) {
                    // a method's name, a class literal, a qualified this/super: not a field
                } else if (trees.getElement(getCurrentPath()) == null) count("unresolved", nameLine(t));
                else field(t);
                return super.visitMemberSelect(t, v);
            }

            @Override public Void visitIdentifier(IdentifierTree t, Void v) {
                if (!selectors.contains(t)) field(t);
                return null;
            }
        }
    }

    // `;`-joined key=value pairs and bare flags, in insertion order; `-` when empty
    static final class Detail {
        final List<String> parts = new ArrayList<>();
        void put(String k, String v) { parts.add(k + "=" + v); }
        void flag(String f) { parts.add(f); }
        @Override public String toString() { return parts.isEmpty() ? "-" : String.join(";", parts); }
    }

    // ---- JDK fingerprint (C20, C42) -----------------------------------------

    // the one canonical form both fingerprint writers use (build/lang/java.py
    // canonical_fingerprint): a value that is empty or holds `;`, `=` or a
    // non-printable character is refused
    static String canonicalFingerprint() throws Exception {
        String[][] fields = {{"vendor", System.getProperty("java.vendor")},
                {"runtime", System.getProperty("java.runtime.version")},
                {"ct.sym", sha256(ctSym())}, {"modules", sha256(javaHome().resolve("lib").resolve("modules"))}};
        StringJoiner j = new StringJoiner(";");
        for (String[] f : fields) {
            String v = f[1];
            if (v == null || v.isEmpty() || v.indexOf(';') >= 0 || v.indexOf('=') >= 0
                    || !v.codePoints().allMatch(cp -> cp >= 0x20 && cp != 0x7f && !Character.isISOControl(cp)))
                throw new IllegalStateException();
            j.add(f[0] + "=" + v);
        }
        return j.toString();
    }

    static Path javaHome() { return Path.of(System.getProperty("java.home")); }
    static Path ctSym() { return javaHome().resolve("lib").resolve("ct.sym"); }

    static String fingerprint() throws Exception {
        return "#fingerprint\t" + System.getProperty("java.vendor") + "\t" + System.getProperty("java.runtime.version")
                + "\t" + sha256(ctSym()) + "\t" + sha256(javaHome().resolve("lib").resolve("modules"));
    }

    static String sha256(Path p) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try (InputStream in = Files.newInputStream(p)) {
            byte[] buf = new byte[1 << 16];
            for (int r; (r = in.read(buf)) > 0; ) md.update(buf, 0, r);
        }
        return HexFormat.of().formatHex(md.digest());
    }
}

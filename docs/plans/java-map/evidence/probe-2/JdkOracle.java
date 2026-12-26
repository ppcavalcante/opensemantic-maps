/*
 * Probe 2 prototype (java-map Gate 2, C9): a javac-based ground truth for Java
 * recall. It parses and attributes a list of source files with the JDK's own
 * compiler (com.sun.source.util.JavacTask: parse + analyze, no class output)
 * and prints every use of a JDK element, resolved by javac.
 *
 *   java -cp classes JdkOracle --root <dir> --files <list> [--cp <classpath>]
 *        [--stats <stats.json>] [--differs <differs.tsv>] > oracle.tsv
 *
 * --files lists the .java files, one path per line relative to --root.
 *
 * Output, sorted and de-duplicated (TSV), the contract of tools/oracle/go and
 * tools/oracle/python:
 *
 *   <id>   <form>  <file>  <line>    one JDK use
 *   #file  -       <file>  1         a listed file javac attributed
 *
 * id names the element javac resolved, by its declaring type's canonical name:
 *   java.lang.Runtime.exec   a method (overloads collapsed)
 *   java.io.File             a constructor (a constructor counts as its class)
 *   java.lang.System.out     a field or enum constant
 * form:
 *   call   a method invocation, a constructor (new, this(...)/super(...)),
 *          an anonymous class creation (id = the named supertype)
 *   ref    a field read, or a method/constructor reference (`File::new`,
 *          `Files::exists`), the Java analogue of a Go function value
 *   write  a field on the left of =, op=, or ++/--
 *
 * A JDK element is one whose module (Elements.getModuleOf) is named `java.*`
 * or `jdk.*`.
 *
 * Statistics (never on stdout) go to --stats: javac diagnostics, sites javac
 * could not resolve, and the receiver-vs-declaring-class comparison.
 */
import com.sun.source.tree.*;
import com.sun.source.util.*;

import javax.lang.model.element.*;
import javax.lang.model.type.*;
import javax.lang.model.util.Elements;
import javax.tools.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class JdkOracle {
    static Path root;
    static Trees trees;
    static Elements elements;
    static final TreeSet<String> out = new TreeSet<>();
    static final Map<String, Long> stats = new TreeMap<>();
    static final List<String> differs = new ArrayList<>();
    static final Map<String, List<String>> examples = new TreeMap<>();
    static final Map<String, Long> nonPublic = new TreeMap<>();

    static void bump(String k) { stats.merge(k, 1L, Long::sum); }
    static void example(String k, String v) {
        List<String> l = examples.computeIfAbsent(k, x -> new ArrayList<>());
        if (l.size() < 5) l.add(v);
    }

    public static void main(String[] args) throws Exception {
        String files = null, cp = null, statsPath = null, differsPath = null;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--root" -> root = Paths.get(args[++i]).toAbsolutePath().normalize();
                case "--files" -> files = args[++i];
                case "--cp" -> cp = args[++i];
                case "--stats" -> statsPath = args[++i];
                case "--differs" -> differsPath = args[++i];
                default -> throw new IllegalArgumentException(args[i]);
            }
        }
        List<File> srcs = new ArrayList<>();
        for (String l : Files.readAllLines(Paths.get(files))) {
            if (!l.isBlank()) srcs.add(root.resolve(l.strip()).toFile());
        }
        if (srcs.isEmpty()) {                          // refuse to report success on zero work
            System.err.println("error: no files listed in " + files);
            System.exit(2);
        }
        JavaCompiler javac = ToolProvider.getSystemJavaCompiler();
        Map<String, Long> diagKinds = new TreeMap<>();
        Map<String, Long> errCodes = new TreeMap<>();
        DiagnosticListener<JavaFileObject> dl = d -> {
            diagKinds.merge(d.getKind().toString(), 1L, Long::sum);
            if (d.getKind() == Diagnostic.Kind.ERROR) errCodes.merge(d.getCode(), 1L, Long::sum);
        };
        StandardJavaFileManager fm = javac.getStandardFileManager(dl, null, StandardCharsets.UTF_8);
        List<String> opts = new ArrayList<>(List.of(
                "-proc:none",                 // no annotation processing
                "-implicit:none",             // no class files for implicitly loaded sources
                "-Xmaxerrs", "1000000", "-Xmaxwarns", "0",
                "-XDshould-stop.ifError=FLOW", // keep attributing after errors (default stops before ATTR)
                "-encoding", "UTF-8"));
        opts.add("-cp");
        opts.add(cp == null ? "" : cp);
        JavacTask task = (JavacTask) javac.getTask(null, fm, dl, opts, null,
                fm.getJavaFileObjectsFromFiles(srcs));
        trees = Trees.instance(task);
        elements = task.getElements();
        Iterable<? extends CompilationUnitTree> units = task.parse();
        task.analyze();
        for (CompilationUnitTree cu : units) {
            String rel = rel(cu);
            out.add("#file\t-\t" + rel + "\t1");
            bump("files");
            new Scan(cu, rel).scan(cu, null);
        }
        PrintStream so = new PrintStream(new FileOutputStream(FileDescriptor.out), false, StandardCharsets.UTF_8);
        for (String s : out) so.println(s);
        so.flush();
        for (String s : out) {
            if (s.startsWith("#")) continue;
            bump("sites." + s.split("\t")[1]);
        }
        if (statsPath != null) {
            try (PrintWriter w = new PrintWriter(statsPath, StandardCharsets.UTF_8)) {
                w.println("{\"diagnostics\": " + json(diagKinds) + ",");
                w.println(" \"error_codes\": " + json(errCodes) + ",");
                w.println(" \"counts\": " + json(stats) + ",");
                w.println(" \"decl_not_public\": " + json(nonPublic) + ",");
                w.println(" \"examples\": {");
                int n = 0;
                for (var e : examples.entrySet()) {
                    w.print("  \"" + e.getKey() + "\": [");
                    w.print(String.join(", ", e.getValue().stream().map(JdkOracle::q).toList()));
                    w.println("]" + (++n < examples.size() ? "," : ""));
                }
                w.println(" }}");
            }
        }
        if (differsPath != null) Files.write(Paths.get(differsPath), differs);
    }

    static String q(String s) { return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""; }
    static String json(Map<String, Long> m) {
        StringJoiner j = new StringJoiner(", ", "{", "}");
        m.forEach((k, v) -> j.add(q(k) + ": " + v));
        return j.toString();
    }

    static String rel(CompilationUnitTree cu) {
        Path p = Paths.get(cu.getSourceFile().toUri()).toAbsolutePath().normalize();
        return root.relativize(p).toString();
    }

    /** The JDK module of an element's outermost type, or null if not a JDK element. */
    static boolean isJdk(Element e) {
        ModuleElement m = elements.getModuleOf(e);
        if (m == null || m.isUnnamed()) return false;
        String n = m.getQualifiedName().toString();
        return n.startsWith("java.") || n.startsWith("jdk.");
    }

    static final Map<TypeElement, Boolean> bad = new HashMap<>();
    static boolean badSupers(TypeElement te) {
        Boolean b = bad.get(te);
        if (b != null) return b;
        bad.put(te, false);                             // cycle guard
        List<TypeMirror> sup = new ArrayList<>(te.getInterfaces());
        sup.add(te.getSuperclass());
        boolean r = false;
        for (TypeMirror t : sup) {
            if (t.getKind() == TypeKind.ERROR) { r = true; break; }
            if (t instanceof DeclaredType dt && dt.asElement() instanceof TypeElement s && badSupers(s)) { r = true; break; }
        }
        bad.put(te, r);
        return r;
    }

    static boolean erroneous(TypeMirror t) { return t == null || t.getKind() == TypeKind.ERROR; }

    static class Scan extends TreePathScanner<Void, Void> {
        final CompilationUnitTree cu;
        final String file;
        final LineMap lines;
        final Set<Tree> selectors = Collections.newSetFromMap(new IdentityHashMap<>());
        Scan(CompilationUnitTree cu, String file) {
            this.cu = cu; this.file = file; this.lines = cu.getLineMap();
        }
        long line(Tree t) {
            long pos = trees.getSourcePositions().getStartPosition(cu, t);
            return pos < 0 ? 0 : lines.getLineNumber(pos);
        }
        // the position of the member name, not of the receiver chain's start
        long nameLine(Tree t) {
            if (t instanceof MemberSelectTree ms) {
                long end = trees.getSourcePositions().getEndPosition(cu, ms);
                if (end > 0) return lines.getLineNumber(end - 1);
            }
            return line(t);
        }
        void emit(String id, String form, long ln) {
            if (out.add(id + "\t" + form + "\t" + file + "\t" + ln) && inErroneousClass()) {
                bump("sites-in-class-with-erroneous-supertype");
                example("sites-in-class-with-erroneous-supertype", id + " " + file + ":" + ln);
            }
        }
        /** Is any enclosing class's supertype chain unresolved? Only there can javac's
         *  recovery bind `super.m()` or an inherited name to the wrong class. */
        boolean inErroneousClass() {
            for (TreePath p = getCurrentPath(); p != null; p = p.getParentPath()) {
                if (p.getLeaf() instanceof ClassTree) {
                    Element e = trees.getElement(p);
                    if (e instanceof TypeElement te && badSupers(te)) return true;
                }
            }
            return false;
        }
        /** A member whose declaring type is not public (e.g. java.lang.AbstractStringBuilder). */
        void checkPublic(Element member, String id) {
            for (Element e = member.getEnclosingElement(); e instanceof TypeElement; e = e.getEnclosingElement()) {
                if (!e.getModifiers().contains(Modifier.PUBLIC)) {
                    bump("decl-not-public");
                    nonPublic.merge(id, 1L, Long::sum);
                    return;
                }
            }
        }
        void unresolved(String kind, Tree t) {
            bump("unresolved." + kind);
            example("unresolved." + kind, file + ":" + line(t) + ": " + snippet(t));
        }
        String snippet(Tree t) {
            String s = t.toString().replaceAll("\\s+", " ");
            return s.length() > 90 ? s.substring(0, 90) + "..." : s;
        }

        static String memberId(Element m) {
            Element owner = m.getEnclosingElement();
            if (!(owner instanceof TypeElement te)) return null;
            String cn = te.getQualifiedName().toString();
            if (cn.isEmpty()) return null;              // anonymous/local: never JDK
            return cn + "." + m.getSimpleName();
        }

        @Override public Void visitImport(ImportTree t, Void v) { return null; }
        @Override public Void visitPackage(PackageTree t, Void v) { return null; }

        @Override public Void visitMethodInvocation(MethodInvocationTree t, Void v) {
            ExpressionTree sel = t.getMethodSelect();
            TreePath sp = new TreePath(getCurrentPath(), sel);
            Element e = trees.getElement(sp);
            if (trees.getSourcePositions().getEndPosition(cu, t) < 0) {
                bump("synthetic-invocations");   // implicit super() of a default constructor
                return super.visitMethodInvocation(t, v);
            }
            bump("invocations");
            if (e == null || !(e instanceof ExecutableElement)) {
                unresolved("call", t);
            } else if (isJdk(e)) {
                String name = e.getSimpleName().toString();
                if (e.getKind() == ElementKind.CONSTRUCTOR) {      // this(...) / super(...)
                    String id = ((TypeElement) e.getEnclosingElement()).getQualifiedName().toString();
                    emit(id, "call", line(t));
                    bump("jdk.ctor-chain");
                } else {
                    String id = memberId(e);
                    if (id != null) {
                        emit(id, "call", nameLine(sel));
                        checkPublic(e, id);
                        compareReceiver(sp, sel, (ExecutableElement) e, id);
                    }
                }
            }
            selectors.add(sel);   // its element is a method: field() ignores it
            return super.visitMethodInvocation(t, v);
        }

        /** Does javac's declaring class differ from the static receiver type? */
        void compareReceiver(TreePath sp, ExpressionTree sel, ExecutableElement e, String id) {
            TypeElement decl = (TypeElement) e.getEnclosingElement();
            TypeMirror recv;
            String how;
            if (sel instanceof MemberSelectTree ms) {
                recv = trees.getTypeMirror(new TreePath(sp, ms.getExpression()));
                how = "explicit";
                if (ms.getExpression() instanceof IdentifierTree it
                        && (it.getName().contentEquals("super") || it.getName().contentEquals("this"))) how = "this/super";
            } else {
                how = "implicit-this";              // unqualified: inherited or static-imported
                recv = null;
            }
            bump("jdk.calls");
            if (decl.getQualifiedName().contentEquals("java.lang.Object")) bump("jdk.calls.java.lang.Object");
            if (recv == null) {
                if (e.getModifiers().contains(Modifier.STATIC)) { bump("recv.static-import-or-own"); return; }
                bump("recv.differs.implicit-this");
                differs.add(id + "\timplicit-this\t-\t" + file + "\t" + line(sel));
                return;
            }
            if (recv.getKind() == TypeKind.TYPEVAR) recv = ((TypeVariable) recv).getUpperBound();
            if (recv.getKind() == TypeKind.INTERSECTION) { bump("recv.intersection"); return; }
            if (recv.getKind() == TypeKind.ARRAY) { bump("recv.array"); return; }
            if (!(recv instanceof DeclaredType dt)) { bump("recv.other:" + recv.getKind()); return; }
            TypeElement r = (TypeElement) dt.asElement();
            if (r.equals(decl)) { bump("recv.same"); return; }
            String rj = isJdk(r) ? "jdk-receiver" : "project-receiver";
            bump("recv.differs." + how + "." + rj);
            differs.add(id + "\t" + how + "." + rj + "\t" + r.getQualifiedName() + "\t" + file + "\t" + line(sel));
        }

        @Override public Void visitNewClass(NewClassTree t, Void v) {
            Element e = trees.getElement(getCurrentPath());
            bump("new");
            TypeElement type = null;
            if (t.getClassBody() != null) {                 // anonymous class: its named supertype
                Element ie = trees.getElement(new TreePath(getCurrentPath(), t.getIdentifier()));
                if (ie instanceof TypeElement te) type = te;
                if (type != null && isJdk(type)) bump("jdk.anonymous");
            } else if (e instanceof ExecutableElement && e.getEnclosingElement() instanceof TypeElement te) {
                type = te;
            }
            if (type == null || erroneous(type.asType())) unresolved("new", t);
            else if (isJdk(type)) emit(type.getQualifiedName().toString(), "call", line(t.getIdentifier()));
            return super.visitNewClass(t, v);
        }

        @Override public Void visitMemberReference(MemberReferenceTree t, Void v) {
            Element e = trees.getElement(getCurrentPath());
            bump("method-refs");
            if (!(e instanceof ExecutableElement)) unresolved("method-ref", t);
            else if (isJdk(e)) {
                String id = e.getKind() == ElementKind.CONSTRUCTOR
                        ? ((TypeElement) e.getEnclosingElement()).getQualifiedName().toString() : memberId(e);
                if (id != null) { emit(id, "ref", line(t)); bump("jdk.method-refs"); if (e.getKind() != ElementKind.CONSTRUCTOR) checkPublic(e, id); }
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
            if (e == null) return;
            if ((e.getKind() == ElementKind.FIELD || e.getKind() == ElementKind.ENUM_CONSTANT) && isJdk(e)) {
                String id = memberId(e);
                if (id != null) { emit(id, form(t), nameLine(t)); checkPublic(e, id); }
            }
        }

        @Override public Void visitMemberSelect(MemberSelectTree t, Void v) {
            TypeMirror rt = trees.getTypeMirror(new TreePath(getCurrentPath(), t.getExpression()));
            Element e = trees.getElement(getCurrentPath());
            if (selectors.contains(t)) {
                // a method selector: counted by visitMethodInvocation
            } else if (e == null && rt != null && rt.getKind() == TypeKind.ERROR) {
                bump("unresolved.select-on-error-type");
            } else if (e == null) {
                bump("unresolved.select-null");
                example("unresolved.select-null", file + ":" + line(t) + ": " + snippet(t));
            }
            field(t);
            return super.visitMemberSelect(t, v);
        }

        @Override public Void visitIdentifier(IdentifierTree t, Void v) {
            field(t);
            return null;
        }
    }
}

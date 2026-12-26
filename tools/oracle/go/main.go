// Command oracle is the ground truth for Go recall: it type-checks a module with
// go/types and prints every use of every standard-library symbol, resolved
// exactly — including the cases the pattern engine cannot see (values returned
// by stdlib functions, interface satisfaction, function values).
//
//	go build -o /tmp/oracle . && (cd <module> && /tmp/oracle ./... > oracle.tsv)
//
// (Build first: `go run` from inside another module cannot reach this one.)
//
// Output, one line per use (TSV):
//
//	symbol  form  file  line
//
// symbol matches coverage/go-api-surface.txt ids. form is one of:
//
//	call   a call of a func or method (or a conversion to a named type)
//	ref    any other reference: function value, var read, field read
//	write  a field on the left of an assignment
//	key    a field set by name in a composite literal
//	lit    a composite literal of a named struct type, or new(T)
//	decl   a function declaration or literal whose signature is a named func type
//	       (only net/http.HandlerFunc is checked; see sigs below)
//
// plus one "#file - <file> 1" line per file type-checked, the "#call" edges
// (see calls), and the "#fact" lines that feed the per-project overlay (see facts). The build uses the host
// GOOS/GOARCH, so platform files for other targets are absent — the comparison
// must not count points in them as over-matches.
//
// Only standard-library symbols are printed. Test files are excluded.
package main

import (
	"fmt"
	"go/ast"
	"go/token"
	"go/types"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"golang.org/x/tools/go/packages"
)

// sigs are named func types whose SIGNATURE (not a call) is the construct: a
// declaration or literal with an identical signature is a "decl" site. Resolved
// from the loaded packages; a type the program never imports is skipped.
var sigs = []string{
	"net/http.HandlerFunc",
	"github.com/gin-gonic/gin.HandlerFunc",
	"github.com/labstack/echo/v5.HandlerFunc",
	"github.com/julienschmidt/httprouter.Handle",
}

// sigTypes maps each resolvable sigs entry to its signature.
var sigTypes = map[string]*types.Signature{}

func resolveSigs(pkgs []*packages.Package) {
	byPath := map[string]*types.Package{}
	packages.Visit(pkgs, nil, func(p *packages.Package) {
		if p.Types != nil {
			byPath[p.PkgPath] = p.Types
		}
	})
	for _, id := range sigs {
		i := strings.LastIndex(id, ".")
		if tp := byPath[id[:i]]; tp != nil {
			if obj := tp.Scope().Lookup(id[i+1:]); obj != nil {
				if s, ok := obj.Type().Underlying().(*types.Signature); ok {
					sigTypes[id] = s
				}
			}
		}
	}
}

// extPrefixes lists module path prefixes resolved besides the stdlib, from
// $ORACLE_EXT (comma-separated), e.g. "github.com/gorilla/,github.com/go-chi/".
var extPrefixes = func() []string {
	var out []string
	for _, p := range strings.Split(os.Getenv("ORACLE_EXT"), ",") {
		if p = strings.TrimSpace(p); p != "" {
			out = append(out, p)
		}
	}
	return out
}()

// isStd reports whether symbols of p are printed: the stdlib, plus $ORACLE_EXT.
func isStd(p *types.Package) bool {
	if p == nil {
		return false
	}
	for _, pre := range extPrefixes {
		if strings.HasPrefix(p.Path(), pre) {
			return true
		}
	}
	first := strings.SplitN(p.Path(), "/", 2)[0]
	return !strings.Contains(first, ".") && p.Path() != "main" && !strings.Contains(p.Path(), "internal")
}

func named(t types.Type) *types.Named {
	if p, ok := t.(*types.Pointer); ok {
		t = p.Elem()
	}
	n, _ := t.(*types.Named)
	return n
}

type out struct {
	fset *token.FileSet
	root string
	seen map[string]bool
	// facts: (scope, kind, name) -> the owners every use reaches. See recordFact.
	facts   map[[3]string]map[string]bool
	dir     string // package directory of the file being walked, relative to root
	fileRel string // that file, relative to root
}

func (o *out) emit(sym, form string, pos token.Pos) {
	p := o.fset.Position(pos)
	file := p.Filename
	if rel, err := filepath.Rel(o.root, file); err == nil {
		file = rel
	}
	line := fmt.Sprintf("%s\t%s\t%s\t%d", sym, form, file, p.Line)
	if !o.seen[line] {
		o.seen[line] = true
		fmt.Println(line)
	}
}

func main() {
	root, _ := os.Getwd()
	cfg := &packages.Config{Mode: packages.NeedName | packages.NeedFiles | packages.NeedSyntax |
		packages.NeedTypes | packages.NeedTypesInfo | packages.NeedImports | packages.NeedDeps}
	args := os.Args[1:]
	bindings := ""
	if len(args) >= 2 && args[0] == "--bindings" {
		bindings = args[1]
		args = args[2:]
	}
	pkgs, err := packages.Load(cfg, args...)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	nerr := 0
	packages.Visit(pkgs, nil, func(p *packages.Package) { nerr += len(p.Errors) })
	if nerr > 0 {
		fmt.Fprintf(os.Stderr, "warning: %d package errors (results may be partial)\n", nerr)
	}
	resolveSigs(pkgs)
	o := &out{root: root, seen: map[string]bool{}, facts: map[[3]string]map[string]bool{}}
	for _, p := range pkgs {
		o.fset = p.Fset
		for _, f := range p.Syntax {
			if strings.HasSuffix(p.Fset.Position(f.Pos()).Filename, "_test.go") {
				continue
			}
			// Record every file checked, so the comparison can tell "not a site"
			// from "not type-checked under this GOOS" (_windows.go, _linux.go).
			o.emit("#file", "-", f.Pos())
			o.fileRel, _ = filepath.Rel(root, p.Fset.Position(f.Pos()).Filename)
			o.dir = filepath.Dir(o.fileRel)
			o.file(p.TypesInfo, f)
		}
	}
	o.printFacts()
	if bindings != "" {
		if err := writeBindings(bindings, root, pkgs, nerr > 0); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}
}

func (o *out) file(info *types.Info, f *ast.File) {
	calls := map[ast.Expr]bool{}  // callee expressions
	writes := map[ast.Expr]bool{} // assignment targets
	ast.Inspect(f, func(n ast.Node) bool {
		switch n := n.(type) {
		case *ast.CallExpr:
			calls[ast.Unparen(n.Fun)] = true
			// new(tls.Config) creates the struct exactly as a literal does
			if id, ok := ast.Unparen(n.Fun).(*ast.Ident); ok && id.Name == "new" && len(n.Args) == 1 {
				if _, isBuiltin := info.Uses[id].(*types.Builtin); isBuiltin {
					if nt := named(info.TypeOf(n.Args[0])); nt != nil && isStd(nt.Obj().Pkg()) {
						o.emit(nt.Obj().Pkg().Path()+"."+nt.Obj().Name(), "lit", n.Pos())
					}
				}
			}
			// conversion to a named std type: template.HTML(s)
			if tv, ok := info.Types[n.Fun]; ok && tv.IsType() {
				if nt := named(tv.Type); nt != nil && isStd(nt.Obj().Pkg()) {
					o.emit(nt.Obj().Pkg().Path()+"."+nt.Obj().Name(), "call", n.Pos())
				}
			}
		case *ast.AssignStmt:
			for _, l := range n.Lhs {
				writes[ast.Unparen(l)] = true
			}
		case *ast.CompositeLit:
			if nt := named(info.TypeOf(n)); nt != nil && isStd(nt.Obj().Pkg()) {
				id := nt.Obj().Pkg().Path() + "." + nt.Obj().Name()
				o.emit(id, "lit", n.Pos())
				for _, e := range n.Elts {
					if kv, ok := e.(*ast.KeyValueExpr); ok {
						if k, ok := kv.Key.(*ast.Ident); ok {
							o.emit(id+"."+k.Name, "key", kv.Pos())
						}
					}
				}
			}
		case *ast.FuncDecl:
			o.sig(info.Defs[n.Name], n.Type, n.Pos(), info)
			o.calls(info, n)
		case *ast.FuncLit:
			o.sig(nil, n.Type, n.Pos(), info)
		}
		return true
	})
	ast.Inspect(f, func(n ast.Node) bool {
		switch n := n.(type) {
		case *ast.SelectorExpr:
			o.selector(info, n, calls[n], writes[n])
		case *ast.Ident:
			if n.Name == "_" {
				break
			}
			obj := info.Uses[n]
			if obj == nil {
				obj = info.Defs[n]
			}
			switch v := obj.(type) {
			case *types.Var:
				if !v.IsField() {
					o.recordFact("ident", n.Name, v.Type())
				}
			case *types.PkgName:
				// `nurl` the import alias and `nurl` a *url.URL in another
				// file: the package use has no owner, so the name conflicts
				o.recordFact("ident", n.Name, nil)
			}
		}
		return true
	})
}

func (o *out) selector(info *types.Info, n *ast.SelectorExpr, isCall, isWrite bool) {
	o.selectorFact(info, n)
	form := "ref"
	if isCall {
		form = "call"
	}
	if sel, ok := info.Selections[n]; ok {
		obj := sel.Obj()
		if !isStd(obj.Pkg()) {
			return
		}
		switch sel.Kind() {
		case types.MethodVal, types.MethodExpr:
			fn := obj.(*types.Func)
			recv := fn.Type().(*types.Signature).Recv()
			if recv == nil {
				return
			}
			nt := named(recv.Type())
			if nt == nil { // interface method: the receiver is the interface
				nt = named(sel.Recv())
			}
			if st := named(sel.Recv()); st != nil && types.IsInterface(st) && st.Obj().Exported() && isStd(st.Obj().Pkg()) {
				// a method of an embedded interface is listed on the interface
				// the program holds: multipart.File.Read, not io.Reader.Read
				nt = st
			}
			if nt != nil && !nt.Obj().Exported() {
				// promoted from an unexported type (net.TCPConn.Read is declared
				// on net.conn): the surface lists it on the exported type that
				// embeds it, the last exported std type on the embedding path
				nt = exportedHolder(sel)
			}
			if nt == nil || !isStd(nt.Obj().Pkg()) {
				return
			}
			o.emit(fmt.Sprintf("%s.%s.%s", nt.Obj().Pkg().Path(), nt.Obj().Name(), fn.Name()), form, n.Sel.Pos())
		case types.FieldVal:
			// the struct that DECLARES the field: walk the embedding path
			t := sel.Recv()
			idx := sel.Index()
			for i, k := range idx {
				nt := named(t)
				if nt == nil {
					return // field of an unnamed struct: not a surface symbol
				}
				st, _ := nt.Underlying().(*types.Struct)
				if st == nil {
					return
				}
				if i == len(idx)-1 {
					if !isStd(nt.Obj().Pkg()) {
						return
					}
					if isWrite {
						form = "write"
					}
					o.emit(fmt.Sprintf("%s.%s.%s", nt.Obj().Pkg().Path(), nt.Obj().Name(), obj.Name()), form, n.Sel.Pos())
					return
				}
				t = st.Field(k).Type()
			}
		}
		return
	}
	// qualified identifier: pkg.Func, pkg.Var
	obj := info.Uses[n.Sel]
	if obj == nil || !isStd(obj.Pkg()) || obj.Parent() != obj.Pkg().Scope() {
		return
	}
	switch obj.(type) {
	case *types.Func, *types.Var:
		o.emit(obj.Pkg().Path()+"."+obj.Name(), form, n.Sel.Pos())
	case *types.Builtin, *types.TypeName:
		if obj.Pkg() == types.Unsafe { // unsafe.Add(...), unsafe.Pointer(x)
			o.emit("unsafe."+obj.Name(), form, n.Sel.Pos())
		}
	}
}

// exportedHolder walks a method selection's embedding path and returns the
// last exported std named type on it, or nil.
func exportedHolder(sel *types.Selection) *types.Named {
	var last *types.Named
	t := sel.Recv()
	idx := sel.Index()
	for i := 0; ; i++ {
		if nt := named(t); nt != nil && nt.Obj().Exported() && isStd(nt.Obj().Pkg()) {
			last = nt
		}
		if i >= len(idx)-1 {
			return last
		}
		nt := named(t)
		if nt == nil {
			return last
		}
		st, ok := nt.Underlying().(*types.Struct)
		if !ok {
			return last
		}
		t = st.Field(idx[i]).Type()
	}
}

// calls prints the static call edges out of a function declaration to functions
// declared in the program itself (not the stdlib or modules), as
//
//	#call  <callee file>:<callee line>  <caller file>  <caller line>
//
// Lines are the `func` lines — the same key feed.py records as function_line —
// so compose.py can join points across calls. Interface calls and function
// values have no static callee and are not printed.
func (o *out) calls(info *types.Info, fd *ast.FuncDecl) {
	if fd.Body == nil {
		return
	}
	caller := o.fset.Position(fd.Pos())
	cfile, _ := filepath.Rel(o.root, caller.Filename)
	ast.Inspect(fd.Body, func(n ast.Node) bool {
		call, ok := n.(*ast.CallExpr)
		if !ok {
			return true
		}
		var fn *types.Func
		switch f := ast.Unparen(call.Fun).(type) {
		case *ast.Ident:
			fn, _ = info.Uses[f].(*types.Func)
		case *ast.SelectorExpr:
			if sel, ok := info.Selections[f]; ok {
				fn, _ = sel.Obj().(*types.Func)
			} else {
				fn, _ = info.Uses[f.Sel].(*types.Func)
			}
		}
		if fn == nil || fn.Pkg() == nil || isStd(fn.Pkg()) || !fn.Pos().IsValid() {
			return true
		}
		if sig, ok := fn.Type().(*types.Signature); ok && sig.Recv() != nil {
			if _, iface := sig.Recv().Type().Underlying().(*types.Interface); iface {
				return true // dynamic dispatch: no static callee
			}
		}
		callee := o.fset.Position(fn.Pos())
		efile, err := filepath.Rel(o.root, callee.Filename)
		if err != nil || strings.HasPrefix(efile, "..") {
			return true // declared outside the module (a dependency)
		}
		line := fmt.Sprintf("#call\t%s:%d\t%s\t%d", efile, callee.Line, cfile, caller.Line)
		if !o.seen[line] {
			o.seen[line] = true
			fmt.Println(line)
		}
		return true
	})
}

func (o *out) sig(def types.Object, ft *ast.FuncType, pos token.Pos, info *types.Info) {
	var s *types.Signature
	if def != nil {
		s, _ = def.Type().(*types.Signature)
	} else if tv, ok := info.Types[ft]; ok {
		s, _ = tv.Type.(*types.Signature)
	}
	if s == nil {
		return
	}
	// compare PARAMETERS only, as the pattern does: `func $F(w http.ResponseWriter,
	// r *http.Request) { ... }` also matches a func returning error (measured),
	// and a method `func (h *H) serve(w, r)` counts too
	for id, want := range sigTypes {
		if types.Identical(s.Params(), want.Params()) && s.Variadic() == want.Variadic() {
			o.emit(id, "decl", pos)
		}
	}
}

// ── facts: the per-project overlay ──────────────────────────────────────────
//
// The pattern engine types a receiver only where its type is WRITTEN in the
// same file (ENGINE-NOTES §9). A variable holding a project function's result,
// a package var declared in another file, or a struct field declared in another
// file is untyped to it. A fact tells the overlay generator (build/overlay.py)
// that, in one package directory, a NAME always denotes a value of a standard
// (or $ORACLE_EXT) type:
//
//	#fact  <kind>  <scope>  <name>  <owner,owner...>
//
// scope is a package directory, or a file (…/x.go) when the name is uniform in
// that file but not across its package.
//
// kind is ident (a variable), field (a struct field, `$X.name`) or method (a
// single-result call, `$X.name(...)`). owners are the std named types EVERY use
// of the name is, or embeds. A name one of whose uses reaches no std owner gets
// none: that agreement is what makes a name-matched rule precise.

// ownersOf lists the std named types t is, or reaches through struct embedding.
func ownersOf(t types.Type, depth int) []string {
	if t == nil {
		return nil
	}
	nt := named(t)
	if nt == nil || depth > 3 {
		return nil
	}
	var out []string
	if isStd(nt.Obj().Pkg()) {
		// and keep walking: a framework type embedding a std one (sqlx.DB
		// embeds *sql.DB, gin.ResponseWriter embeds http.ResponseWriter)
		// has both owners' members
		out = append(out, nt.Obj().Pkg().Path()+"."+nt.Obj().Name())
	}
	switch u := nt.Underlying().(type) {
	case *types.Struct:
		for i := 0; i < u.NumFields(); i++ {
			if f := u.Field(i); f.Embedded() {
				out = append(out, ownersOf(f.Type(), depth+1)...)
			}
		}
	case *types.Interface: // type ResponseRecorder interface { http.ResponseWriter; ... }
		for i := 0; i < u.NumEmbeddeds(); i++ {
			out = append(out, ownersOf(u.EmbeddedType(i), depth+1)...)
		}
	}
	return out
}

// recordFact records one use at package scope AND at file scope, keeping the
// INTERSECTION of the owner sets of all uses: every use of the name reaches
// every owner that survives (`tx` is a *sqlx.Tx here and a *sql.Tx there: both
// reach sql.Tx). A use with no std owner empties it. A name empty across its
// package can still be non-empty within one file; printFacts falls back to that.
func (o *out) recordFact(kind, name string, t types.Type) {
	owners := map[string]bool{}
	for _, ow := range ownersOf(t, 0) {
		owners[ow] = true
	}
	for _, scope := range []string{o.dir, o.fileRel} {
		k := [3]string{scope, kind, name}
		prev, seen := o.facts[k]
		if !seen {
			o.facts[k] = owners
			continue
		}
		both := map[string]bool{}
		for ow := range prev {
			if owners[ow] {
				both[ow] = true
			}
		}
		o.facts[k] = both
	}
}

func (o *out) selectorFact(info *types.Info, n *ast.SelectorExpr) {
	if sel, ok := info.Selections[n]; ok {
		switch sel.Kind() {
		case types.FieldVal:
			o.recordFact("field", n.Sel.Name, sel.Obj().Type())
		case types.MethodVal:
			if s, ok := sel.Obj().Type().(*types.Signature); ok && s.Results().Len() == 1 {
				o.recordFact("method", n.Sel.Name, s.Results().At(0).Type())
			}
		}
		return
	}
	switch obj := info.Uses[n.Sel].(type) {
	case *types.Func: // pkg.Func(...) of any package: `$X.$M(...)` matches it the same way
		if s, ok := obj.Type().(*types.Signature); ok && s.Results().Len() == 1 {
			o.recordFact("method", n.Sel.Name, s.Results().At(0).Type())
		}
	case *types.Var: // identifier.UIDMatcher, a package var of another project package: `$X.$F`
		if obj.Pkg() != nil && obj.Parent() == obj.Pkg().Scope() && !isStd(obj.Pkg()) {
			o.recordFact("field", n.Sel.Name, obj.Type())
		}
	}
}

func (o *out) printFacts() {
	keys := make([][3]string, 0, len(o.facts))
	for k, v := range o.facts {
		if len(v) == 0 {
			continue
		}
		if strings.HasSuffix(k[0], ".go") {
			// file scope: only where the package scope has no fact for it
			if pv := o.facts[[3]string{filepath.Dir(k[0]), k[1], k[2]}]; len(pv) > 0 {
				continue
			}
		}
		keys = append(keys, k)
	}
	sort.Slice(keys, func(i, j int) bool {
		return strings.Join(keys[i][:], "\x00") < strings.Join(keys[j][:], "\x00")
	})
	for _, k := range keys {
		owners := make([]string, 0, len(o.facts[k]))
		for ow := range o.facts[k] {
			owners = append(owners, ow)
		}
		sort.Strings(owners)
		fmt.Printf("#fact\t%s\t%s\t%s\t%s\n", k[1], k[0], k[2], strings.Join(owners, ","))
	}
}

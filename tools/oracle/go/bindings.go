package main

import (
	"encoding/json"
	"fmt"
	"go/ast"
	"go/token"
	"go/types"
	"golang.org/x/tools/go/packages"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

type Span struct {
	File  string `json:"file"`
	Start int    `json:"start"`
	End   int    `json:"end"`
}
type Parameter struct {
	Name   string `json:"name"`
	Kind   string `json:"kind"`
	Source Span   `json:"source"`
}
type Target struct {
	Name       string      `json:"name"`
	Source     Span        `json:"source"`
	Parameters []Parameter `json:"parameters"`
}
type Argument struct {
	Kind   string `json:"kind"`
	Source Span   `json:"source"`
}
type Frame struct {
	Language       string     `json:"language"`
	Backend        string     `json:"backend"`
	Dispatch       string     `json:"dispatch"`
	Receiver       string     `json:"receiver"`
	Call           Span       `json:"call"`
	Arguments      []Argument `json:"arguments"`
	Target         *Target    `json:"target"`
	Gaps           []string   `json:"gaps"`
	ReceiverSource *Span      `json:"receiverSource,omitempty"`
}

func writeBindings(path, root string, pkgs []*packages.Package, errors bool) error {
	targets := map[*types.Func]*Target{}
	span := func(set *token.FileSet, n ast.Node) Span {
		a, b := set.Position(n.Pos()), set.Position(n.End())
		file, _ := filepath.Rel(root, a.Filename)
		return Span{filepath.ToSlash(file), a.Offset, b.Offset}
	}
	for _, pkg := range pkgs {
		for _, file := range pkg.Syntax {
			if strings.HasSuffix(pkg.Fset.Position(file.Pos()).Filename, "_test.go") {
				continue
			}
			for _, d := range file.Decls {
				fn, ok := d.(*ast.FuncDecl)
				if !ok || fn.Body == nil {
					continue
				}
				obj, ok := pkg.TypesInfo.Defs[fn.Name].(*types.Func)
				if !ok {
					continue
				}
				params := []Parameter{}
				for _, field := range fn.Type.Params.List {
					kind := "positional"
					if _, ok := field.Type.(*ast.Ellipsis); ok {
						kind = "variadic"
					}
					if len(field.Names) == 0 {
						if kind == "positional" {
							kind = "unnamed"
						}
						params = append(params, Parameter{"", kind, span(pkg.Fset, field)})
					}
					for _, name := range field.Names {
						params = append(params, Parameter{name.Name, kind, span(pkg.Fset, name)})
					}
				}
				targets[obj] = &Target{obj.FullName(), span(pkg.Fset, fn), params}
			}
		}
	}
	diagnostics := []map[string]interface{}{}
	for _, pkg := range pkgs {
		for _, e := range pkg.Errors {
			var file interface{}
			var line interface{}
			var column interface{}
			parts := strings.Split(e.Pos, ":")
			if len(parts) >= 3 {
				name := strings.Join(parts[:len(parts)-2], ":")
				if rel, err := filepath.Rel(root, name); err == nil && !strings.HasPrefix(rel, "..") {
					file = filepath.ToSlash(rel)
				}
				line, _ = strconv.Atoi(parts[len(parts)-2])
				column, _ = strconv.Atoi(parts[len(parts)-1])
			}
			diagnostics = append(diagnostics, map[string]interface{}{"file": file, "line": line, "column": column, "kind": fmt.Sprint(e.Kind), "message": e.Msg, "position": e.Pos})
		}
	}
	frames := []Frame{}
	for _, pkg := range pkgs {
		for _, file := range pkg.Syntax {
			if strings.HasSuffix(pkg.Fset.Position(file.Pos()).Filename, "_test.go") {
				continue
			}
			ast.Inspect(file, func(n ast.Node) bool {
				call, ok := n.(*ast.CallExpr)
				if !ok {
					return true
				}
				var obj types.Object
				fun := call.Fun
				switch f := fun.(type) {
				case *ast.IndexExpr:
					fun = f.X
				case *ast.IndexListExpr:
					fun = f.X
				}
				switch f := fun.(type) {
				case *ast.Ident:
					obj = pkg.TypesInfo.Uses[f]
				case *ast.SelectorExpr:
					obj = pkg.TypesInfo.Uses[f.Sel]
				}
				var target *Target
				if fn, ok := obj.(*types.Func); ok {
					target = targets[fn]
				}
				gaps := []string{}
				if errors {
					gaps = append(gaps, "compiler-diagnostics-present")
				}
				if target == nil {
					gaps = append(gaps, "callee-is-not-a-direct-project-function-declaration")
				}
				args := []Argument{}
				for i, arg := range call.Args {
					kind := "positional"
					if call.Ellipsis.IsValid() && i == len(call.Args)-1 {
						kind = "spread"
					}
					args = append(args, Argument{kind, span(pkg.Fset, arg)})
				}
				dispatch, receiver := "unresolved", "unresolved"
				var receiverSource *Span
				if target != nil {
					dispatch, receiver = "static-declaration", "none"
				}
				if selected, ok := fun.(*ast.SelectorExpr); ok {
					if selection := pkg.TypesInfo.Selections[selected]; selection != nil {
						source := span(pkg.Fset, selected.X)
						receiverSource = &source
						if target != nil {
							dispatch, receiver = "method-declaration-candidate", "explicit"
							if selection.Kind() == types.MethodExpr {
								receiver = "method-expression"
							}
							gaps = append(gaps, "runtime-receiver-identity-unproven")
						}
					}
				}
				frames = append(frames, Frame{"go", "go-types-symbol", dispatch, receiver, span(pkg.Fset, call), args, target, gaps, receiverSource})
				return true
			})
		}
	}
	data, err := json.Marshal(struct {
		SchemaVersion       int                      `json:"schemaVersion"`
		Language            string                   `json:"language"`
		Frames              []Frame                  `json:"frames"`
		CompilerDiagnostics []map[string]interface{} `json:"compilerDiagnostics"`
	}{1, "go", frames, diagnostics})
	if err != nil {
		return err
	}
	return os.WriteFile(path, data, 0600)
}

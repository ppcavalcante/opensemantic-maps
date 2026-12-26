"""Optional v1 bindings from the existing mypy build; no target execution."""
import ast
import re

from mypy.nodes import FUNC_NO_INFO, MemberExpr, TypeInfo, FuncDef, Decorator
from mypy.util import decode_python_encoding, find_python_encoding
from mypy.types import Instance, get_proper_type
from mypy.traverser import TraverserVisitor


NEWLINE = re.compile(rb"\r\n|\r|\n")                  # the line ends ast counts


def line_starts(data, base=0):
    return [base] + [base + m.end() for m in NEWLINE.finditer(data)]


def read_source(path):
    """-> (text, utf8, raw, encoding, bom): the file decoded as mypy decodes it
    (PEP 263, a UTF-8 BOM stripped), the text's UTF-8 bytes, the file's own bytes"""
    with open(path, "rb") as handle:
        raw = handle.read()
    text = decode_python_encoding(raw)
    bom = 3 if raw.startswith(b"\xef\xbb\xbf") else 0
    return text, text.encode("utf-8"), raw, "utf8" if bom else find_python_encoding(raw)[0], bom


def collect(result, group, diagnostics):
    # ast and mypy columns are UTF-8 bytes of the decoded line: the index works in those
    # offsets, and span() turns them into offsets in the file's own bytes
    starts, function_index, call_index, files = {}, {}, {}, {}
    source_files = {source.path: file for file, source in group.values()}
    group = dict(group)                              # the indexed files; the caller's is unchanged
    for mod, (file, source) in list(group.items()):
        try:
            text, utf8, raw, encoding, bom = read_source(source.path)
            starts[file] = line_starts(utf8)
            raw_starts = line_starts(raw[bom:], bom)
            if utf8 == raw[bom:] and not bom:
                raw_starts = None                    # the offsets are the file's own
            elif len(raw_starts) != len(starts[file]):
                raise ValueError(f"its {encoding} line ends do not match the decoded text's")
            functions, calls = {}, {}
            for node in ast.walk(ast.parse(text, filename=file)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Call)):
                    offset = starts[file][node.lineno - 1] + node.col_offset
                    index = calls if isinstance(node, ast.Call) else functions
                    index.setdefault(offset, []).append(node)
        except (OSError, SyntaxError, UnicodeError, LookupError, ValueError, IndexError) as error:
            # a file mypy read but this indexing cannot: no frames from it, never a crash
            diagnostics.append(f"{file}: not indexed for bindings: {type(error).__name__}: {error}")
            starts.pop(file, None)
            del group[mod]
            continue
        function_index[file], call_index[file] = functions, calls
        files[file] = (utf8, raw_starts, encoding)

    def file_offset(file, line, column):
        offset = starts[file][line - 1] + column
        utf8, raw_starts, encoding = files[file]
        if raw_starts is None:
            return offset
        prefix = utf8[starts[file][line - 1]:offset].decode("utf-8")
        return raw_starts[line - 1] + len(prefix.encode(encoding))

    def span(file, node):
        return {
            "file": file,
            "start": file_offset(file, node.lineno, node.col_offset),
            "end": file_offset(file, node.end_lineno, node.end_col_offset),
        }

    def source_node(file, node, index):
        if node.line < 1 or node.line > len(starts[file]) or node.column < 0:
            raise RuntimeError(f"No exact source anchor at {file}:{node.line}:{node.column}")
        offset = starts[file][node.line - 1] + node.column
        choices = index[file].get(offset, [])
        if (len(choices) > 1 and node.end_line is not None
                and 0 < node.end_line <= len(starts[file]) and node.end_column is not None):
            end = starts[file][node.end_line - 1] + node.end_column
            choices = [choice for choice in choices
                       if starts[file][choice.end_lineno - 1] + choice.end_col_offset == end]
        if len(choices) != 1:
            raise RuntimeError(f"No unique exact source anchor at {file}:{node.line}:{node.column}")
        return choices[0]

    def parameters(file, function):
        out = []
        positional = function.args.posonlyargs + function.args.args
        for index, arg in enumerate(positional):
            kind = "defaulted" if index >= len(positional) - len(function.args.defaults) else "positional"
            out.append({"name": arg.arg, "kind": kind, "source": span(file, arg)})
        if function.args.vararg:
            arg = function.args.vararg
            out.append({"name": arg.arg, "kind": "variadic", "source": span(file, arg)})
        for arg in function.args.kwonlyargs:
            out.append({"name": arg.arg, "kind": "keyword-only", "source": span(file, arg)})
        if function.args.kwarg:
            arg = function.args.kwarg
            out.append({"name": arg.arg, "kind": "variadic", "source": span(file, arg)})
        return out

    definitions, frames = {}, []

    class Definitions(TraverserVisitor):
        def __init__(self, file):
            self.file = file

        def visit_func_def(self, node):
            try:
                source = source_node(self.file, node, function_index)
            except RuntimeError as error:
                diagnostics.append(str(error))
            else:
                definitions[node] = {
                    "name": node.fullname,
                    "source": span(self.file, source),
                    "parameters": parameters(self.file, source),
                }
            super().visit_func_def(node)

    for mod, (file, _) in group.items():
        result.files[mod].accept(Definitions(file))

    class Calls(TraverserVisitor):
        def __init__(self, file):
            self.file = file

        def visit_call_expr(self, node):
            try:
                original = source_node(self.file, node, call_index)
            except RuntimeError as error:
                diagnostics.append(str(error))
                super().visit_call_expr(node)
                return
            symbol = getattr(node.callee, "node", None)
            if isinstance(node.callee, MemberExpr) and symbol is None:
                receiver_type = get_proper_type(result.types.get(node.callee.expr))
                owner = receiver_type.type if isinstance(receiver_type, Instance) else getattr(node.callee.expr, "node", None)
                if isinstance(owner, TypeInfo):
                    symbol = owner.get_method(node.callee.name)
            if isinstance(symbol, Decorator):
                symbol = symbol.func
            target = definitions.get(symbol)
            method = target is not None and isinstance(symbol, FuncDef) and symbol.info is not FUNC_NO_INFO
            # A decorated free function is not promoted to a complete direct binding.
            decorated = isinstance(getattr(node.callee, "node", None), Decorator)
            receiver_source = span(self.file, original.func.value) if isinstance(original.func, ast.Attribute) and (method or target is None) else None
            args = [
                {"kind": "spread" if isinstance(arg, ast.Starred) else "positional",
                 "source": span(self.file, arg)}
                for arg in original.args
            ]
            args += [
                {"kind": "named" if keyword.arg is not None else "spread",
                 "name": keyword.arg, "source": span(self.file, keyword.value)}
                for keyword in original.keywords
            ]
            gaps = ["compiler-diagnostics-present"] if result.errors else []
            if target is None:
                gaps.append("callee-is-not-a-direct-project-function-declaration")
            if method:
                gaps.append("runtime-receiver-identity-unproven")
            if decorated:
                gaps.append("decorator-runtime-identity-unproven")
            frames.append({
                "language": "python", "backend": "mypy-symbol-and-source-ast",
                "dispatch": "method-declaration-candidate" if method else "static-declaration" if target else "unresolved",
                "receiver": ("explicit" if receiver_source else "implicit") if method else "none" if target else "unresolved",
                **({"receiverSource": receiver_source} if receiver_source else {}),
                "call": span(self.file, original), "arguments": args,
                "target": target, "gaps": gaps,
            })
            super().visit_call_expr(node)

    for mod, (file, _) in group.items():
        result.files[mod].accept(Calls(file))
    compiler_diagnostics = []
    for message in result.errors:
        match = re.match(r"^(.*?):(\d+)(?::(\d+))?: (.*)$", message)
        compiler_diagnostics.append({"file": source_files.get(match[1]) if match else None,
            "line": int(match[2]) if match else None,
            "column": int(match[3]) if match and match[3] else None,
            "kind": "mypy", "message": message})
    return frames, compiler_diagnostics

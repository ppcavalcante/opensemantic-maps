#!/usr/bin/env node
// tools/oracle/javascript/jsmap.js — the TypeScript-side resolver of the
// JavaScript/TypeScript map (js-map 03 "tools/oracle/javascript/jsmap.js").
//
//   node jsmap.js oracle --tool DIR --surface FILE [--surface FILE] --root DIR --files LIST --deps DIR
//                        [--paths FILE] [--express {4|5}]
//   node jsmap.js surface --tool DIR --node {22|24|26}
//   node jsmap.js surface --tool DIR --express {4|5} --base FILE   (express-map; see "surface --express")
//   node jsmap.js runtime --tool DIR
//   node jsmap.js anchors --tool DIR --root DIR --files LIST
//   node jsmap.js builtins --tool DIR --surface FILE
//
// builtins prints the --surface ids under globalThis that are language built-ins
// (C102): every declaration of the id's last name lies in the lib.esnext.d.ts
// closure (see "builtins" below); docs/plans/js-map/evidence/feasibility-js.py
// leaves their sites out of its deciding denominator (C99 (4)).
//
// anchors prints every function-like span of the LIST files, the anchors
// tools/feed.py --anchors gives JavaScript/TypeScript points (see "anchors" below).
//
// surface prints one Node line's API (its @types/node and TypeScript's lib) under
// the same id rule as the oracle; runtime prints each built-in module's own
// enumerable exports. build/surface_javascript.py merges them (see "surface" and
// "runtime" below).
//
// oracle prints, for the root files in LIST (paths relative to --root), every
// use whose declaration lies in the pinned @types/node 26.6.4 or TypeScript's
// lib, under its surface id (C40, C60, C61, C63, C67, C72): the 4-column
// contract of tools/recall.py, `#node` and `#typings` first (C54), then every
// other line sorted:
//   <id> <form> <file> <line>       form call, new, read, write, event (C36 (2))
//   #file - <file> 1                a listed file the checker parsed
//   #framework <id> <file> <line>   beside a site whose receiver's type comes from a
//                                   dependency package (C38, C42)
//   #unresolved <specifier> <file> <line>
//                                   a bare specifier neither --paths nor the deps
//                                   resolve (C93), the specifier escaped
//   #literal <id> <file> <line> <i>[,<i>…]
//                                   five columns, beside a call or `new` site: the
//                                   argument positions that hold a string literal
//                                   or a template with no substitution in every
//                                   call of the id on that line (C121, C128 (2));
//                                   tools/recall.py leaves out the sites an entry's
//                                   skip_literal gives no point (C94)
//   #fact <kind> <file> <name> <id>[,<id>…]
//                                   five columns: a receiver's owner chain or a
//                                   callee's one id, for build/overlay_javascript.py
//                                   (C111 (2), see "facts" below); never a line
//   #count <category> <file> <line> refused-path (C49), error-file and
//                                   semantic-file (C64), event-generic (C25),
//                                   unicode-escape (C28), declare-module,
//                                   declare-global, no-default-lib (C24, C52),
//                                   not-in-surface (a pinned declaration the
//                                   id rule cannot name), lib-reference (a
//                                   dropped `/// <reference lib=…>` outside the
//                                   tool root) and qualifier-read (a bare global
//                                   that only qualifies a surface member, C101)
//                                   (C99 (2)), fact-name-skipped (a fact name
//                                   the chain predicate refuses, TJS25); exit 1
//                                   when the program's lib files are not the
//                                   lib.esnext.d.ts closure
//
// With --express {4|5} (express-map C14-C16, C24, C34, C39, C40, C55, C63), the module
// table EXPRESS_MODULES binds `express`, `express-serve-static-core` and the rest of the
// typing closure (imports and `/// <reference types>` alike) to that major's pinned
// copies in the tool package (EXPRESS_SETS); any other copy of a closure package in the
// program, or one with no --express, refuses the run (exit 4, no TSV). The walks that
// decide Node ids treat those declarations as a dependency's, so Node members keep their
// ids and `#framework`; a member Express declares gets an Express id (expressIdRule), a
// site only when a --surface holds it. Added lines:
//   #typings express<N> <digest> - 0  after the Node #typings line: the set's digest
//   #count express-not-in-surface|express-event-generic|express-fact-name-skipped
//                                   the Node categories' counterparts on Express sites
//   #count express-closure          a use of a closure-only package's declaration
//   #count express-augment root|deps <line>
//                                   a corpus augmentation of Express, or a use of a
//                                   member it augments, by the augmentation's origin
// and a `#fact` lists Express owners before the Node types they extend. An Express
// surface (an `express.` id) needs --express (exit 2); a --paths key naming a closure
// module, an @types package or `*` exits 2.
//
// Every mode refuses to start (exit 3) when any variable besides PATH, HOME and
// LANG is set, or on a node
// other than v26.7.0 (C27), and exits 4 unless --tool holds TypeScript 6.0.3
// and the three @types/node copies (C48); TypeScript loads only by absolute
// path under --tool. The checker reads through a jailed CompilerHost: only
// paths whose real path lies under --root, --deps or <tool>/node_modules
// (C23, C49); a content request outside them fails the run (exit 1). Exit 1
// on any other failure, 2 on a usage error; nothing on stdout unless exit 0.
// Callers run it with an allowlisted environment, node by absolute path, the
// repository root as cwd (C55, C74), and write stdout to a temp file renamed
// only on exit 0 (C29).
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const nodeModule = require('node:module');

const NODE_VERSION = 'v26.7.0';
const TS_VERSION = '6.0.3';
const TYPINGS = { '@types/node': '26.6.4', 'types-node-22': '22.20.5', 'types-node-24': '24.19.1' };
// express-map C14, C15, C34, C40: per major, the pinned Express typing closure, each
// @types package at its version, installed as the tool package's alias
// `types-express<N>-<name>` (expressAlias). Express-pinned = a declaration whose real
// path lies in one of the run's major's alias directories (never a name pattern)
const EXPRESS_SETS = {
  4: { '@types/express': '4.17.25', '@types/express-serve-static-core': '4.19.9', '@types/serve-static': '1.15.10',
    '@types/send': '0.17.6', '@types/mime': '1.3.5', '@types/qs': '6.15.1', '@types/body-parser': '1.19.6',
    '@types/connect': '3.4.38', '@types/range-parser': '1.2.7', '@types/http-errors': '2.0.5' },
  5: { '@types/express': '5.0.6', '@types/express-serve-static-core': '5.1.3', '@types/serve-static': '2.2.0',
    '@types/send': '1.2.1', '@types/qs': '6.15.1', '@types/body-parser': '1.19.6', '@types/connect': '3.4.38',
    '@types/range-parser': '1.2.7', '@types/http-errors': '2.0.5' },
};
// C15, C16: the fixed module table, a module name -> the @types package typing it; an
// import of one of these names (from any file) resolves to the run's major's copy
const EXPRESS_MODULES = Object.freeze({
  'express': '@types/express', 'express-serve-static-core': '@types/express-serve-static-core',
  'serve-static': '@types/serve-static', 'send': '@types/send', 'body-parser': '@types/body-parser', 'qs': '@types/qs',
  'range-parser': '@types/range-parser', 'connect': '@types/connect', 'mime': '@types/mime', 'http-errors': '@types/http-errors',
});
// C28: the packages whose declarations are Express ids; the rest of the closure is closure-only
const EXPRESS_OWNING = new Set(['@types/express', '@types/express-serve-static-core']);
const expressAlias = (major, pkg) => `types-express${major}-${pkg.slice('@types/'.length)}`;
// C27, C55: the only variables a caller may pass. Every caller (the Makefile,
// test_jsmap.py, and later surface_javascript.py, feasibility-js.py) sets exactly
// PATH, HOME and LANG; no LC_* is passed, so none is allowed
const ALLOWED_ENV = new Set(['PATH', 'HOME', 'LANG']);
// macOS CoreFoundation sets this one inside node at startup (it is in node's
// process.env even under `env -i`, and absent from /usr/bin/env's): no caller passes it
const PLATFORM_ENV = process.platform === 'darwin' ? new Set(['__CF_USER_TEXT_ENCODING']) : new Set();
const SUBSCRIBE = new Set(['on', 'once', 'addListener', 'prependListener', 'prependOnceListener']);
// express-map C30, C33, C35, C37, C56: the closed shape tags, claimed first, in precedence order
const CLAIMED = ['inline-route', 'typed', 'chain', 'module', 'maker'];
const SHAPES = [...CLAIMED, 'alias', 'wrapper', 'destructured', 'untyped-receiver', 'other'];
// Controls (Cc: C0 and C1, tab, LF and CR included), format characters (Cf: the
// bidi controls U+202A-202E and U+2066-2069, the marks U+200E/U+200F and U+061C,
// the zero-width U+200B-200D, the BOM U+FEFF, …) and the line and paragraph
// separators U+2028/U+2029: a path holding one could forge or disguise a TSV line
// (C28, C53), so it is fatal, never printed
const UNPRINTABLE = /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/u;
const NO_DEFAULT_LIB = /^\/\/\/\s*<reference\s+no-default-lib\s*=\s*(?:'[^']*'|"[^"]*")\s*\/>/;

class Refused extends Error {
  constructor(code, message) { super(message); this.code = code; }
}

// ---- C27: the environment guard, before anything else ------------------------
function guard() {
  const bad = Object.keys(process.env).filter((k) => !ALLOWED_ENV.has(k) && !PLATFORM_ENV.has(k)).sort();
  if (bad.length) throw new Refused(3, `refusing to start: ${bad.join(', ')} set`);
  if (process.version !== NODE_VERSION) throw new Refused(3, `refusing to start: node ${process.version}, want ${NODE_VERSION}`);
}

function parseArgs(argv, known, required) {
  const a = {};
  for (let i = 0; i < argv.length; i += 2) {
    const k = argv[i];
    if (!known.includes(k) || i + 1 >= argv.length || k in a) throw new Refused(2, `usage: bad or repeated argument ${JSON.stringify(k)}`);
    a[k] = argv[i + 1];
  }
  for (const k of required) if (!(k in a)) throw new Refused(2, `usage: ${k} is required`);
  return a;
}

const inside = (p, base) => p === base || p.startsWith(base + path.sep);

// ---- C48: the tool root -------------------------------------------------------
function loadTool(dir, major) {
  let root;
  try { root = fs.realpathSync(dir); } catch { throw new Refused(4, 'the --tool directory does not exist'); }
  const nm = path.join(root, 'node_modules');
  const under = (rel) => {
    let r;
    try { r = fs.realpathSync(path.join(nm, rel)); } catch { throw new Refused(4, `no ${rel} under --tool (make js-tool)`); }
    if (!inside(r, nm)) throw new Refused(4, `${rel} resolves outside --tool`);
    return r;
  };
  const version = (rel) => {
    try { return JSON.parse(fs.readFileSync(path.join(under(rel), 'package.json'), 'utf8')).version; } catch (e) {
      if (e instanceof Refused) throw e;
      throw new Refused(4, `unreadable ${rel}/package.json`);
    }
  };
  // every version is read from package.json first, so a wrong TypeScript is never loaded
  if (version('typescript') !== TS_VERSION) throw new Refused(4, `TypeScript ${version('typescript')} under --tool, want ${TS_VERSION}`);
  for (const [rel, want] of Object.entries(TYPINGS))
    if (version(rel) !== want) throw new Refused(4, `${rel} ${version(rel)} under --tool, want ${want}`);
  const ts = require(path.join(under('typescript'), 'lib', 'typescript.js'));
  if (ts.version !== TS_VERSION) throw new Refused(4, `TypeScript reports ${ts.version}, want ${TS_VERSION}`);
  const typings = Object.fromEntries(Object.keys(TYPINGS).map((rel) => [rel, under(rel)]));
  // express-map C14, C40: with --express, every alias of that major is the pinned
  // package at its version, read from package.json before anything loads it
  let express = null;
  if (major !== undefined) {
    const dirs = new Map(), dirOf = new Map();
    for (const [pkg, want] of Object.entries(EXPRESS_SETS[major])) {
      const rel = expressAlias(major, pkg);
      let meta;
      try { meta = JSON.parse(fs.readFileSync(path.join(under(rel), 'package.json'), 'utf8')); } catch (e) {
        if (e instanceof Refused) throw e;
        throw new Refused(4, `unreadable ${rel}/package.json`);
      }
      if (!meta || meta.name !== pkg || meta.version !== want) throw new Refused(4, `${rel} under --tool is not ${pkg}@${want}`);
      dirs.set(under(rel), pkg);
      dirOf.set(pkg, under(rel));
    }
    express = { major, dirs, dirOf, digest: setDigest(major, dirOf) };
  }
  return { root, nm, ts, typesNode: typings['@types/node'], typings, tsLib: path.join(under('typescript'), 'lib'), express };
}

// express-map C15, C49: the digest the `#typings express<N>` line echoes: sha256 over each
// package of the major's set, by name, as `<name>@<version>` and then each of its files
// (nested node_modules left out), by relative path, as `<path>\t<sha256>`
function setDigest(major, dirOf) {
  const h = crypto.createHash('sha256');
  for (const pkg of Object.keys(EXPRESS_SETS[major]).sort()) {
    const dir = dirOf.get(pkg);
    h.update(`${pkg}@${EXPRESS_SETS[major][pkg]}\n`);
    const files = [];
    const walk = (d, rel) => {
      for (const e of fs.readdirSync(d, { withFileTypes: true })) {
        if (e.name === 'node_modules') continue;
        const r = rel ? `${rel}/${e.name}` : e.name;
        if (e.isDirectory()) walk(path.join(d, e.name), r);
        else if (e.isFile()) files.push(r);
      }
    };
    walk(dir, '');
    for (const r of files.sort()) h.update(`${r}\t${crypto.createHash('sha256').update(fs.readFileSync(path.join(dir, r))).digest('hex')}\n`);
  }
  return h.digest('hex');
}

// ---- the oracle -----------------------------------------------------------------
function readSurface(file) {
  let text;
  try { text = fs.readFileSync(file, 'utf8'); } catch { throw new Refused(1, 'unreadable --surface'); }
  const ids = new Set();
  text.split('\n').forEach((line, i) => {
    if (!line || line.startsWith('#')) return;
    const f = line.split('\t');
    if (f.length !== 5 || !f[0]) throw new Refused(1, `--surface line ${i + 1}: not 5 tab-separated fields`);
    ids.add(f[0]);
  });
  return ids;
}

function realDir(p, what) {
  let r;
  try { r = fs.realpathSync(p); } catch { throw new Refused(1, `unreadable ${what}`); }
  if (!fs.statSync(r).isDirectory()) throw new Refused(1, `${what} is not a directory`);
  return r;
}

// C23, C93: the committed per-corpus workspace map, `{"<package name>": "<file under --root>"}`:
// a bare specifier equal to a key resolves to that file (the workspace package's source
// entry), before the deps. express-map C89: a key may also be `<package name>/*`, its value a
// directory under --root written `<dir>/*`; `<name>/<rest>` then resolves to `<dir>/<rest>`
// (prefixed). -> { files: Map(name -> real path), dirs: Map(name -> real directory) }
const PACKAGE_NAME = /^(@[a-z0-9][a-z0-9._-]*\/)?[A-Za-z0-9][A-Za-z0-9._-]*$/;
// C45: tools/corpus.py's javascript source extensions, never a declaration file
const SOURCE_EXT = ['.js', '.mjs', '.cjs', '.jsx', '.ts', '.mts', '.cts', '.tsx'];
const DECLARATION_EXT = ['.d.ts', '.d.mts', '.d.cts'];
function readPaths(file, root) {
  let doc;
  try { doc = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { throw new Refused(1, '--paths: unreadable or not JSON'); }
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) throw new Refused(1, '--paths: not a JSON object');
  const out = new Map();
  const dirs = new Map();
  for (const [name, rel] of Object.entries(doc)) {
    const prefix = name.endsWith('/*');
    const base = prefix ? name.slice(0, -2) : name;
    // express-map C61 (a), C89: a closure module, a typings package or a wildcard never maps to a
    // corpus file, as a name or as a prefix
    if (name === '*' || name.startsWith('@types/') || Object.hasOwn(EXPRESS_MODULES, base))
      throw new Refused(2, `--paths: ${JSON.stringify(name)} names an Express closure module, an @types package or *`);
    if (!PACKAGE_NAME.test(base)) throw new Refused(1, `--paths: ${JSON.stringify(name)} is not a package name or <package name>/*`);
    if (typeof rel !== 'string' || !rel || path.isAbsolute(rel)) throw new Refused(1, `--paths: ${name}: not a path relative to --root`);
    if (prefix) {
      if (!rel.endsWith('/*')) throw new Refused(1, `--paths: ${name}: a prefix key's value is a directory written <dir>/*`);
      let d;
      try { d = fs.realpathSync(path.resolve(root, rel.slice(0, -2))); } catch { throw new Refused(1, `--paths: ${name}: not a directory under --root`); }
      if (!inside(d, root) || !fs.statSync(d).isDirectory()) throw new Refused(1, `--paths: ${name}: not a directory under --root`);
      dirs.set(base, d);
      continue;
    }
    let r;
    try { r = fs.realpathSync(path.resolve(root, rel)); } catch { throw new Refused(1, `--paths: ${name}: no such file under --root`); }
    if (!inside(r, root) || !fs.statSync(r).isFile()) throw new Refused(1, `--paths: ${name}: not a file under --root`);
    if (!SOURCE_EXT.some((x) => r.endsWith(x)) || DECLARATION_EXT.some((x) => r.endsWith(x))) throw new Refused(1, `--paths: ${name}: not a source file`);
    out.set(name, r);
  }
  return { files: out, dirs };
}

// express-map C89, C90: a specifier under a prefix key -> the real path of its file under
// --root; null when the key matches and no file does; undefined when no key matches. Tried in
// TypeScript's order for an extensionless specifier: `.ts`, `.tsx`, `.d.ts`, then the JS
// extensions, then `index` with each; a declaration file is allowed, only under --root (C90).
const PREFIX_EXT = ['.ts', '.tsx', '.d.ts', '.js', '.jsx', '.mjs', '.cjs'];
function prefixed(spec, dirs, root) {
  const m = /^((?:@[^/]+\/)?[^/@][^/]*)\/(.+)$/.exec(spec);
  if (!m || !dirs.has(m[1])) return undefined;
  const stem = path.join(dirs.get(m[1]), m[2]);
  for (const c of [...PREFIX_EXT.map((x) => stem + x), ...PREFIX_EXT.map((x) => path.join(stem, 'index' + x))]) {
    let r;
    try { r = fs.realpathSync(c); } catch { continue; }
    if (inside(r, root) && fs.statSync(r).isFile()) return r;
  }
  return null;
}

// a corpus-chosen string for a TSV field: every Cc/Cf/Cs/Zl/Zp character (tab, newline and
// a lone surrogate included) as \uXXXX, so it can neither forge a line nor hide its text (C28, C53)
function escapeField(text) {
  return text.replace(/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/gu, (c) => {
    const n = c.codePointAt(0);
    return n > 0xffff ? `\\u{${n.toString(16)}}` : '\\u' + n.toString(16).padStart(4, '0');
  });
}

// LIST (--files): one path per line, relative to --root. -> {roots: Map(real path ->
// LIST line), missing: [LIST lines that do not exist]}. Refused (exit 1): an empty
// line or one with a control or bidi character, a line that is not its own
// normalised path relative to --root, a path whose real path lies
// outside --root, one file listed twice, and a list with no existing file
function readList(file, root) {
  let listText;
  try { listText = fs.readFileSync(file, 'utf8'); } catch { throw new Refused(1, 'unreadable --files'); }
  const listed = listText.split('\n').filter((l, i, all) => !(l === '' && i === all.length - 1));
  const roots = new Map();
  const missing = [];
  for (const line of listed) {
    if (!line || UNPRINTABLE.test(line)) throw new Refused(1, '--files holds an empty line, a control or a bidi character');
    // feed looks a point's file up by this line: `./a`, `a//b`, `a/`, `a/../b` or an
    // absolute path would print a path no point carries (slice 4 code review)
    const canonical = path.relative(root, path.resolve(root, line));
    if (canonical !== line) throw new Refused(1, `listed path ${JSON.stringify(line)} is not canonical (relative to --root, normalised): want ${JSON.stringify(canonical)}`);
    let r;
    try { r = fs.realpathSync(path.resolve(root, line)); } catch { missing.push(line); continue; }
    if (!inside(r, root)) throw new Refused(1, `listed path ${JSON.stringify(line)} resolves outside --root`);
    if (roots.has(r)) throw new Refused(1, `listed path ${JSON.stringify(line)} is the file ${JSON.stringify(roots.get(r))} listed more than once`);
    roots.set(r, line);
  }
  if (roots.size === 0) throw new Refused(1, '--files lists no existing file');   // never report success on zero work
  return { roots, missing };
}

// the oracle's arguments: parseArgs's, with `--surface` given once or twice (the Node
// surface and the Express one, express-map C67) -> {args, surfaces}
function bindingFrames(ts, program, checker, roots, realOf, root) {
  function span(node) {
    const source = node.getSourceFile(),
      text = source.text;
    return {
      file: path.relative(root, source.fileName).split(path.sep).join('/'),
      start: Buffer.byteLength(text.slice(0, node.getStart(source))),
      end: Buffer.byteLength(text.slice(0, node.end)),
    };
  }
  const frames = [];
  const compilerDiagnostics = [...program.getSyntacticDiagnostics(), ...program.getSemanticDiagnostics()];
  const hasDiagnostics = compilerDiagnostics.length > 0;
  for (const source of program.getSourceFiles()) {
    if (!roots.has(realOf(source.fileName))) continue;
    function visit(node) {
      if (ts.isCallExpression(node)) {
        let symbol = checker.getSymbolAtLocation(
          ts.isPropertyAccessExpression(node.expression)
            ? node.expression.name
            : node.expression
        );
        if (symbol?.flags & ts.SymbolFlags.Alias)
          symbol = checker.getAliasedSymbol(symbol);
        const declaration = symbol?.valueDeclaration;
        let target = null,
          gaps = hasDiagnostics ? ['compiler-diagnostics-present'] : [];
        if (
          declaration &&
          (ts.isFunctionDeclaration(declaration) || ts.isMethodDeclaration(declaration)) &&
          declaration.body &&
          roots.has(realOf(declaration.getSourceFile().fileName))
        ) {
          target = {
            name: declaration.name?.text ?? '',
            source: span(declaration),
            parameters: declaration.parameters.map((param) => ({
              name: param.name.getText(),
              kind: param.dotDotDotToken
                ? 'variadic'
                : param.initializer
                  ? 'defaulted'
                  : param.questionToken
                    ? 'optional'
                    : ts.isIdentifier(param.name)
                      ? 'positional'
                      : 'destructured',
              source: span(param),
            })),
          };
        } else gaps.push('callee-is-not-a-direct-project-function-declaration');
        const arguments_ = node.arguments.map((arg) => ({
          kind: ts.isSpreadElement(arg) ? 'spread' : 'positional',
          source: span(arg),
        }));
        const method = target && ts.isMethodDeclaration(declaration);
        const receiverSource = (method || !target) && (ts.isPropertyAccessExpression(node.expression) || ts.isElementAccessExpression(node.expression)) ? span(node.expression.expression) : null;
        if (method) gaps.push('runtime-receiver-identity-unproven');
        frames.push({
          language: 'javascript',
          backend: 'typescript-symbol',
          dispatch: method ? 'method-declaration-candidate' : target ? 'static-declaration' : 'unresolved',
          receiver: method ? (receiverSource ? 'explicit' : 'implicit') : target ? 'none' : 'unresolved',
          ...(receiverSource ? {receiverSource} : {}),
          call: span(node),
          arguments: arguments_,
          target,
          gaps,
        });
      }
      ts.forEachChild(node, visit);
    }
    if (!program.getSyntacticDiagnostics(source).length) visit(source);
  }

  return {frames, compilerDiagnostics: compilerDiagnostics.map(d => {
    const source=d.file, location=source&&d.start!==undefined?source.getLineAndCharacterOfPosition(d.start):null;
    return {file: source&&roots.has(realOf(source.fileName))?path.relative(root,source.fileName).split(path.sep).join('/'):null, line:location?location.line+1:null,column:location?location.character+1:null,kind:String(d.code),message:ts.flattenDiagnosticMessageText(d.messageText,'\n')};
  })};
}

function oracleArgs(argv) {
  const surfaces = [];
  const rest = [];
  for (let i = 0; i < argv.length; i += 2) {
    if (argv[i] === '--surface' && i + 1 < argv.length) {
      if (surfaces.length === 2) throw new Refused(2, 'usage: bad or repeated argument "--surface"');
      surfaces.push(argv[i + 1]);
    } else rest.push(...argv.slice(i, i + 2));
  }
  const a = parseArgs(rest, ['--tool', '--root', '--files', '--deps', '--paths', '--express', '--bindings'], ['--tool', '--root', '--files', '--deps']);
  if (!surfaces.length) throw new Refused(2, 'usage: --surface is required');
  if ('--express' in a && !Object.hasOwn(EXPRESS_SETS, a['--express'])) throw new Refused(2, 'usage: --express is one of 4, 5');
  return { a, surfaces };
}

function oracle(argv) {
  const { a, surfaces } = oracleArgs(argv);
  const tool = loadTool(a['--tool'], '--express' in a ? Number(a['--express']) : undefined);
  const { ts } = tool;
  const ex = tool.express;
  const root = realDir(a['--root'], '--root');
  const deps = realDir(a['--deps'], '--deps');
  const surface = new Set(surfaces.flatMap((f) => [...readSurface(f)]));
  // C15: an Express surface needs the major its ids were read from
  if (!ex && [...surface].some((id) => id.startsWith('express.'))) throw new Refused(2, 'usage: an Express surface needs --express');
  // C111 (8)(a): an owner with surface rows, the id before a row's last name
  const owners = new Set([...surface].filter((id) => id.includes('.')).map((id) => id.slice(0, id.lastIndexOf('.'))));
  const workspace = '--paths' in a ? readPaths(a['--paths'], root) : { files: new Map(), dirs: new Map() };
  const { roots, missing } = readList(a['--files'], root);

  // -- the jail (C23, C49) --
  const jail = [root, deps, tool.nm];
  const ancestors = new Set();
  for (const j of jail) for (let d = path.dirname(j); ; d = path.dirname(d)) { ancestors.add(d); if (d === path.dirname(d)) break; }
  const realCache = new Map();
  const realOf = (p) => {
    p = path.resolve(p);
    if (realCache.has(p)) return realCache.get(p);
    let r;
    try { r = fs.realpathSync.native(p); } catch { const d = path.dirname(p); r = d === p ? p : path.join(realOf(d), path.basename(p)); }
    realCache.set(p, r);
    return r;
  };
  const allowed = (p) => { const r = realOf(p); return jail.some((j) => inside(r, j)); };
  // express-map C14: the @types package of the run's major whose alias directory holds
  // real path `r` (its own nested node_modules left out), else null
  const expressOf = (r) => {
    if (ex) for (const [dir, pkg] of ex.dirs) if (inside(r, dir) && !inside(r, path.join(dir, 'node_modules'))) return pkg;
    return null;
  };
  // an ancestor of a jail root, its package.json, or anything under its node_modules
  const upwardWalk = (r) => {
    if (ancestors.has(r)) return true;
    if (path.basename(r) === 'package.json' && ancestors.has(path.dirname(r))) return true;
    for (let d = r; d !== path.dirname(d); d = path.dirname(d))
      if (path.basename(d) === 'node_modules' && ancestors.has(path.dirname(d))) return true;
    return false;
  };
  const counts = [];                // [category, file, line]
  const refusedPathSeen = new Set();
  const refusedReads = [];
  let context = null;               // {file, line}: the import being resolved
  const probe = (p) => {
    if (allowed(p)) return true;
    // TypeScript's upward walks (package.json scope, node_modules, @types) pass
    // through the ancestors of the jail roots: no search past an allowed root
    // (C49), so they are answered "absent" and not counted (a count would
    // depend on how deep the checkout is)
    const r = realOf(p);
    if (upwardWalk(r)) return false;
    const key = context ? `${context.file}\t${context.line}` : `-\t0\t${r}`;
    if (!refusedPathSeen.has(key)) {
      refusedPathSeen.add(key);
      counts.push(context ? ['refused-path', context.file, context.line] : ['refused-path', '-', 0]);
    }
    return false;
  };
  const read = (p) => {
    if (allowed(p)) return true;
    refusedReads.push(realOf(p));
    return false;
  };

  const options = {
    allowJs: true, checkJs: true, noEmit: true, strict: false,
    lib: ['lib.esnext.d.ts'], types: ['node'], typeRoots: [path.join(tool.nm, '@types')],
    module: ts.ModuleKind.NodeNext, moduleResolution: ts.ModuleResolutionKind.NodeNext,
    target: ts.ScriptTarget.ESNext, maxNodeModuleJsDepth: 0, resolveJsonModule: false,
    libReplacement: false,          // C99 (2)(a): a lib name never resolves to a package
  };
  // C99 (2)(a): a `/// <reference lib=…>` in a file outside the tool root adds no
  // lib (verdaccio's deps bring lib.dom, which turns Node's globals into DOM ids).
  // The parsed directive is dropped, never refused, so it raises no `refused-*`
  // and no diagnostic, and is counted where it stands
  const libRefSeen = new Set();
  const dropLibReferences = (p, sf) => {
    const real = realOf(p);
    // an Express-pinned file is a dependency's here (express-map C34): its lib references dropped
    if (!sf || (inside(real, tool.root) && !expressOf(real)) || !(sf.libReferenceDirectives || []).length) return sf;
    const file = display(real);
    for (const d of sf.libReferenceDirectives) {
      const line = sf.getLineAndCharacterOfPosition(d.pos).line + 1;
      if (libRefSeen.has(`${file}\t${line}`)) continue;
      libRefSeen.add(`${file}\t${line}`);
      counts.push(['lib-reference', file, line]);
    }
    sf.libReferenceDirectives = [];
    return sf;
  };
  const base = ts.createCompilerHost(options, true);
  const host = {
    ...base,
    getCurrentDirectory: () => process.cwd(),
    getDefaultLibLocation: () => tool.tsLib,
    getDefaultLibFileName: () => path.join(tool.tsLib, 'lib.esnext.d.ts'),
    fileExists: (p) => probe(p) && base.fileExists(p),
    directoryExists: (p) => probe(p) && base.directoryExists(p),
    getDirectories: (p) => (probe(p) ? base.getDirectories(p) : []),
    realpath: (p) => (probe(p) ? base.realpath(p) : p),
    readFile: (p) => (read(p) ? base.readFile(p) : undefined),
    getSourceFile: (p, ...rest) => (read(p) ? dropLibReferences(p, base.getSourceFile(p, ...rest)) : undefined),
    writeFile: () => { throw new Error('writeFile under noEmit'); },
  };
  delete host.trace;
  // a bare specifier: only under one node_modules directory, never above it (C49)
  const bareHost = (nm) => {
    const ok = (p) => inside(realOf(p), nm);
    return {
      ...host,
      fileExists: (p) => ok(p) && host.fileExists(p),
      directoryExists: (p) => ok(p) && host.directoryExists(p),
      getDirectories: (p) => (ok(p) ? host.getDirectories(p) : []),
    };
  };
  const depsNm = path.join(deps, 'node_modules');
  const bareHosts = new Map([[tool.nm, bareHost(tool.nm)], [depsNm, bareHost(depsNm)]]);
  const unresolved = new Map();     // C93: LIST line -> `#unresolved\t<specifier>\t<file>\t<line>` lines, root files only (C53)
  host.resolveModuleNameLiterals = (literals, containingFile, redirected, opts, containingSourceFile) =>
    literals.map((lit) => {
      const spec = lit.text;
      const sf = containingSourceFile;
      const from = realOf(containingFile);
      context = { file: display(from), line: lineOf(sf, lit) };
      try {
        if (nodeModule.isBuiltin(spec)) return { resolvedModule: undefined };   // the ambient typings
        const mode = ts.getModeForUsageLocation(sf, lit, opts);
        // express-map C15: a name of the module table resolves to the run's major's copy
        if (ex && Object.hasOwn(EXPRESS_MODULES, spec) && ex.dirOf.has(EXPRESS_MODULES[spec]))
          return ts.resolveModuleName(expressAlias(ex.major, EXPRESS_MODULES[spec]), path.join(tool.nm, '__jsmap__.ts'),
            opts, bareHosts.get(tool.nm), undefined, redirected, mode);
        if (spec.startsWith('.') || path.isAbsolute(spec))
          return ts.resolveModuleName(spec, containingFile, opts, host, undefined, redirected, mode);
        const ofTool = inside(from, tool.nm);
        if (!ofTool && workspace.files.has(spec)) {        // C93: a workspace package's source entry
          const file = workspace.files.get(spec);
          return { resolvedModule: { resolvedFileName: file, extension: ts.extensionFromPath(file), isExternalLibraryImport: false } };
        }
        // C89: a subpath under a prefix key is that directory's source file, or unresolved (never the deps')
        const sub = ofTool ? undefined : prefixed(spec, workspace.dirs, root);
        if (sub) return { resolvedModule: { resolvedFileName: sub, extension: ts.extensionFromPath(sub), isExternalLibraryImport: false } };
        const nm = ofTool || /^@types\/node(\/|$)/.test(spec) ? tool.nm : depsNm;
        const r = sub === null ? { resolvedModule: undefined }
          : ts.resolveModuleName(spec, path.join(path.dirname(nm), '__jsmap__.ts'), opts, bareHosts.get(nm), undefined, redirected, mode);
        if (!r.resolvedModule && roots.has(from)) {
          const file = roots.get(from);
          if (!unresolved.has(file)) unresolved.set(file, new Set());
          unresolved.get(file).add(`#unresolved\t${escapeField(spec)}\t${file}\t${context.line}`);
        }
        return r;
      } finally {
        context = null;
      }
    });
  // express-map C15: a `/// <reference types="…"/>` of a module-table name (@types/express
  // holds two) binds to the run's major's copy too, never to a copy the tool package's
  // typeRoots or a corpus holds; every other name resolves as TypeScript resolves it
  const expressModule = (spec) => {
    const r = ts.resolveModuleName(expressAlias(ex.major, EXPRESS_MODULES[spec]), path.join(tool.nm, '__jsmap__.ts'),
      options, bareHosts.get(tool.nm));
    return r.resolvedModule;
  };
  if (ex)
    host.resolveTypeReferenceDirectiveReferences = (refs, containingFile, redirected, opts, containingSourceFile) =>
      refs.map((r) => {
        const name = typeof r === 'string' ? r : r.fileName.toLowerCase();
        const mode = typeof r === 'string' || !containingSourceFile ? undefined : ts.getModeForFileReference(r, containingSourceFile.impliedNodeFormat);
        if (Object.hasOwn(EXPRESS_MODULES, name) && ex.dirOf.has(EXPRESS_MODULES[name])) {
          const m = expressModule(name);
          return { resolvedTypeReferenceDirective: m && { primary: false, resolvedFileName: m.resolvedFileName,
            packageId: m.packageId, isExternalLibraryImport: true } };
        }
        return ts.resolveTypeReferenceDirective(name, containingFile, opts, host, redirected, undefined, mode);
      });
  // the <file> column of a path: its LIST line, else relative to --root or --deps
  const display = (real) => {
    let shown = '-';
    if (roots.has(real)) shown = roots.get(real);
    else if (inside(real, root)) shown = path.relative(root, real);
    else if (inside(real, deps)) shown = '<deps>/' + path.relative(deps, real);
    else if (expressOf(real)) shown = `<express${ex.major}>/${expressOf(real)}/${path.relative(ex.dirOf.get(expressOf(real)), real)}`;
    if (UNPRINTABLE.test(shown)) throw new Refused(1, `a path in the program holds a control or bidi character: ${shown}`);
    return shown;
  };
  const lineOf = (sf, node) => sf.getLineAndCharacterOfPosition(node.getStart(sf)).line + 1;

  const program = ts.createProgram([...roots.keys()], options, host);
  if (refusedReads.length)
    throw new Refused(1, `refused-read: ${refusedReads.length} content request(s) outside --root, --deps and the tool (${[...new Set(refusedReads)].sort().join(', ')})`);

  // -- C24: one typings root, the expected lib --
  const files = program.getSourceFiles();
  // -- express-map C14, C15: every package of the Express closure in the program is the
  // run's major's pinned copy, one copy each; any other copy refuses the run (exit 4) --
  checkExpressSet(files, realOf, ex);
  const typingsRoots = new Set();
  for (const sf of files) {
    const m = /^(.*\/node_modules\/(?:@types\/node|types-node-\d+))\//.exec(realOf(sf.fileName));
    if (m) typingsRoots.add(m[1]);
  }
  if (typingsRoots.size !== 1 || !typingsRoots.has(tool.typesNode))
    throw new Refused(1, `${typingsRoots.size} @types/node root(s) in the program, want exactly the pinned one`);
  if (!files.some((sf) => realOf(sf.fileName) === path.join(tool.tsLib, 'lib.esnext.d.ts')))
    throw new Refused(1, 'lib.esnext.d.ts is not in the program');
  // C99 (2)(a): the program's lib files (the ones TypeScript loaded as libs, and any
  // file under TypeScript's lib directory), by real path, are exactly the closure
  const closure = libClosure(ts, tool.tsLib);
  const libs = new Set(files.filter((sf) => program.isSourceFileDefaultLibrary(sf) || inside(realOf(sf.fileName), tool.tsLib))
    .map((sf) => realOf(sf.fileName)));
  const extra = [...libs].filter((r) => !closure.has(r)), absent = [...closure].filter((r) => !libs.has(r));
  if (extra.length || absent.length)
    throw new Refused(1, `the program's lib files are not the lib.esnext.d.ts closure: extra ${extra.map((r) => path.basename(r)).sort().join(', ') || '-'}; absent ${absent.map((r) => path.basename(r)).sort().join(', ') || '-'}`);

  const checker = program.getTypeChecker();
  const pinnedCache = new Map();
  // C24, narrowed by C99 (2)(a): the pinned @types/node, and the lib closure by real path
  const pinnedFile = (sf) => {
    if (!pinnedCache.has(sf)) { const r = realOf(sf.fileName); pinnedCache.set(sf, inside(r, tool.typesNode) || closure.has(r)); }
    return pinnedCache.get(sf);
  };
  const ids = idRule(ts, checker, program, pinnedFile);
  const depsCache = new Map();
  // a dependency's declaration: under --deps, or Express-pinned (express-map C24, C34:
  // every walk that decides a Node id treats the Express typings as a dependency's)
  const fromDeps = (sf) => {
    if (!depsCache.has(sf)) { const r = realOf(sf.fileName); depsCache.set(sf, inside(r, deps) || !!expressOf(r)); }
    return depsCache.get(sf);
  };
  // express-map: the Express id rule, with --express only
  const exPkgCache = new Map();
  const expressPkg = (sf) => {
    if (!exPkgCache.has(sf)) exPkgCache.set(sf, expressOf(realOf(sf.fileName)));
    return exPkgCache.get(sf);
  };
  const exr = ex ? expressIdRule(ts, checker, expressPkg, ids.pinned, (sf) => inside(realOf(sf.fileName), deps), surface) : null;

  // -- C24, C52: augmentations outside the pinned set --
  for (const sf of files) {
    // an Express-pinned file is counted as a dependency's (express-map C34)
    if (pinnedFile(sf) || (inside(realOf(sf.fileName), tool.nm) && !expressOf(realOf(sf.fileName)))) continue;
    const file = display(realOf(sf.fileName));
    for (const c of ts.getLeadingCommentRanges(sf.text, 0) || [])
      if (NO_DEFAULT_LIB.test(sf.text.slice(c.pos, c.end))) counts.push(['no-default-lib', file, sf.getLineAndCharacterOfPosition(c.pos).line + 1]);
    // express-map C16, C55: a corpus augmentation of `express`, `express-serve-static-core`
    // or the global `Express` namespace, by origin (root files or deps)
    const corpus = ex && !expressOf(realOf(sf.fileName));
    const origin = inside(realOf(sf.fileName), deps) ? 'deps' : 'root';
    // `namespace Express` inside `declare global`, or at the top level of a script file (no
    // import or export), where it is global too (slice 1 security review)
    const inGlobal = (n) => n.parent && ((ts.isModuleBlock(n.parent) && ts.isGlobalScopeAugmentation(n.parent.parent))
      || (ts.isSourceFile(n.parent) && !ts.isExternalModule(n.parent)));
    const walk = (n) => {
      if (ts.isModuleDeclaration(n)) {
        if (ts.isGlobalScopeAugmentation(n)) counts.push(['declare-global', file, lineOf(sf, n)]);
        else if (ts.isStringLiteral(n.name) && nodeModule.isBuiltin(n.name.text)) counts.push(['declare-module', file, lineOf(sf, n)]);
        if (corpus && ((ts.isStringLiteral(n.name) && Object.hasOwn(EXPRESS_MODULES, n.name.text) && EXPRESS_OWNING.has(EXPRESS_MODULES[n.name.text]))
            || (ts.isIdentifier(n.name) && n.name.text === 'Express' && inGlobal(n)))) counts.push(['express-augment', origin, lineOf(sf, n)]);
      }
      if (ts.isSourceFile(n) || ts.isModuleDeclaration(n) || ts.isModuleBlock(n)) ts.forEachChild(n, walk);
    };
    walk(sf);
  }

  // -- the root files --
  const out = new Set();
  for (const line of missing) counts.push(['error-file', line, 1]);
  for (const [real, file] of roots) {
    const sf = program.getSourceFile(real);
    if (!sf) { counts.push(['error-file', file, 1]); continue; }
    const minLine = (ds) => Math.min(...ds.map((d) => (d.file && d.start !== undefined ? d.file.getLineAndCharacterOfPosition(d.start).line + 1 : 1)));
    const syn = program.getSyntacticDiagnostics(sf);
    if (syn.length) { counts.push(['error-file', file, minLine(syn)]); continue; }
    out.add(`#file\t-\t${file}\t1`);
    const sem = program.getSemanticDiagnostics(sf);
    if (sem.length) counts.push(['semantic-file', file, minLine(sem)]);
    const found = sitesOf(ts, checker, sf, ids, surface, counts, file, lineOf, fromDeps, exr);
    const literal = new Map();      // `<id>\t<line>` -> the positions literal in every call or `new` there
    const shapes = new Map();       // express-map C56: a site line -> its tag, the first of SHAPES among its uses
    for (const [id, form, node, escaped, framework, , lits, , shape] of found) {
      const key = `${id}\t${form}\t${file}\t${lineOf(sf, node)}`;
      const had = shapes.get(key);
      shapes.set(key, had && (!shape || SHAPES.indexOf(had) < SHAPES.indexOf(shape)) ? had : shape || had || null);
      if (framework) out.add(`#framework\t${id}\t${file}\t${lineOf(sf, node)}`);
      if (escaped) counts.push(['unicode-escape', file, lineOf(sf, node)]);
      if (lits) {
        const key = `${id}\t${lineOf(sf, node)}`;
        literal.set(key, literal.has(key) ? literal.get(key).filter((i) => lits.includes(i)) : lits);
      }
    }
    for (const [key, shape] of shapes) out.add(shape ? `${key}\tshape=${shape}` : key);
    // a site is per line: a mark only where every call of the id on the line has the literal
    for (const [key, lits] of literal) {
      const [id, line] = key.split('\t');
      if (lits.length) out.add(`#literal\t${id}\t${file}\t${line}\t${lits.join(',')}`);
    }
    for (const line of factsOf(ts, checker, sf, ids, surface, owners, found, counts, file, lineOf, exr)) out.add(line);
  }
  // an error file prints its count alone (C64): no #unresolved from its partial imports
  const errorFiles = new Set(counts.filter((c) => c[0] === 'error-file').map((c) => c[1]));
  const unresolvedLines = [...unresolved].filter(([file]) => !errorFiles.has(file)).flatMap(([, lines]) => [...lines]);
  const body = [...out, ...unresolvedLines, ...counts.map((c) => `#count\t${c[0]}\t${c[1]}\t${c[2]}`)].sort();
  if (a['--bindings']) fs.writeFileSync(a['--bindings'], JSON.stringify({schemaVersion: 1, language: 'javascript', ...bindingFrames(ts, program, checker, roots, realOf, root)}));
  const typesVersion = JSON.parse(fs.readFileSync(path.join(tool.typesNode, 'package.json'), 'utf8')).version;
  const expressTypings = ex ? [`#typings\texpress${ex.major} ${ex.digest}\t-\t0`] : [];
  return [`#node\t${process.version}\t-\t0`, `#typings\t${ts.version}/${typesVersion}\t-\t0`, ...expressTypings, ...body].join('\n') + '\n';
}

// express-map C14, C15: every package of the Express closure among `files` is the run's
// major's pinned copy (`ex`, null without --express), one copy each; any other copy, or
// a closure package with no --express, refuses the run (exit 4, no output)
function checkExpressSet(files, realOf, ex) {
  const closureNames = new Set(Object.values(EXPRESS_MODULES));
  const packageOf = new Map();          // package directory -> its package.json, or null
  const loaded = new Map();             // closure package -> Map(directory -> version)
  for (const sf of files) {
    const m = /^(.*\/node_modules\/(?:@[^/]+\/)?[^/]+)\//.exec(realOf(sf.fileName));
    if (!m) continue;
    if (!packageOf.has(m[1])) {
      let meta = null;
      try { meta = JSON.parse(fs.readFileSync(path.join(m[1], 'package.json'), 'utf8')); } catch { meta = null; }
      packageOf.set(m[1], meta && typeof meta === 'object' && typeof meta.name === 'string' ? meta : null);
    }
    const meta = packageOf.get(m[1]);
    if (!meta || !closureNames.has(meta.name)) continue;
    if (!loaded.has(meta.name)) loaded.set(meta.name, new Map());
    loaded.get(meta.name).set(m[1], String(meta.version));
  }
  for (const [pkg, dirs] of loaded) {
    if (dirs.size > 1) throw new Refused(4, `${dirs.size} copies of ${pkg} in the program, want the pinned one (express-map C14)`);
    const [[dir, version]] = dirs;
    if (!ex) throw new Refused(4, `${pkg}@${version} in the program with no --express (express-map C14, C15)`);
    if (ex.dirOf.get(pkg) !== dir || EXPRESS_SETS[ex.major][pkg] !== version)
      throw new Refused(4, `${pkg}@${version} in the program is not the pinned express${ex.major} copy (express-map C14, C15)`);
  }
}

// C99 (2)(a): lib.esnext.d.ts and every lib its `/// <reference lib=…>` lines reach,
// as TypeScript names them (ts.libMap), by real path under the tool's lib directory
function libClosure(ts, tsLib) {
  const out = new Set();
  const todo = ['lib.esnext.d.ts'];
  while (todo.length) {
    const name = todo.pop();
    let real, text;
    try { real = fs.realpathSync(path.join(tsLib, name)); text = fs.readFileSync(real, 'utf8'); } catch {
      throw new Refused(1, `${name} is not in the tool's TypeScript lib`);
    }
    if (!inside(real, tsLib)) throw new Refused(1, `${name} resolves outside the tool's TypeScript lib`);
    if (out.has(real)) continue;
    out.add(real);
    for (const ref of ts.preProcessFile(text, true, true).libReferenceDirectives) {
      const file = ts.libMap.get(ref.fileName.toLowerCase());
      if (!file) throw new Refused(1, `${name}: unknown lib ${JSON.stringify(ref.fileName)}`);
      todo.push(file);
    }
  }
  return out;
}

// ---- builtins (C102, C99 (4)) ------------------------------------------------------
// The --surface ids under globalThis that are language built-ins, sorted, one per
// line. The program is the oracle's own with no corpus file: the pinned @types/node
// 26.6.4 and the lib.esnext.d.ts closure, read only under the tool. An id's head is
// the global its first name resolves to; each further name is a member of the symbol
// before it: a namespace export, a property of its declared (instance) type, or a
// property of its value's type, inherited ones included, matched by its encoded name
// (C40). An id is a built-in when the symbols its last name reaches (the head itself
// for a one-segment id) have declarations and every one of them lies, by real path,
// in the closure. A name that reaches nothing (an `event:` key, a stale id) makes no
// built-in, so the id stays in feasibility's deciding denominator.
function builtins(argv) {
  const a = parseArgs(argv, ['--tool', '--surface'], ['--tool', '--surface']);
  const tool = loadTool(a['--tool']);
  const { ts } = tool;
  const SF = ts.SymbolFlags;
  const ids = [...readSurface(a['--surface'])].filter((id) => id.startsWith('globalThis.'));
  if (!ids.length) throw new Refused(1, '--surface holds no globalThis id');
  const options = {
    noEmit: true, strict: false, lib: ['lib.esnext.d.ts'], types: ['node'], typeRoots: [path.join(tool.nm, '@types')],
    module: ts.ModuleKind.NodeNext, moduleResolution: ts.ModuleResolutionKind.NodeNext,
    target: ts.ScriptTarget.ESNext, resolveJsonModule: false, libReplacement: false,
  };
  const realOf = (p) => { try { return fs.realpathSync.native(p); } catch { return path.resolve(p); } };
  const ok = (p) => inside(realOf(p), tool.nm);
  const ROOT_FILE = path.join(tool.nm, '__jsmap_builtins__.ts');     // a virtual root: no corpus file
  const ROOT_TEXT = 'export {};\n';
  const refusedReads = [];
  const read = (p) => { if (ok(p)) return true; refusedReads.push(realOf(p)); return false; };
  const base = ts.createCompilerHost(options, true);
  const host = {
    ...base,
    getCurrentDirectory: () => tool.root,
    getDefaultLibLocation: () => tool.tsLib,
    getDefaultLibFileName: () => path.join(tool.tsLib, 'lib.esnext.d.ts'),
    fileExists: (p) => p === ROOT_FILE || (ok(p) && base.fileExists(p)),
    directoryExists: (p) => ok(p) && base.directoryExists(p),
    getDirectories: (p) => (ok(p) ? base.getDirectories(p) : []),
    realpath: (p) => (ok(p) ? base.realpath(p) : p),
    readFile: (p) => (p === ROOT_FILE ? ROOT_TEXT : read(p) ? base.readFile(p) : undefined),
    getSourceFile: (p, ...rest) => (p === ROOT_FILE ? ts.createSourceFile(p, ROOT_TEXT, ts.ScriptTarget.ESNext, true)
      : read(p) ? base.getSourceFile(p, ...rest) : undefined),
    writeFile: () => { throw new Error('writeFile under noEmit'); },
  };
  delete host.trace;
  const program = ts.createProgram([ROOT_FILE], options, host);
  if (refusedReads.length) throw new Refused(1, `refused-read: ${[...new Set(refusedReads)].sort().join(', ')} outside the tool`);
  // the oracle's checks: exactly the pinned typings root, and the lib files are the closure
  const files = program.getSourceFiles();
  const typingsRoots = new Set();
  for (const sf of files) {
    const m = /^(.*\/node_modules\/(?:@types\/node|types-node-\d+))\//.exec(realOf(sf.fileName));
    if (m) typingsRoots.add(m[1]);
  }
  if (typingsRoots.size !== 1 || !typingsRoots.has(tool.typesNode))
    throw new Refused(1, `${typingsRoots.size} @types/node root(s) in the program, want exactly the pinned one`);
  const closure = libClosure(ts, tool.tsLib);
  const libs = new Set(files.filter((sf) => program.isSourceFileDefaultLibrary(sf) || inside(realOf(sf.fileName), tool.tsLib))
    .map((sf) => realOf(sf.fileName)));
  if (libs.size !== closure.size || [...closure].some((r) => !libs.has(r)))
    throw new Refused(1, "the program's lib files are not the lib.esnext.d.ts closure");

  const checker = program.getTypeChecker();
  const resolve = (s) => (s && s.flags & SF.Alias ? checker.getAliasedSymbol(s) : s);
  const members = (sym, name) => {
    const out = new Set();
    const props = [];
    if (sym.flags & (SF.Namespace | SF.Module)) props.push(...checker.getExportsOfModule(sym));
    if (sym.flags & (SF.Class | SF.Interface)) props.push(...checker.getPropertiesOfType(checker.getDeclaredTypeOfSymbol(sym)));
    if (sym.flags & SF.Value) props.push(...checker.getPropertiesOfType(checker.getTypeOfSymbol(sym)));
    for (const p of props) if (encodeKey(p.name) === name) out.add(resolve(p));
    return [...out];
  };
  const fileCache = new Map();
  const inClosure = (d) => {
    const sf = d.getSourceFile();
    if (!fileCache.has(sf)) fileCache.set(sf, closure.has(realOf(sf.fileName)));
    return fileCache.get(sf);
  };
  const out = [];
  for (const id of ids) {
    const [head, ...rest] = id.split('.').slice(1);
    const h = resolve(checker.resolveName(head, undefined, SF.Value | SF.Type | SF.Namespace, false));
    let syms = h && encodeKey(h.name) === head ? [h] : [];
    for (const name of rest) syms = syms.flatMap((s) => members(s, name));
    const decls = syms.flatMap((s) => s.declarations || []);
    if (decls.length && decls.every(inClosure)) out.push(id);
  }
  return out.sort().map((id) => id + '\n').join('');
}

// ---- the id rule (C40, C60, C61, C67, C72) --------------------------------------
function idRule(ts, checker, program, pinnedFile) {
  const K = ts.SyntaxKind;
  const pinned = (d) => d && pinnedFile(d.getSourceFile());
  const resolve = (s) => (s && s.flags & ts.SymbolFlags.Alias ? checker.getAliasedSymbol(s) : s);
  const strip = (m) => m.replace(/^node:/, '');
  // a name in an id, percent-encoded outside [A-Za-z0-9_$-] as an event key is (C40), so a
  // string-literal member name (`":authority"`, `".js"`, `"$&"`) never splits or globs an id
  const nameOf = (d) => (d.name && (ts.isIdentifier(d.name) || ts.isStringLiteral(d.name) || ts.isPrivateIdentifier(d.name) || ts.isNumericLiteral(d.name)) ? encodeKey(d.name.text) : null);
  // the name a module exports as itself: `export = X`, or `export default X` (22/24's
  // `const cluster: Cluster; export default cluster;`, which 26 spells `export =`)
  const exportEquals = (m) => {
    for (const st of (m.body && m.body.statements) || [])
      if (ts.isExportAssignment(st) && ts.isIdentifier(st.expression)) return st.expression.text;
    return null;
  };
  // the module and the namespace chain that enclose `d` (C40)
  const container = (d) => {
    const names = [];
    let mod = 'globalThis', exportEq = null;
    for (let p = d.parent; p; p = p.parent) {
      if (!ts.isModuleDeclaration(p)) continue;
      if (ts.isGlobalScopeAugmentation(p)) break;
      if (ts.isStringLiteral(p.name)) { mod = strip(p.name.text); exportEq = exportEquals(p); break; }
      names.unshift(p.name.text);
    }
    return { mod, names, exportEq };
  };
  const pathId = (d, name) => {
    const { mod, names, exportEq } = container(d);
    names.push(name);
    if (exportEq && names.length > 1 && names[0] === exportEq) names.shift();   // C60
    return `${mod}.${names.join('.')}`;
  };
  // C60: a var that is its module's `export =` target (22's `const path: path.PlatformPath`,
  // 26's `var cluster: cluster.Cluster`) is the module object itself: its id is the bare
  // module name, never a row or a site, and the members of its type are `<module>.<member>`
  const moduleObject = (d) => {
    if (!ts.isVariableDeclaration(d) || !ts.isIdentifier(d.name)) return false;
    const { mod, names, exportEq } = container(d);
    return mod !== 'globalThis' && names.length === 0 && exportEq === d.name.text;
  };
  // C60: a static member of the module's `export =` class is a module-level export
  const elidedStatic = (d) => {
    const o = d.parent;
    if (!o || !ts.isClassDeclaration(o) || !o.name || !(ts.getCombinedModifierFlags(d) & ts.ModifierFlags.Static)) return false;
    const { names, exportEq } = container(o);
    return names.length === 0 && exportEq === o.name.text;
  };
  // C67 (1): interface symbol -> the var declarations it types
  let varIndex = null;
  const soleVar = (sym) => {
    if (!varIndex) {
      varIndex = new Map();
      const walk = (n) => {
        if (ts.isVariableDeclaration(n) && n.type && ts.isTypeReferenceNode(n.type)) {
          const s = resolve(checker.getSymbolAtLocation(ts.isQualifiedName(n.type.typeName) ? n.type.typeName.right : n.type.typeName));
          if (s) { if (!varIndex.has(s)) varIndex.set(s, []); varIndex.get(s).push(n); }
        }
        ts.forEachChild(n, walk);
      };
      for (const sf of program.getSourceFiles()) if (pinnedFile(sf)) walk(sf);
    }
    const v = varIndex.get(sym);
    return v && v.length === 1 ? v[0] : null;
  };
  // C67 (2): a global `var X: typeof M.X` (or the non-DOM branch of a conditional) aliases M.X
  const aliasTarget = (d) => {
    if (!ts.isVariableDeclaration(d) || !d.type || container(d).mod !== 'globalThis') return null;
    let t = d.type;
    if (ts.isConditionalTypeNode(t)) t = t.falseType;
    if (!ts.isTypeQueryNode(t)) return null;
    const e = t.exprName;
    const s = resolve(checker.getSymbolAtLocation(ts.isQualifiedName(e) ? e.right : e));
    return s && s.declarations && s.declarations.some(pinned) && !s.declarations.includes(d) ? s : null;
  };
  const RANK = { [K.ClassDeclaration]: 0, [K.VariableDeclaration]: 1, [K.InterfaceDeclaration]: 2 };
  const symCache = new Map();
  const ofSymbol = (sym) => {
    sym = resolve(sym);
    if (!sym || !sym.declarations) return null;
    if (symCache.has(sym)) return symCache.get(sym);
    const decls = sym.declarations.filter(pinned).sort((x, y) => (RANK[x.kind] ?? 3) - (RANK[y.kind] ?? 3));
    symCache.set(sym, null);
    const id = decls.length ? ofDecl(decls[0]) : null;
    symCache.set(sym, id);
    return id;
  };
  const isMemberOwner = (o) => o && (ts.isClassDeclaration(o) || ts.isInterfaceDeclaration(o) || ts.isTypeLiteralNode(o));
  const ofOwner = (o) => {
    if (ts.isClassDeclaration(o)) return o.name ? pathId(o, o.name.text) : null;
    if (ts.isInterfaceDeclaration(o)) {
      const v = soleVar(resolve(checker.getSymbolAtLocation(o.name)));
      return v ? ofDecl(v) : pathId(o, o.name.text);
    }
    if (ts.isTypeLiteralNode(o)) {
      const p = o.parent;
      if (p && p.type === o && (ts.isVariableDeclaration(p) || ts.isPropertySignature(p) || ts.isPropertyDeclaration(p) || ts.isTypeAliasDeclaration(p))) return ofDecl(p);
    }
    return null;
  };
  const ofDecl = (d) => {
    if (ts.isConstructorDeclaration(d)) return ofOwner(d.parent);
    if (ts.isCallSignatureDeclaration(d) || ts.isConstructSignatureDeclaration(d)) return isMemberOwner(d.parent) ? ofOwner(d.parent) : null;
    if (ts.isFunctionTypeNode(d) || ts.isConstructorTypeNode(d)) {
      const p = d.parent;
      return p && p.type === d && (ts.isVariableDeclaration(p) || ts.isPropertySignature(p) || ts.isPropertyDeclaration(p)) ? ofDecl(p) : null;
    }
    if (ts.isVariableDeclaration(d)) {
      if (moduleObject(d)) return container(d).mod;
      const t = aliasTarget(d);
      if (t) return ofSymbol(t);
    }
    if (ts.isInterfaceDeclaration(d)) return ofOwner(d);
    const name = nameOf(d);
    if (name === null) return null;
    if (isMemberOwner(d.parent)) {
      const o = d.parent;
      if (elidedStatic(d)) return `${container(o).mod}.${name}`;   // C60: a static of the export= class
      const oid = ofOwner(o);
      return oid ? `${oid}.${name}` : null;
    }
    if (ts.isEnumMember(d)) { const e = ofDecl(d.parent); return e ? `${e}.${name}` : null; }
    return pathId(d, name);
  };
  return { pinned, resolve, ofSymbol, ofDecl, ofOwner, isMemberOwner, soleVar, aliasTarget, moduleObject, elidedStatic };
}

// ---- Express ids (express-map C6, C16, C24, C28, C34, C55, C63, C64) -----------------
// With --express, a member Express declares and does not redeclare over a Node member
// (C117's `redeclared` keeps those Node's) is named from its Express-pinned declarations
// in a surface-owning package (EXPRESS_OWNING): `express.<Name>` for an interface, a
// class, a function or a variable, wherever it is declared (core's top level,
// @types/express's `namespace e`, and the global `Express` namespace core augments, which
// so folds into the row of its name, C64); `express.<Owner>.<member>` for a member of a
// named interface or class, the owner being the nearest Express type on the receiver's
// chain with that row in the surface, else the declaring one. The module's `export =`
// function is the module object `express`: no site (C60's rule). A use is a site only
// when its id is in a --surface (the fixture surface until slice 2, C78 (1)); else it is
// counted `express-not-in-surface`. A symbol with a corpus declaration beside the pinned
// ones (root files and deps alike, C55) is counted `express-augment root|deps`, never a
// site; one with closure-only pinned declarations `express-closure` (C28).
function expressIdRule(ts, checker, pkgOf, nodePinned, inDeps, surface) {
  const pinned = (d) => !!pkgOf(d.getSourceFile());
  const owning = (d) => EXPRESS_OWNING.has(pkgOf(d.getSourceFile()));
  const named = (o) => (ts.isInterfaceDeclaration(o) || ts.isClassDeclaration(o)) && o.name ? `express.${encodeKey(o.name.text)}` : null;
  const exportEquals = (sf) => {
    for (const st of sf.statements) if (ts.isExportAssignment(st) && st.isExportEquals && ts.isIdentifier(st.expression)) return st.expression.text;
    return null;
  };
  const ofDecl = (d) => {
    if (!owning(d)) return null;
    if (ts.isInterfaceDeclaration(d) || ts.isClassDeclaration(d)) return named(d);
    if (!d.name || !(ts.isIdentifier(d.name) || ts.isStringLiteral(d.name))) return null;
    const name = encodeKey(d.name.text);
    const p = d.parent;
    if (p && (ts.isInterfaceDeclaration(p) || ts.isClassDeclaration(p))) { const o = named(p); return o && `${o}.${name}`; }
    if (!(ts.isFunctionDeclaration(d) || ts.isVariableDeclaration(d))) return null;
    const statement = ts.isVariableDeclaration(d) ? d.parent && d.parent.parent : d;
    if (statement && ts.isSourceFile(statement.parent) && exportEquals(statement.parent) === d.name.text) return 'express';
    return `express.${name}`;
  };
  // the Express owner id of a type's symbol: an interface or class Express declares
  const ownerOf = (s) => {
    for (const d of (s && s.declarations) || []) if (owning(d)) { const o = named(d); if (o) return o; }
    return null;
  };
  const memberId = (decls, name, recvType) => {
    const queue = recvType ? [recvType] : [];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & ts.TypeFlags.Intersection) { queue.push(...t.types); continue; }
      const oid = ownerOf(t.getSymbol());
      if (oid && surface.has(`${oid}.${encodeKey(name)}`)) return `${oid}.${encodeKey(name)}`;
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    return ofDecl(decls[0]);
  };
  // -> null (not an Express symbol), {kind: 'closure'}, {kind: 'augment', origin}, or {kind: 'site', decls}
  const classify = (s) => {
    const ds = (s && s.declarations) || [];
    const pin = ds.filter(pinned);
    if (!pin.length) return null;
    if (!pin.some(owning)) return { kind: 'closure' };
    const corpus = ds.filter((d) => !pinned(d) && !nodePinned(d));
    if (corpus.length) return { kind: 'augment', origin: corpus.some((d) => !inDeps(d.getSourceFile())) ? 'root' : 'deps' };
    return { kind: 'site', decls: pin.filter(owning) };
  };
  // the nearest interface or class around a declaration, for an Express event's owner
  const enclosingOwner = (d) => {
    for (let p = d; p; p = p.parent) if (ts.isInterfaceDeclaration(p) || ts.isClassDeclaration(p)) return owning(p) ? named(p) : null;
    return null;
  };
  return { pkgOf, pinned, owning, ofDecl, ownerOf, memberId, classify, enclosingOwner };
}

// ---- sites (C25, C32, C36 (2), C63) ---------------------------------------------
// C38, C42: a site reached through a receiver whose type comes from a dependency
// package (verdaccio's Express `req` extends http.IncomingMessage) is also printed as
// `#framework`: the receiver's type, its union or intersection members and its base
// types, up to the first Node (pinned) type, include one declared under --deps
function sitesOf(ts, checker, sf, ids, surface, counts, file, lineOf, fromDeps, exr) {
  const K = ts.SyntaxKind;
  const found = [];
  const fwCache = new Map();
  const viaDeps = (t0) => {
    if (!t0) return false;
    if (fwCache.has(t0)) return fwCache.get(t0);
    const queue = [t0];
    const seen = new Set();
    let hit = false;
    for (let i = 0; i < queue.length && i < 200 && !hit; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & (ts.TypeFlags.Union | ts.TypeFlags.Intersection)) { queue.push(...t.types); continue; }
      const decls = (t.getSymbol() && t.getSymbol().declarations) || [];
      if (decls.some(ids.pinned)) continue;                // a Node type: its bases are Node's
      if (decls.some((d) => fromDeps(d.getSourceFile()))) hit = true;
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    fwCache.set(t0, hit);
    return hit;
  };
  const SIG = new Set([K.CallSignature, K.ConstructSignature, K.FunctionType, K.ConstructorType]);
  const VALUE = ts.SymbolFlags.Property | ts.SymbolFlags.Variable | ts.SymbolFlags.Accessor;
  const escaped = (n) => n.getText(sf).includes('\\u');
  // C63: the nearest Node type on the receiver's apparent type with a surface row
  const typeOf = (node) => checker.getApparentType(checker.getTypeAtLocation(node));
  const inherited = (recvType, decl, member) => {
    const declOwner = ids.ofOwner(decl.parent);
    const queue = [recvType];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & ts.TypeFlags.Intersection) { queue.push(...t.types); continue; }
      const s = t.getSymbol();
      const oid = s && s.declarations && s.declarations.some(ids.pinned) ? ids.ofSymbol(s) : null;
      if (oid) {
        if (oid === declOwner) return null;
        const id = `${oid}.${encodeKey(member)}`;
        if (surface.has(id)) return id;
      }
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    return null;
  };
  // C32: ten Node classes (net.Server, ChildProcess, readline.Interface, …) declare
  // their events only as `interface X extends InternalEventEmitter<XEventMap>`. A
  // member declared on that generic interface belongs to the nearest pinned type on
  // the receiver's apparent type whose heritage clause instantiates it, so one
  // class's events never merge with another's under events.InternalEventEmitter.
  const instantiator = (recvType, owner) => {
    const target = ids.resolve(checker.getSymbolAtLocation(owner.name));
    const queue = [recvType];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & ts.TypeFlags.Intersection) { queue.push(...t.types); continue; }
      const s = t.getSymbol();
      for (const d of (s && s.declarations) || []) {
        if (!ids.pinned(d) || !(ts.isClassDeclaration(d) || ts.isInterfaceDeclaration(d))) continue;
        for (const h of d.heritageClauses || [])
          for (const e of h.types)
            if (ids.resolve(checker.getSymbolAtLocation(e.expression)) === target) return ids.ofSymbol(s);
      }
      const tt = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (tt.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(tt));
    }
    return null;
  };
  // the owner id of a member reached through `receiver` (C32 for the internal emitter)
  const ownerVia = (recvType, decl) => {
    const owner = ids.ofOwner(decl.parent);
    // no single instantiating class (a union receiver, an untyped one): no id is built
    // on the generic owner; the caller counts the use instead
    if (owner === INTERNAL_EMITTER) return instantiator(recvType, decl.parent);
    return owner;
  };
  // the id of member `name` (declared by `decl`) reached on a receiver of type `recvType`
  const memberId = (decl, name, recvType) => {
    if (ids.isMemberOwner(decl.parent)) {
      const viaReceiver = inherited(recvType, decl, name);
      if (viaReceiver) return viaReceiver;
      if (ids.ofOwner(decl.parent) === INTERNAL_EMITTER) {
        const owner = ownerVia(recvType, decl);
        return owner ? `${owner}.${encodeKey(name)}` : null;         // null: counted not-in-surface
      }
    }
    return ids.ofDecl(decl);
  };
  const isCallee = (n) => {
    let p = n.parent, c = n;
    while (p && ts.isParenthesizedExpression(p)) { c = p; p = p.parent; }
    return p && (ts.isCallExpression(p) || ts.isNewExpression(p)) && p.expression === c;
  };
  const forms = (n) => {
    const p = n.parent;
    if (ts.isBinaryExpression(p) && p.left === n && ts.isAssignmentOperator(p.operatorToken.kind))
      return p.operatorToken.kind === K.EqualsToken ? ['write'] : ['read', 'write'];
    if ((ts.isPrefixUnaryExpression(p) || ts.isPostfixUnaryExpression(p)) && (p.operator === K.PlusPlusToken || p.operator === K.MinusMinusToken))
      return ['read', 'write'];
    return ['read'];
  };
  // C117: a member signature (no body) of an interface declared under --deps, its
  // symbol's one declaration, takes the member of the same name on the nearest Node
  // (pinned) type of the receiver's chain (C63's order: intersection members, then
  // base types). The Node member's own declaration decides the id and the membership
  // (C24). A class member, a type-literal member, a member declared twice and a
  // corpus-declared member get undefined. `flags`: the kinds the Node member may be
  const redeclared = (s, recvType, name, flags) => {
    const ds = s && s.declarations;
    if (!ds || ds.length !== 1 || !recvType) return undefined;
    const d = ds[0];
    if (!(ts.isPropertySignature(d) || ts.isMethodSignature(d)) || !d.parent || !ts.isInterfaceDeclaration(d.parent)
        || !fromDeps(d.getSourceFile())) return undefined;
    const queue = [recvType];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & ts.TypeFlags.Intersection) { queue.push(...t.types); continue; }
      const ts0 = t.getSymbol();
      if (ts0 && ts0.declarations && ts0.declarations.some(ids.pinned)) {
        const m = ids.resolve(checker.getPropertyOfType(t, name));
        const nd = m && m.flags & flags && m.declarations && m.declarations.find(ids.pinned);
        if (nd) return nd;
        continue;                                         // a Node type: its bases are Node's
      }
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    return undefined;
  };
  // the pinned declaration of value property `name` of type `t` (or the Node member a
  // --deps interface redeclares, C117), or undefined
  const pinnedValue = (t, name) => {
    const s = ids.resolve(checker.getPropertyOfType(t, name));
    if (!s || !(s.flags & VALUE) || !s.declarations) return undefined;
    return s.declarations.find(ids.pinned) || redeclared(s, t, name, VALUE);
  };
  // the apparent type an object binding pattern destructures, or null
  const patternType = (pattern) => {
    const p = pattern.parent;
    if (ts.isVariableDeclaration(p) && p.initializer) return typeOf(p.initializer);
    // `for (const { env } of xs)`: the checker types the pattern itself with the
    // element type (the declaration node gives `any`; measured on an array and a Set)
    if (ts.isVariableDeclaration(p) && ts.isForOfStatement(p.parent.parent) && p.parent.parent.initializer === p.parent)
      return typeOf(pattern);
    if (ts.isParameter(p)) return typeOf(p);
    if (ts.isBindingElement(p) && ts.isObjectBindingPattern(p.parent)) {
      const outer = patternType(p.parent);
      const key = p.propertyName || p.name;
      const prop = outer && (ts.isIdentifier(key) || ts.isStringLiteral(key)) && checker.getPropertyOfType(outer, key.text);
      return prop ? checker.getApparentType(checker.getTypeOfSymbolAtLocation(prop, p)) : null;
    }
    return null;
  };
  // the apparent type an object literal destructures as an assignment target
  // (`({ argv } = process)`, nested ones included), or null
  const targetType = (obj) => {
    const p = obj.parent;
    if (ts.isBinaryExpression(p) && p.left === obj && p.operatorToken.kind === K.EqualsToken) return typeOf(p.right);
    if (ts.isPropertyAssignment(p) && p.initializer === obj && ts.isObjectLiteralExpression(p.parent)) {
      const outer = targetType(p.parent);
      const prop = outer && (ts.isIdentifier(p.name) || ts.isStringLiteral(p.name)) && checker.getPropertyOfType(outer, p.name.text);
      return prop ? checker.getApparentType(checker.getTypeOfSymbolAtLocation(prop, p)) : null;
    }
    return null;
  };
  // recv: the receiver's type, for a member reached through one; subject: the
  // receiver expression or the callee identifier a `#fact` may name (C111 (8)(b))
  // lits: for a call or `new`, the positions of its literal arguments (C128 (2))
  const emit = (id, form, node, esc, recv, subject, lits) => {
    if (id === null) { counts.push(['not-in-surface', file, lineOf(sf, node)]); return; }
    if (!id.includes('.')) return;                 // a module object (C60): not a site
    found.push([id, form, node, esc, viaDeps(recv), subject || null, lits || null, false, shapeOf(node, subject, false, recv)]);
  };
  // express-map: a use of symbol `s` (member `name` on a receiver of type `recvType`, if
  // any) that Express declares, in each of `formsOf`; -> true when it was Express's (a
  // site or an `express-*` count), false when Express declares nothing of it. An Express
  // site is never `#framework` (C24: that mark stays the Node sites')
  const expressUse = (s, name, recvType, node, formsOf, subject, lits) => {
    const c = exr && exr.classify(s);
    if (!c) return false;
    const line = lineOf(sf, node);
    if (c.kind === 'closure') counts.push(['express-closure', file, line]);
    else if (c.kind === 'augment') counts.push(['express-augment', c.origin, line]);
    else {
      const id = exr.memberId(c.decls, name, recvType);
      if (id === 'express') return true;                   // the module object (C60): not a site
      if (id === null || !surface.has(id)) counts.push(['express-not-in-surface', file, line]);
      else for (const f of formsOf) found.push([id, f, node, escaped(node), false, subject || null, lits || null, true, shapeOf(node, subject, true)]);
    }
    return true;
  };
  // express-map C63: a property read through an index signature Express declares
  // (core's ParamsDictionary) names no member: counted, never a Node category
  const expressIndexRead = (t, node) => {
    for (const info of (exr && t ? checker.getIndexInfosOfType(t) : [])) {
      const p = info.declaration && exr.pkgOf(info.declaration.getSourceFile());
      if (p) { counts.push([EXPRESS_OWNING.has(p) ? 'express-not-in-surface' : 'express-closure', file, lineOf(sf, node)]); return; }
    }
  };
  // C121, C128 (2): the argument positions holding a string literal or a template
  // with no substitution, the arguments C94's `"..."` matches
  const literals = (n) => (n.arguments || []).flatMap((a, i) => (ts.isStringLiteralLike(a) ? [i] : []));
  const receiver = (node) => (node ? { kind: 'receiver', node } : null);
  // C99 (2)(d), C101: the receivers of member accesses whose id is a surface id. The
  // visit reaches a member access before its receiver, so a bare global (`Buffer` in
  // `Buffer.from(x)`) is known to be such a qualifier when its own turn comes
  const qualifiers = new Set();
  const qualifiedBy = (recvNode, id) => {
    if (id && surface.has(id)) qualifiers.add(ts.skipParentheses(recvNode));
    return id;
  };
  const qualifierSeen = new Set();
  // C99 (2)(c), refining C63: the id of `new X(…)` is the class X names, not the class
  // whose constructor the signature resolves to (`new PassThrough()` resolves to
  // Transform's). X a Node class or constructor value: its own id. X a corpus class
  // (or a value of one): the nearest Node class with a surface row on the type it
  // constructs. Either id comes from a pinned declaration, so membership is decided
  // on it (TJS20). null: neither, and the signature decides as for a call
  const constructed = (n, nameNode) => {
    const s = ids.resolve(checker.getSymbolAtLocation(nameNode));
    if (!s || !s.declarations) return null;
    if (s.declarations.some(ids.pinned)) return ids.ofSymbol(s);
    const queue = [checker.getTypeAtLocation(n)];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & ts.TypeFlags.Intersection) { queue.push(...t.types); continue; }
      const ts0 = t.getSymbol();
      const oid = ts0 && ts0.declarations && ts0.declarations.some(ids.pinned) ? ids.ofSymbol(ts0) : null;
      if (oid && surface.has(oid)) return oid;
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    return null;
  };
  // -- express-map C30, C33, C35, C37, C56: the shape of an Express site, from the checker's
  // binding of its receiver, never from a name. Claimed: inline-route (a parameter of a
  // function literal passed where an Express signature takes a handler, on a claimed
  // receiver; on an unclaimed one untyped-receiver), typed (a parameter annotated with an
  // Express type through an import of express or express-serve-static-core, an
  // intersection member included), chain (a member of a call's result whose receiver is
  // claimed), module (an import or require of express, or a member of one) and maker (a
  // value an Express maker made: express(), express.Router(), a named Router()).
  // Unclaimed: alias (a project type naming an Express type), wrapper (an unannotated
  // parameter of a function literal another call takes), destructured, untyped-receiver,
  // other. A site meeting several criteria takes the first of SHAPES --
  const shapeCache = new Map();
  const skip = (e) => { while (e && (ts.isParenthesizedExpression(e) || ts.isNonNullExpression(e))) e = e.expression; return e; };
  const EXPRESS_SPECS = new Set(['express', 'express-serve-static-core']);
  const requireOf = (e) => {
    e = skip(e);
    return !!e && ts.isCallExpression(e) && ts.isIdentifier(e.expression) && e.expression.text === 'require' && e.arguments.length === 1
      && ts.isStringLiteralLike(e.arguments[0]) && EXPRESS_SPECS.has(e.arguments[0].text);
  };
  // an identifier bound by an import, import-equals or require of express or core (whole or a member)
  const moduleBinding = (id) => {
    const s = checker.getSymbolAtLocation(id);
    for (const d of (s && s.declarations) || []) {
      const imp = ts.isImportSpecifier(d) ? d.parent.parent.parent : ts.isNamespaceImport(d) ? d.parent.parent : ts.isImportClause(d) ? d.parent : null;
      if (imp && ts.isImportDeclaration(imp) && ts.isStringLiteral(imp.moduleSpecifier) && EXPRESS_SPECS.has(imp.moduleSpecifier.text)) return true;
      if (ts.isImportEqualsDeclaration(d) && ts.isExternalModuleReference(d.moduleReference) && ts.isStringLiteral(d.moduleReference.expression)
          && EXPRESS_SPECS.has(d.moduleReference.expression.text)) return true;
      let v = d;
      while (v && (ts.isBindingElement(v) || ts.isObjectBindingPattern(v) || ts.isArrayBindingPattern(v))) v = v.parent;
      if (v && ts.isVariableDeclaration(v) && v.initializer && (requireOf(v.initializer)
          || (ts.isPropertyAccessExpression(skip(v.initializer)) && requireOf(skip(v.initializer).expression)))) return true;
    }
    return false;
  };
  // an Express type on t's chain (unions, intersections, base types)
  const expressTyped = (t0) => {
    const queue = [t0];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & (ts.TypeFlags.Union | ts.TypeFlags.Intersection)) { queue.push(...t.types); continue; }
      if (((t.getSymbol() && t.getSymbol().declarations) || []).some(exr.owning)) return true;
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    return false;
  };
  // express(), express.Router(), Router(): the call resolves to the module's function or Router
  const maker = (e) => {
    e = skip(e);
    if (!e || !ts.isCallExpression(e)) return false;
    let sig;
    try { sig = checker.getResolvedSignature(e); } catch { sig = undefined; }
    const id = sig && sig.declaration && exr.ofDecl(sig.declaration);
    return id === 'express' || id === 'express.Router';
  };
  const annotation = (tn) => {
    while (tn && ts.isParenthesizedTypeNode(tn)) tn = tn.type;
    if (!tn) return 'other';
    if (ts.isIntersectionTypeNode(tn)) {
      const parts = tn.types.map(annotation);
      return parts.includes('typed') ? 'typed' : parts.includes('alias') ? 'alias' : 'other';
    }
    if (!ts.isTypeReferenceNode(tn)) return 'other';
    let head = tn.typeName;
    while (ts.isQualifiedName(head)) head = head.left;
    const s = ids.resolve(checker.getSymbolAtLocation(ts.isQualifiedName(tn.typeName) ? tn.typeName.right : tn.typeName));
    const owned = ((s && s.declarations) || []).some(exr.owning);
    if (owned) return moduleBinding(head) ? 'typed' : 'other';
    return expressTyped(checker.getTypeFromTypeNode(tn)) ? 'alias' : 'other';
  };
  const handlerId = (t) => (t && t.getSymbol() && exr.ownerOf(t.getSymbol())) || '-';
  // the call a function literal is an argument of, and its index there, or null
  const callOf = (fn) => {
    let c = fn;
    while (c.parent && ts.isParenthesizedExpression(c.parent)) c = c.parent;
    const call = c.parent;
    return call && (ts.isCallExpression(call) || ts.isNewExpression(call)) && (call.arguments || []).includes(c)
      ? { call, index: call.arguments.indexOf(c) } : null;
  };
  // inline-route or untyped-receiver for a handler literal an Express signature takes, else null
  const inline = (fn) => {
    const at = callOf(fn);
    if (!at || !ts.isCallExpression(at.call)) return null;
    let sig;
    try { sig = checker.getResolvedSignature(at.call); } catch { sig = undefined; }
    if (!sig || !sig.declaration || !exr.owning(sig.declaration) || !sig.parameters.length) return null;
    const last = sig.parameters.length - 1;
    const p = sig.parameters[Math.min(at.index, last)];
    const rest = !!(p.valueDeclaration && ts.isParameter(p.valueDeclaration) && p.valueDeclaration.dotDotDotToken);
    if (at.index > last && !rest) return null;
    let t = checker.getTypeOfSymbol(p);
    if (rest) t = checker.isArrayType(t) ? checker.getTypeArguments(t)[0] : null;
    if (!expressHandlers(ts, checker, t, exr.owning, handlerId).length) return null;
    const callee = skip(at.call.expression);
    return ts.isPropertyAccessExpression(callee) && CLAIMED.includes(shapeOfExpr(callee.expression)) ? 'inline-route' : 'untyped-receiver';
  };
  const shapeOfParam = (p) => {
    const tags = [];
    if (p.type) tags.push(annotation(p.type));
    const fn = p.parent;
    const lit = fn && (ts.isArrowFunction(fn) || ts.isFunctionExpression(fn));
    const inl = lit ? inline(fn) : null;
    if (inl) tags.push(inl);
    else if (lit && !p.type && callOf(fn)) tags.push('wrapper');
    return SHAPES.find((x) => tags.includes(x)) || 'other';
  };
  const shapeOfExpr = (e0) => {
    const e = skip(e0);
    if (!e) return 'other';
    if (shapeCache.has(e)) return shapeCache.get(e);
    shapeCache.set(e, 'other');                     // a cycle through a declaration ends here
    let tag = 'other';
    if (ts.isIdentifier(e)) {
      if (moduleBinding(e)) tag = 'module';
      else {
        const s = checker.getSymbolAtLocation(e);
        const d = s && (s.valueDeclaration || (s.declarations || [])[0]);
        if (d && ts.isParameter(d) && ts.isIdentifier(d.name)) tag = shapeOfParam(d);
        else if (d && ts.isBindingElement(d)) tag = 'destructured';
        else if (d && ts.isVariableDeclaration(d) && maker(d.initializer)) tag = 'maker';
      }
    } else if (ts.isCallExpression(e)) {
      const callee = skip(e.expression);
      if (maker(e)) tag = 'maker';
      else if (ts.isPropertyAccessExpression(callee)) {
        const h = shapeOfExpr(callee.expression);
        tag = CLAIMED.includes(h) && h !== 'module' ? 'chain' : h;
      }
    } else if (ts.isPropertyAccessExpression(e)) {
      tag = shapeOfExpr(e.expression) === 'module' ? 'module' : 'other';
    }
    shapeCache.set(e, tag);
    return tag;
  };
  // a site's tag: every Express site has one; a Node site only when its receiver's
  // apparent type (or the destructured value's) holds an Express type (C36, C37)
  const shapeOf = (node, subject, isExpress, recvType) => {
    if (!exr) return null;
    const p = node.parent;
    const destr = ts.isBindingElement(p) || ((ts.isPropertyAssignment(p) || ts.isShorthandPropertyAssignment(p)) && p.name === node);
    if (!isExpress) {
      if (destr) return recvType && expressTyped(recvType) ? 'destructured' : null;
      return subject && subject.kind === 'receiver' && expressTyped(typeOf(subject.node)) ? shapeOfExpr(subject.node) : null;
    }
    if (destr) return 'destructured';
    return subject ? shapeOfExpr(subject.node) : 'other';
  };
  const visit = (n) => {
    if (ts.isCallExpression(n) || ts.isNewExpression(n)) {
      let sig;
      try { sig = checker.getResolvedSignature(n); } catch { sig = undefined; }
      let d = sig && sig.declaration;
      const d0 = d;                                       // the declaration the checker resolved
      const callee = ts.skipParentheses(n.expression);
      // `recv.name(…)` and `recv['name'](…)` reach a member the same way
      const acc = ts.isPropertyAccessExpression(callee) ? { name: callee.name.text, node: callee.name, recv: callee.expression }
        : ts.isElementAccessExpression(callee) && ts.isStringLiteralLike(callee.argumentExpression)
          ? { name: callee.argumentExpression.text, node: callee.argumentExpression, recv: callee.expression } : null;
      // C117: a --deps interface's method signature over a Node method is that method
      if (d && !ids.pinned(d) && acc && ts.isCallExpression(n))
        d = redeclared(ids.resolve(checker.getSymbolAtLocation(acc.node)), typeOf(acc.recv), acc.name, ts.SymbolFlags.Method) || d;
      const nameNode = acc ? acc.node : callee;
      const named = ts.isNewExpression(n) ? constructed(n, nameNode) : null;
      // C38, C42: the receiver, or else the type constructed, decides `#framework`: a
      // class declared under --deps whose chain reaches a Node class is a framework site
      if (named) emit(acc ? qualifiedBy(acc.recv, named) : named, 'new', nameNode, escaped(nameNode),
        acc && viaDeps(typeOf(acc.recv)) ? typeOf(acc.recv) : checker.getTypeAtLocation(n), receiver(acc && acc.recv),
        literals(n));
      else if (d && ids.pinned(d)) {
        const form = ts.isNewExpression(n) ? 'new' : 'call';
        let id;
        if (SIG.has(d.kind)) {
          const s = checker.getSymbolAtLocation(nameNode);
          id = (s && ids.ofSymbol(s)) || ids.ofDecl(d);                 // C61
        } else if (acc && !ts.isConstructorDeclaration(d)) {
          id = memberId(d, acc.name, typeOf(acc.recv));
        } else {
          id = ids.ofDecl(d);
        }
        const recv = acc ? typeOf(acc.recv) : undefined;
        if (acc) qualifiedBy(acc.recv, id);
        const subject = acc ? receiver(acc.recv)
          : form === 'call' && ts.isIdentifier(callee) ? { kind: 'call', node: callee } : null;
        emit(id, form, nameNode, escaped(nameNode), recv, subject, literals(n));
        if (ts.isCallExpression(n) && acc && SUBSCRIBE.has(acc.name) && ids.isMemberOwner(d.parent) && sig.parameters.length) {
          if (exr && d0 && exr.pinned(d0)) {
            // express-map C63: a subscription signature Express declares (core's `on:
            // (event: "mount", …)`) gives an Express event for a literal key, else a count
            const arg = n.arguments[0];
            const owner = exr.enclosingOwner(d0);
            if (arg && ts.isStringLiteralLike(arg) && owner) {
              const id = `${owner}.event:${encodeKey(arg.text)}`;
              if (surface.has(id)) found.push([id, 'event', nameNode, false, false, subject, null, true, shapeOf(nameNode, subject, true)]);
              else counts.push(['express-not-in-surface', file, lineOf(sf, nameNode)]);
            } else counts.push(['express-event-generic', file, lineOf(sf, nameNode)]);
          } else {
            const t = checker.getTypeOfSymbolAtLocation(sig.parameters[0], n);
            const owner = ownerVia(recv, d);
            if (t.flags & ts.TypeFlags.StringLiteral && owner) emit(`${owner}.event:${encodeKey(t.value)}`, 'event', nameNode, false, recv, subject);
            else counts.push(['event-generic', file, lineOf(sf, nameNode)]);
          }
        }
      } else if (exr) {
        // express-map: a call or `new` of a member, function or value Express declares
        const form = ts.isNewExpression(n) ? 'new' : 'call';
        const s = ids.resolve(checker.getSymbolAtLocation(nameNode));
        expressUse(s, acc ? acc.name : s && s.name, acc ? typeOf(acc.recv) : undefined, nameNode, [form],
          acc ? receiver(acc.recv) : form === 'call' && ts.isIdentifier(callee) ? { kind: 'call', node: callee } : null, literals(n));
      }
      if (ts.isCallExpression(n) && ts.isIdentifier(n.expression) && n.expression.text === 'require' && n.arguments.length && ts.isStringLiteralLike(n.arguments[0]))
        moduleString(n.arguments[0]);
    } else if (ts.isPropertyAccessExpression(n) && !isCallee(n)) {
      const s = ids.resolve(checker.getSymbolAtLocation(n.name));
      const d = s && s.flags & VALUE && s.declarations
        && (s.declarations.find(ids.pinned) || redeclared(s, typeOf(n.expression), n.name.text, VALUE));
      const recv = d && typeOf(n.expression);
      const id = d && qualifiedBy(n.expression, memberId(d, n.name.text, recv));
      if (d) for (const f of forms(n)) emit(id, f, n.name, escaped(n.name), recv, receiver(n.expression));
      else if (exr) {
        const t = typeOf(n.expression);
        if (!expressUse(s, n.name.text, t, n.name, forms(n), receiver(n.expression)) && !s) expressIndexRead(t, n.name);
      }
    } else if (ts.isElementAccessExpression(n) && !isCallee(n) && ts.isStringLiteralLike(n.argumentExpression)) {
      // C36 (2): `process['env']` reads the property as `process.env` does
      const t = typeOf(n.expression);
      const d = pinnedValue(t, n.argumentExpression.text);
      const id = d && qualifiedBy(n.expression, memberId(d, n.argumentExpression.text, t));
      if (d) for (const f of forms(n)) emit(id, f, n.argumentExpression, escaped(n.argumentExpression), t, receiver(n.expression));
      else if (exr) expressUse(ids.resolve(checker.getPropertyOfType(t, n.argumentExpression.text)), n.argumentExpression.text, t,
        n.argumentExpression, forms(n), receiver(n.expression));
    } else if (ts.isObjectLiteralExpression(n)) {
      // C36 (2): `({ argv: a } = process)` reads process.argv
      const t = targetType(n);
      if (t) for (const el of n.properties) {
        const key = (ts.isPropertyAssignment(el) || ts.isShorthandPropertyAssignment(el)) && el.name;
        const d = key && (ts.isIdentifier(key) || ts.isStringLiteral(key)) && pinnedValue(t, key.text);
        const subject = receiver(ts.isBinaryExpression(n.parent) && n.parent.left === n ? n.parent.right : null);
        if (d) emit(memberId(d, key.text, t), 'read', key, escaped(key), t, subject);
        else if (exr && key && (ts.isIdentifier(key) || ts.isStringLiteral(key)))
          expressUse(ids.resolve(checker.getPropertyOfType(t, key.text)), key.text, t, key, ['read'], subject);
      }
    } else if (ts.isBindingElement(n) && ts.isObjectBindingPattern(n.parent) && !n.dotDotDotToken) {
      // C36 (2): `const { argv } = process` reads process.argv
      const key = n.propertyName || n.name;
      const t = (ts.isIdentifier(key) || ts.isStringLiteral(key)) && patternType(n.parent);
      const d = t && pinnedValue(t, key.text);
      const decl = n.parent.parent;
      const subject = receiver(ts.isVariableDeclaration(decl) && decl.name === n.parent ? decl.initializer : null);
      if (d) emit(memberId(d, key.text, t), 'read', key, escaped(key), t, subject);
      else if (exr && t) expressUse(ids.resolve(checker.getPropertyOfType(t, key.text)), key.text, t, key, ['read'], subject);
    } else if (ts.isIdentifier(n) && !isCallee(n) && ts.isExpressionNode(n) && !(ts.isPropertyAccessExpression(n.parent) && n.parent.name === n)) {
      const s = ids.resolve(checker.getSymbolAtLocation(n));
      if (s && s.flags & VALUE && s.declarations && s.declarations.some(ids.pinned)) {
        const id = ids.ofSymbol(s);
        // C101: a one-segment `globalThis.<X>` read that only qualifies a surface member
        // is no site; one count per (id, line), one for each site line it replaces
        if (id && /^globalThis\.[^.]+$/.test(id) && qualifiers.has(n)) {
          const line = lineOf(sf, n);
          if (!qualifierSeen.has(`${id}\t${line}`)) { qualifierSeen.add(`${id}\t${line}`); counts.push(['qualifier-read', file, line]); }
          if (escaped(n)) counts.push(['unicode-escape', file, line]);
        } else for (const f of forms(n)) emit(id, f, n, escaped(n));
      }
    } else if ((ts.isImportDeclaration(n) || ts.isExportDeclaration(n)) && n.moduleSpecifier && ts.isStringLiteralLike(n.moduleSpecifier)) {
      moduleString(n.moduleSpecifier);
    } else if (ts.isImportEqualsDeclaration(n) && ts.isExternalModuleReference(n.moduleReference) && ts.isStringLiteralLike(n.moduleReference.expression)) {
      moduleString(n.moduleReference.expression);
    }
    ts.forEachChild(n, visit);
  };
  const moduleString = (lit) => { if (lit.getText(sf).includes('\\u')) counts.push(['unicode-escape', file, lineOf(sf, lit)]); };
  visit(sf);
  return found;
}

// ---- facts (C107, C108, C111 (2), (7)(a)-(b), (8)(a)-(b)) ------------------------
// `#fact\t<kind>\t<file>\t<name>\t<id>[,<id>…]` for the names a site of the file
// reaches its member through (kind `receiver`) or calls (kind `call`); nothing
// consumes them but build/overlay_javascript.py. A name is an identifier, or a
// member chain of 2 or more segments rooted at an identifier or `this`; it is
// printed only when it passes javascript.py's chain predicate (every segment `IDENT` and not reserved,
// `this` only as the head, at most 8 segments and 256 bytes), else counted
// `fact-name-skipped` (TJS25). Every occurrence of the name in the file is a use,
// declarations and destructuring bindings included; an assignment's target takes
// the type assigned. A receiver's ids are the owners common to every use's type,
// nearest first (C63's order: the type's own owner with surface rows, then each
// ancestor with rows); `null` and `undefined` are stripped from a union, and any
// other union gives the owners common to its members. A call's id is the one
// surface id every use resolves to. No fact when a use has no owner, the
// intersection is empty, or the head is a global or one of the Node module
// bindings javascript.py's forms match (listed at `reached` below; an element
// access, a longer chain or an alias of a binding is not one). A bare `this` is
// no name. A module object's owner is its module. A fact never names a line.

const FACT_SEGMENTS = 8;
const FACT_BYTES = 256;
// build/lang/javascript.py's IDENT and RESERVED (T90c checks the verdicts agree)
const IDENT = /^[A-Za-z_$][A-Za-z0-9_$]*$/;
const RESERVED = new Set(`break case catch class const continue debugger default delete do else enum
export extends false finally for function if import in instanceof new null return super switch this
throw true try typeof var void while with yield let static implements interface package private
protected public await`.split(/\s+/));

// the segments of an identifier, or of a member chain rooted at an identifier or
// `this`; null for any other expression
function chainOf(ts, n) {
  const segs = [];
  for (;;) {
    if (ts.isIdentifier(n)) { segs.unshift(ts.idText(n)); return segs; }
    if (n.kind === ts.SyntaxKind.ThisKeyword) { segs.unshift('this'); return segs; }
    if (!ts.isPropertyAccessExpression(n)) return null;
    segs.unshift(n.name.text);
    n = n.expression;
  }
}

// the printed name of `segs`, or null when the chain predicate refuses it
function factName(segs) {
  const name = segs.join('.');
  const ok = segs.length <= FACT_SEGMENTS && Buffer.byteLength(name, 'utf8') <= FACT_BYTES
    && segs.every((s, i) => (i === 0 && s === 'this') || (IDENT.test(s) && !RESERVED.has(s)));
  return ok ? name : null;
}

function factsOf(ts, checker, sf, ids, surface, owners, found, counts, file, lineOf, exr) {
  const K = ts.SyntaxKind;
  const wanted = new Map();          // name -> 'receiver' | 'call' -> true
  const callSite = new Map();        // callee node -> its site id
  const skipped = new Set();
  for (const [id, , , , , subject, , isExpress] of found) {
    if (!subject) continue;
    const segs = chainOf(ts, subject.node);
    if (!segs || (segs.length === 1 && segs[0] === 'this')) continue;    // a bare `this` is no name
    const name = factName(segs);
    const line = lineOf(sf, subject.node);
    if (name === null) {
      // TJS25: one count per refused name and line; on an Express site its own category (express-map C63)
      const key = `${isExpress ? 'express' : 'node'}\t${segs.join('.')}\t${line}`;
      if (!skipped.has(key)) { skipped.add(key); counts.push([isExpress ? 'express-fact-name-skipped' : 'fact-name-skipped', file, line]); }
      continue;
    }
    if (!wanted.has(name)) wanted.set(name, new Set());
    wanted.get(name).add(subject.kind);
    if (subject.kind === 'call') callSite.set(subject.node, id);
  }
  if (!wanted.size) return [];

  // every use of a wanted name: a chain, `this`, an identifier in an expression, or a
  // declared or destructured name
  const DECLARES = new Set([K.VariableDeclaration, K.Parameter, K.BindingElement, K.FunctionDeclaration,
    K.ClassDeclaration, K.ImportClause, K.ImportSpecifier, K.NamespaceImport, K.ImportEqualsDeclaration,
    K.ShorthandPropertyAssignment]);
  const isUse = (n) => {
    if (ts.isPropertyAccessExpression(n) || n.kind === K.ThisKeyword) return true;
    if (!ts.isIdentifier(n)) return false;
    const p = n.parent;
    if (ts.isPropertyAccessExpression(p) && p.name === n) return false;     // a member name
    return ts.isExpressionNode(n) || (DECLARES.has(p.kind) && p.name === n);
  };
  const uses = new Map();
  const walk = (n) => {
    if (isUse(n)) {
      const segs = chainOf(ts, n);
      const name = segs && segs.join('.');
      if (name !== null && wanted.has(name)) { if (!uses.has(name)) uses.set(name, []); uses.get(name).push(n); }
    }
    ts.forEachChild(n, walk);
  };
  walk(sf);

  // the type a use holds: an assignment's target takes the type assigned
  const useType = (n) => {
    const p = n.parent;
    if (ts.isBinaryExpression(p) && p.left === n && p.operatorToken.kind === K.EqualsToken) return checker.getTypeAtLocation(p.right);
    return checker.getTypeAtLocation(n);
  };
  const NULLISH = ts.TypeFlags.Null | ts.TypeFlags.Undefined;
  const common = (a, b) => a.filter((x) => b.includes(x));
  // a module object's owner is the module (C40, C60): `declare module "node:<name>"`
  // gives `<name>` (`cp2 = cp`), and `namespace path` that its module exports with
  // `export = path` gives `path` (`p = path`); null for any other symbol
  const moduleOf = (s) => {
    const F = ts.SymbolFlags;
    // a class or function merged with a namespace (`stream.Stream`, `events.EventEmitter`) keeps its own id
    if (!s || !(s.flags & F.ValueModule) || s.flags & (F.Class | F.Function | F.Interface | F.Enum | F.Variable)) return null;
    for (const d of s.declarations || []) {
      if (!ids.pinned(d) || !ts.isModuleDeclaration(d)) continue;
      if (ts.isStringLiteral(d.name)) return d.name.text.replace(/^node:/, '');
      const m = d.parent && d.parent.parent;
      if (m && ts.isModuleDeclaration(m) && ts.isStringLiteral(m.name) && m.body && m.body.statements.some((st) =>
        ts.isExportAssignment(st) && st.isExportEquals && ts.isIdentifier(st.expression) && st.expression.text === d.name.text))
        return m.name.text.replace(/^node:/, '');
    }
    return null;
  };
  const chainCache = new Map();
  // the owners of a type with surface rows, nearest first
  const ownerChain = (t) => {
    if (chainCache.has(t)) return chainCache.get(t);
    let out = [];
    if (t.flags & ts.TypeFlags.Union) {
      const members = t.types.filter((u) => !(u.flags & NULLISH));
      out = members.length ? members.map(ownerChain).reduce(common) : [];
    } else {
      const queue = [checker.getApparentType(t)];
      const seen = new Set();
      for (let i = 0; i < queue.length && i < 200; i++) {
        const u = queue[i];
        if (!u || seen.has(u)) continue;
        seen.add(u);
        if (u.flags & ts.TypeFlags.Intersection) { queue.push(...u.types); continue; }
        const s = u.getSymbol();
        const mod = moduleOf(s);
        // express-map C39: an Express type is an owner too, so a fact names it before the Node types it extends
        const oid = mod || (s && s.declarations && s.declarations.some(ids.pinned) ? ids.ofSymbol(s) : null)
          || (exr ? exr.ownerOf(s) : null);
        // the generic emitter is never an id's owner (C32): its members take the instantiating class
        if (oid && oid !== INTERNAL_EMITTER && owners.has(oid) && !out.includes(oid)) out.push(oid);
        const target = u.objectFlags & ts.ObjectFlags.Reference ? u.target : u;
        if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
      }
    }
    chainCache.set(t, out);
    return out;
  };

  // Node module bindings the map's own forms reach (build/lang/javascript.py: `_ns_guard`,
  // `_destructured`, `_bound_maker`, the `named` forms), and no others:
  //   - any import of a built-in module (`import { x }`, `import x`, `import * as x`);
  //   - x initialized by a `require` call of a built-in (R below), which `_ns_guard`'s
  //     `$M = R;` also matches for `import x = R` (measured, slice-10.md Rework 1), and
  //     `{ a: x } = R`;
  //   - one `.name` step, `x = R.a`, or `x = m.a` and `{ a: x } = m` with m bound by a
  //     namespace or default import, `import m = R` or `m = R`.
  // Not an element access, a longer chain, or an alias of a binding (`p = path`)
  const builtinSpec = (lit) => !!lit && ts.isStringLiteralLike(lit) && nodeModule.isBuiltin(lit.text);
  const requiresBuiltin = (e) => {
    e = e && ts.skipParentheses(e);
    return !!e && ts.isCallExpression(e) && ts.isIdentifier(e.expression) && e.expression.text === 'require'
      && e.arguments.length > 0 && builtinSpec(e.arguments[0]);
  };
  const importOf = (d) => {
    for (let p = d; p; p = p.parent) if (ts.isImportDeclaration(p)) return p;
    return null;
  };
  // $M of `_ns_guard`: a namespace or default import, `import m = R` or `m = R`
  const moduleObject = (d) =>
    ((ts.isNamespaceImport(d) || (ts.isImportClause(d) && !!d.name)) && builtinSpec(importOf(d).moduleSpecifier))
    || (ts.isImportEqualsDeclaration(d) && ts.isExternalModuleReference(d.moduleReference) && builtinSpec(d.moduleReference.expression))
    || (ts.isVariableDeclaration(d) && ts.isIdentifier(d.name) && requiresBuiltin(d.initializer));
  const isModuleObject = (e) => {
    e = e && ts.skipParentheses(e);
    const s = e && ts.isIdentifier(e) ? checker.getSymbolAtLocation(e) : null;
    return !!(s && s.declarations && s.declarations.some(moduleObject));
  };
  const reached = (d) => {
    if (ts.isImportSpecifier(d) || ts.isImportClause(d) || ts.isNamespaceImport(d)) {
      const i = importOf(d);
      return !!i && builtinSpec(i.moduleSpecifier);
    }
    if (moduleObject(d)) return true;
    if (ts.isBindingElement(d) && ts.isIdentifier(d.name) && !d.dotDotDotToken && ts.isObjectBindingPattern(d.parent)
      && ts.isVariableDeclaration(d.parent.parent) && d.parent.parent.name === d.parent) {
      const init = d.parent.parent.initializer;
      return requiresBuiltin(init) || isModuleObject(init);
    }
    if (ts.isVariableDeclaration(d) && ts.isIdentifier(d.name) && d.initializer) {
      const e = ts.skipParentheses(d.initializer);
      return ts.isPropertyAccessExpression(e) && (requiresBuiltin(e.expression) || isModuleObject(e.expression));
    }
    return false;
  };
  const moduleBinding = (n) => {
    const s = checker.getSymbolAtLocation(n);
    return !!(s && s.declarations && s.declarations.some(reached));
  };
  // a global (a value the pinned typings declare) or a Node module binding
  const nodeHead = (n) => {
    while (ts.isPropertyAccessExpression(n)) n = n.expression;
    if (!ts.isIdentifier(n)) return false;
    const s = checker.getSymbolAtLocation(n);
    if (!s || !s.declarations) return false;
    if (!(s.flags & ts.SymbolFlags.Alias) && s.declarations.some(ids.pinned)) return true;
    return moduleBinding(n);
  };

  // the surface id a use of a call name resolves to, or null
  const callId = (n) => {
    if (callSite.has(n)) return callSite.get(n);
    const p = n.parent;
    if (ts.isCallExpression(p) && p.expression === n) return null;      // a call with no site
    let t = useType(n);
    if (t.flags & ts.TypeFlags.Union) {
      const members = t.types.filter((u) => !(u.flags & NULLISH));
      if (members.length !== 1) return null;
      t = members[0];
    }
    const s = t.getSymbol();
    return s && s.declarations && s.declarations.some(ids.pinned) ? ids.ofSymbol(s) : null;
  };

  const lines = [];
  for (const [name, kinds] of wanted) {
    const nodes = uses.get(name) || [];
    if (!nodes.length || nodes.some(nodeHead)) continue;
    if (kinds.has('receiver')) {
      let chain = null;
      for (const n of nodes) {
        chain = chain ? common(chain, ownerChain(useType(n))) : ownerChain(useType(n));
        if (!chain.length) break;
      }
      if (chain.length) lines.push(`#fact\treceiver\t${file}\t${name}\t${chain.join(',')}`);
    }
    if (kinds.has('call')) {
      const got = new Set(nodes.map(callId));
      const [id] = got;
      if (got.size === 1 && id && surface.has(id)) lines.push(`#fact\tcall\t${file}\t${name}\t${id}`);
    }
  }
  return lines;
}

// every stderr message, corpus paths included, as printable ASCII: anything else
// becomes \uXXXX, so no corpus-chosen name sends a raw control to a terminal or log
function ascii(text) {
  return String(text).replace(/[^\x20-\x7e]/g, (c) => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
}

// an event key or a member name, percent-encoded outside [A-Za-z0-9_$-] (C40)
function encodeKey(k) {
  let s = '';
  for (const b of Buffer.from(String(k), 'utf8')) {
    const c = String.fromCharCode(b);
    s += /[A-Za-z0-9_$-]/.test(c) ? c : '%' + b.toString(16).toUpperCase().padStart(2, '0');
  }
  return s;
}

// ---- surface (C11, C32, C33, C34 (2), C36, C40, C60, C61, C67, C72, C73) -----------
// One Node line's typings and TypeScript's lib.esnext.d.ts, read with the oracle's
// id rule, so a surface id and an oracle id of one declaration are one string.
// Prints `#typings\t<ts>/<@types/node>`, `#package\t<module>` per built-in module
// and globalThis, then `<id>\t<kind>\t<module>\t<detail>` per id, sorted.
const LINES = { 22: 'types-node-22', 24: 'types-node-24', 26: '@types/node' };
const KIND_RANK = ['class', 'variable', 'function', 'method', 'property', 'interface'];
const IMPLIED = { class: 'constructible', function: 'callable', method: 'callable' };
const INTERNAL_EMITTER = 'events.InternalEventEmitter';

function surface(argv) {
  const a = parseArgs(argv, ['--tool', '--node', '--express', '--base'], ['--tool']);
  // express-map: `--express {4|5} --base FILE` or `--node {22|24|26}`, exactly one
  if ('--express' in a) {
    if ('--node' in a || !('--base' in a) || !Object.hasOwn(EXPRESS_SETS, a['--express']))
      throw new Refused(2, 'usage: surface --express {4|5} --base FILE, or surface --node {22|24|26}');
    return expressSurface(a);
  }
  if ('--base' in a || !Object.hasOwn(LINES, a['--node'])) throw new Refused(2, 'usage: --node is one of 22, 24, 26');
  const tool = loadTool(a['--tool']);
  const { ts } = tool;
  const pkg = LINES[a['--node']];
  const typesDir = tool.typings[pkg];
  const typesVersion = TYPINGS[pkg];
  const SF = ts.SymbolFlags;

  // -- the program: the line's typings as the only type root, reads only under the tool --
  const options = {
    noEmit: true, strict: false, lib: ['lib.esnext.d.ts'],
    types: [pkg === '@types/node' ? 'node' : pkg], typeRoots: [pkg === '@types/node' ? path.join(tool.nm, '@types') : tool.nm],
    module: ts.ModuleKind.NodeNext, moduleResolution: ts.ModuleResolutionKind.NodeNext,
    target: ts.ScriptTarget.ESNext, resolveJsonModule: false,
  };
  const realCache = new Map();
  const realOf = (p) => {
    p = path.resolve(p);
    if (realCache.has(p)) return realCache.get(p);
    let r;
    try { r = fs.realpathSync.native(p); } catch { const d = path.dirname(p); r = d === p ? p : path.join(realOf(d), path.basename(p)); }
    realCache.set(p, r);
    return r;
  };
  const ok = (p) => inside(realOf(p), tool.nm);
  const ROOT_FILE = path.join(tool.nm, '__jsmap_surface__.ts');      // a virtual root: TypeScript loads types only beside one
  const ROOT_TEXT = 'export {};\n';
  const refusedReads = [];
  const read = (p) => { if (ok(p)) return true; refusedReads.push(realOf(p)); return false; };
  const base = ts.createCompilerHost(options, true);
  const host = {
    ...base,
    getCurrentDirectory: () => tool.root,
    getDefaultLibLocation: () => tool.tsLib,
    getDefaultLibFileName: () => path.join(tool.tsLib, 'lib.esnext.d.ts'),
    fileExists: (p) => p === ROOT_FILE || (ok(p) && base.fileExists(p)),
    directoryExists: (p) => ok(p) && base.directoryExists(p),
    getDirectories: (p) => (ok(p) ? base.getDirectories(p) : []),
    realpath: (p) => (ok(p) ? base.realpath(p) : p),
    readFile: (p) => (p === ROOT_FILE ? ROOT_TEXT : read(p) ? base.readFile(p) : undefined),
    getSourceFile: (p, ...rest) => (p === ROOT_FILE ? ts.createSourceFile(p, ROOT_TEXT, ts.ScriptTarget.ESNext, true)
      : read(p) ? base.getSourceFile(p, ...rest) : undefined),
    writeFile: () => { throw new Error('writeFile under noEmit'); },
  };
  delete host.trace;
  // `/// <reference types="node" />` (undici-types holds it) binds to this line's typings,
  // never to @types/node beside them (C39 for the surface)
  host.resolveTypeReferenceDirectiveReferences = (refs, containingFile, redirected, opts, containingSourceFile) =>
    refs.map((r) => {
      const name = typeof r === 'string' ? r : r.fileName.toLowerCase();
      const mode = typeof r === 'string' || !containingSourceFile ? undefined : ts.getModeForFileReference(r, containingSourceFile.impliedNodeFormat);
      return ts.resolveTypeReferenceDirective(name === 'node' ? options.types[0] : name, containingFile, opts, host, redirected, undefined, mode);
    });
  const program = ts.createProgram([ROOT_FILE], options, host);
  if (refusedReads.length) throw new Refused(1, `refused-read: ${[...new Set(refusedReads)].sort().join(', ')} outside the tool`);
  const files = program.getSourceFiles();
  const typingsRoots = new Set();
  for (const sf of files) {
    const m = /^(.*\/node_modules\/(?:@types\/node|types-node-\d+))\//.exec(realOf(sf.fileName));
    if (m) typingsRoots.add(m[1]);
  }
  if (typingsRoots.size !== 1 || !typingsRoots.has(typesDir))
    throw new Refused(1, `${typingsRoots.size} @types/node root(s) in the program, want exactly ${pkg}`);
  if (!files.some((sf) => realOf(sf.fileName) === path.join(tool.tsLib, 'lib.esnext.d.ts')))
    throw new Refused(1, 'lib.esnext.d.ts is not in the program');

  const checker = program.getTypeChecker();
  const fileCache = new Map();
  const where = (sf) => {
    if (!fileCache.has(sf)) {
      const r = realOf(sf.fileName);
      // undici-types sits inside types-node-22/node_modules: a package of its own, not the typings
      const node = inside(r, typesDir) && !inside(r, path.join(typesDir, 'node_modules'));
      fileCache.set(sf, node ? 'node' : inside(r, tool.tsLib) ? 'lib' : null);
    }
    return fileCache.get(sf);
  };
  const pinnedFile = (sf) => where(sf) !== null;
  const nodeDecl = (d) => where(d.getSourceFile()) === 'node';
  const ids = idRule(ts, checker, program, pinnedFile);
  const isRow = (id) => typeof id === 'string' && id.includes('.');   // a dotless id is a module object (C60)
  const symOf = (d) => ids.resolve((d.name && checker.getSymbolAtLocation(d.name)) || d.symbol);
  const nameText = (n) => (n && (ts.isIdentifier(n) || ts.isStringLiteral(n) || ts.isNumericLiteral(n)) ? n.text : null);
  const isPrivate = (d) => (d.name && ts.isPrivateIdentifier(d.name)) || (ts.getCombinedModifierFlags(d) & ts.ModifierFlags.Private) !== 0;
  const isStatic = (d) => (ts.getCombinedModifierFlags(d) & ts.ModifierFlags.Static) !== 0;
  const heritageSym = (x) => {
    const s = ids.resolve(checker.getSymbolAtLocation(ts.isPropertyAccessExpression(x.expression) ? x.expression.name : x.expression));
    if (!s || !(s.flags & SF.TypeAlias)) return s;
    const t = checker.getDeclaredTypeOfSymbol(s);              // `interface Worker extends _Worker` (`type _Worker = Worker`)
    return t && t.getSymbol() ? ids.resolve(t.getSymbol()) : s;
  };

  // -- type facts (C33): the @types/node classes and interfaces a declared type names,
  // unions and intersections flattened, aliases resolved, Promise<T> read as T --
  const typeIds = (t, out, depth = 0) => {
    if (!t || depth > 6) return out;
    if (t.flags & (ts.TypeFlags.Union | ts.TypeFlags.Intersection)) { for (const u of t.types) typeIds(u, out, depth + 1); return out; }
    const s = t.getSymbol();
    if (!s) return out;
    if (s.name === 'Promise' && (s.declarations || []).some((d) => where(d.getSourceFile()) === 'lib')) {
      if (t.objectFlags & ts.ObjectFlags.Reference) for (const x of checker.getTypeArguments(t)) typeIds(x, out, depth + 1);
      return out;
    }
    if (!(s.flags & (SF.Class | SF.Interface)) || !(s.declarations || []).some(nodeDecl)) return out;
    const id = ids.ofSymbol(s);
    if (isRow(id)) out.add(id);
    return out;
  };
  const valueType = (d) => { const s = symOf(d); return s ? checker.getTypeOfSymbolAtLocation(s, d) : undefined; };

  // -- entries: id -> [one per declaration], collapsed below --
  // a callback parameter's type as a surface id: an Express or Node (lib included) class or
  // interface, else '-' (a union, `any`, a primitive)
  const paramId = (t) => (t && !(t.flags & (ts.TypeFlags.Union | ts.TypeFlags.Intersection)) && t.getSymbol() ? typeId(t.getSymbol()) || '-' : '-');
  // C25, C62: the callback runs of a callable's signatures -> Map(`<first>[+]` -> Map(arity ->
  // {types, full})). A rest parameter `...handlers: Array<H>` is a run from its index (`1+`), a
  // fixed one a run of its own (`1`); each handler signature of N parameters gives arity N, and
  // N - 1 when its last parameter is express.NextFunction (`(req, res) =>`), unless a handler of
  // N - 1 parameters gives that arity; arities 2-5 only. Two handlers giving one arity
  // different types refuse the run (exit 1)
  const addRuns = (runs, sigs, where) => {
    const put = (key, arity, types, full) => {
      if (arity < 2 || arity > 5) return;
      if (!runs.has(key)) runs.set(key, new Map());
      const run = runs.get(key), had = run.get(arity);
      if (!had || (full && !had.full)) { run.set(arity, { types, full }); return; }
      if (had.full === full && had.types.join(',') !== types.join(','))
        throw new Refused(1, `${where}: callback arity ${arity} at ${key} has two type lists (${had.types.join(',')}; ${types.join(',')})`);
    };
    for (const sig of sigs) {
      if (!sig) continue;
      sig.parameters.forEach((p, i) => {
        const pd = p.valueDeclaration;
        const rest = !!(pd && ts.isParameter(pd) && pd.dotDotDotToken);
        let t = checker.getTypeOfSymbol(p);
        if (rest) t = checker.isArrayType(t) ? checker.getTypeArguments(t)[0] : null;
        for (const types of expressHandlers(ts, checker, t, exr.owning, paramId)) {
          const key = `${i}${rest ? '+' : ''}`;
          put(key, types.length, types, true);
          if (types[types.length - 1] === 'express.NextFunction') put(key, types.length - 1, types.slice(0, -1), false);
        }
      });
    }
    return runs;
  };
  const formatRuns = (runs) => [...runs].sort(([x], [y]) => parseInt(x, 10) - parseInt(y, 10) || x.length - y.length)
    .map(([key, run]) => `${key}:${[...run].sort(([x], [y]) => x - y).map(([n, r]) => `${n}=${r.types.join(',')}`).join('/')}`)
    .join('|');

  const entries = new Map();
  const add = (id, e) => { if (!isRow(id)) return; if (!entries.has(id)) entries.set(id, []); entries.get(id).push(e); };
  const entryOf = (d, kind, extra) => {
    const e = { kind, sym: symOf(d), flags: new Set(), bases: new Set(), returns: new Set(), type: new Set(),
      deprecated: !!ts.getJSDocDeprecatedTag(d), member: false, static: false, inherited: false, ...extra };
    if (kind === 'class' || kind === 'interface') {
      for (const h of d.heritageClauses || []) for (const x of h.types) {
        const s = heritageSym(x);
        const id = s && (s.declarations || []).some(ids.pinned) ? ids.ofSymbol(s) : null;
        if (isRow(id)) e.bases.add(id);
      }
      if (kind === 'interface') for (const m of d.members) {
        if (ts.isCallSignatureDeclaration(m)) e.flags.add('callable');
        if (ts.isConstructSignatureDeclaration(m)) e.flags.add('constructible');
      }
    } else if (kind === 'function' || kind === 'method') {
      const sig = checker.getSignatureFromDeclaration(d);
      if (sig) typeIds(checker.getReturnTypeOfSignature(sig), e.returns);
    } else {                                                   // variable, property
      const t = valueType(d);
      if (t) {
        typeIds(t, e.type);
        const nn = checker.getNonNullableType(t);
        if (checker.getSignaturesOfType(nn, ts.SignatureKind.Call).length) e.flags.add('callable');
        if (checker.getSignaturesOfType(nn, ts.SignatureKind.Construct).length) e.flags.add('constructible');
      }
    }
    return e;
  };
  // a top-level declaration gives an entry only under its symbol's id: one declaration of a
  // merged symbol named elsewhere (the global `interface URL` beside `var URL`) gives none
  const top = (d, kind) => {
    const s = symOf(d);
    const id = ids.ofDecl(d);
    if (s && isRow(id) && id === ids.ofSymbol(s)) add(id, entryOf(d, kind));
  };
  const memberKind = (m) => (ts.isMethodSignature(m) || ts.isMethodDeclaration(m) ? 'method'
    : ts.isPropertySignature(m) || ts.isPropertyDeclaration(m) || ts.isGetAccessorDeclaration(m) || ts.isSetAccessorDeclaration(m) ? 'property' : null);
  // the static side: a class's static members, and an interface or type literal typed onto a var (C67 (1), C72)
  const staticSide = (m, owner) => (ts.isClassDeclaration(owner) ? isStatic(m)
    : ts.isInterfaceDeclaration(owner) ? !!ids.soleVar(symOf(owner)) : true);
  const owners = [];
  const membersOf = (owner) => {
    // the members of a module object's type (22's `path.PlatformPath`, 26's `cluster.Cluster`)
    // are the module's exports, not members of a class
    const ofModule = !isRow(ids.ofOwner(owner));
    for (const m of owner.members) {
      const kind = memberKind(m);
      if (!kind || nameText(m.name) === null || isPrivate(m)) continue;
      if (ids.elidedStatic(m)) add(ids.ofDecl(m), entryOf(m, kind === 'method' ? 'function' : 'variable'));   // C60
      else add(ids.ofDecl(m), entryOf(m, kind, { member: !ofModule, static: staticSide(m, owner) }));
      if (kind === 'property' && m.type && ts.isTypeLiteralNode(m.type)) membersOf(m.type);
    }
  };
  const globals = new Map();                                   // C73: id -> the global var names aliasing it
  const topVar = (d) => {
    if (!ts.isIdentifier(d.name) || ids.moduleObject(d)) return;
    const t = ids.aliasTarget(d);
    if (t) {                                                   // C67 (2): `var URL: … typeof url.URL`
      const tid = ids.ofSymbol(t);
      if (isRow(tid)) { if (!globals.has(tid)) globals.set(tid, new Set()); globals.get(tid).add(d.name.text); }
      return;
    }
    top(d, 'variable');
    if (d.type && ts.isTypeLiteralNode(d.type)) membersOf(d.type);
  };
  const walk = (statements) => {
    for (const st of statements) {
      if (ts.isModuleDeclaration(st)) {
        let b = st.body;
        while (b && ts.isModuleDeclaration(b)) b = b.body;
        if (b && ts.isModuleBlock(b)) walk(b.statements);
      } else if (ts.isVariableStatement(st)) {
        for (const d of st.declarationList.declarations) topVar(d);
      } else if (ts.isFunctionDeclaration(st) && st.name) {
        top(st, 'function');
      } else if ((ts.isClassDeclaration(st) && st.name) || ts.isInterfaceDeclaration(st)) {
        top(st, ts.isClassDeclaration(st) ? 'class' : 'interface');
        owners.push(st);
        membersOf(st);
      } else if (ts.isTypeAliasDeclaration(st) && ts.isTypeLiteralNode(st.type)) {
        membersOf(st.type);
      } else if (ts.isEnumDeclaration(st)) {                   // an enum is a value object of constants
        top(st, 'variable');
        for (const m of st.members) if (nameText(m.name) !== null) add(ids.ofDecl(m), entryOf(m, 'property', { member: true, static: true }));
      }
    }
  };
  const packages = new Set(['globalThis']);
  for (const sf of files) {
    if (!pinnedFile(sf)) continue;
    // in a module file only `declare module "…"` and `declare global` declare anything outside it
    walk(ts.isExternalModule(sf)
      ? sf.statements.filter((st) => ts.isModuleDeclaration(st) && (ts.isStringLiteral(st.name) || ts.isGlobalScopeAugmentation(st)))
      : sf.statements);
    const mods = (stmts) => { for (const st of stmts) if (ts.isModuleDeclaration(st) && ts.isStringLiteral(st.name)) packages.add(st.name.text.replace(/^node:/, '')); };
    mods(sf.statements);
  }

  // -- C34 (2): each Node class's or interface's inherited members, as its own rows --
  const done = new Set();
  for (const D of owners) {
    const s = symOf(D);
    if (!s || done.has(s) || !nodeDecl(D)) continue;
    done.add(s);
    if (!s.declarations.some((d) => d.heritageClauses && d.heritageClauses.length)) continue;
    const oid = ids.ofSymbol(s);
    if (!oid) continue;
    const ofModule = !isRow(oid);                              // a module object's: the module's own exports
    const own = new Set(s.declarations);
    for (const p of checker.getPropertiesOfType(checker.getDeclaredTypeOfSymbol(s))) {
      const decls = p.declarations || [];
      if (p.name.startsWith('__@') || p.name.startsWith('#') || decls.some((d) => own.has(d.parent))) continue;
      const d = decls.find(ids.pinned);
      const kind = d && memberKind(d);
      if (kind && !isPrivate(d)) add(`${oid}.${encodeKey(p.name)}`, entryOf(d, kind, { member: !ofModule, inherited: true }));
    }
  }

  // -- C32: events, by the class that declares the subscription method --
  const events = new Set();
  const keysOf = (t, out, depth = 0) => {
    if (!t || depth > 4) return out;
    if (t.flags & ts.TypeFlags.StringLiteral) out.add(t.value);
    else if (t.flags & ts.TypeFlags.Union) for (const u of t.types) keysOf(u, out, depth + 1);
    else if (t.flags & ts.TypeFlags.TypeParameter) keysOf(checker.getBaseConstraintOfType(t), out, depth + 1);
    else if (t.flags & ts.TypeFlags.Index) for (const p of checker.getPropertiesOfType(t.type)) if (!p.name.startsWith('__@')) out.add(p.name);
    return out;
  };
  // a module object (22/26's cluster) owns its events as the oracle names them: cluster.event:fork
  const addEvents = (owner, keys) => { if (owner && owner !== INTERNAL_EMITTER) for (const k of keys) events.add(`${owner}.event:${encodeKey(k)}`); };
  for (const D of owners) {
    const keys = new Set();
    for (const m of D.members) {
      if (memberKind(m) !== 'method' || !SUBSCRIBE.has(nameText(m.name)) || isStatic(m)) continue;
      const sig = checker.getSignatureFromDeclaration(m);
      if (sig && sig.parameters.length) keysOf(checker.getTypeOfSymbol(sig.parameters[0]), keys);
    }
    addEvents(ids.ofOwner(D), keys);
    // `interface X extends InternalEventEmitter<XEventMap>`: the instantiating class (as the oracle)
    for (const h of D.heritageClauses || []) for (const x of h.types) {
      const hs = heritageSym(x);
      if (!hs || ids.ofSymbol(hs) !== INTERNAL_EMITTER || !x.typeArguments || !x.typeArguments.length) continue;
      const mapKeys = new Set();
      for (const p of checker.getPropertiesOfType(checker.getTypeFromTypeNode(x.typeArguments[0])))
        if (!p.name.startsWith('__@')) mapKeys.add(p.name);
      addEvents(ids.ofSymbol(symOf(D)), mapKeys);
    }
  }

  // -- C73: alias access paths, from each built-in module's exports --
  const aliases = new Map();
  const reexportOnly = (M) => (M.declarations || []).every((d) => ts.isModuleDeclaration(d) && d.body && ts.isModuleBlock(d.body)
    && d.body.statements.every((st) => ts.isImportDeclaration(st) || ts.isImportEqualsDeclaration(st) || ts.isExportDeclaration(st) || ts.isExportAssignment(st)));
  const walkExports = (S, prefix, depth, seen) => {
    let exported;
    try { exported = checker.getExportsAndPropertiesOfModule(S); } catch { return; }
    for (const e of exported) {
      if (e.name === 'export=' || e.name.startsWith('__')) continue;
      const t = ids.resolve(e);
      if (!t) continue;
      const p = `${prefix}.${e.name}`;
      const namespace = (t.flags & (SF.ValueModule | SF.NamespaceModule)) && !(t.flags & (SF.Class | SF.Function | SF.Variable | SF.Enum | SF.Property));
      if (namespace) {                                         // `fs.promises`, `path.posix`: a module object, followed one level
        if (depth < 1 && !seen.has(t)) walkExports(t, p, depth + 1, new Set([...seen, t]));
        continue;
      }
      if (!(t.flags & SF.Value)) continue;                     // a type-only export is no access path
      const id = ids.ofSymbol(t);
      // a path that is itself an id (the module object's inherited `cluster.on`) is that row, no alias
      if (isRow(id) && id !== p && !entries.has(p)) { if (!aliases.has(id)) aliases.set(id, new Set()); aliases.get(id).add(p); }
    }
  };
  for (const M of checker.getAmbientModules()) {
    if (!(M.declarations || []).some((d) => pinnedFile(d.getSourceFile()))) continue;
    // a module that only re-exports (`declare module "path/posix" { …; export = path.posix; }`)
    // gives its first-level names only
    walkExports(M, M.name.replace(/^"|"$/g, '').replace(/^node:/, ''), reexportOnly(M) ? 1 : 0, new Set([M]));
  }

  // -- one row per id --
  const rows = [];
  const detail = (id, kind, es, extraFlags) => {
    const union = (k) => [...new Set(es.flatMap((e) => [...e[k]]))].filter((x) => x !== id).sort();
    const parts = [];
    for (const k of ['bases', 'returns', 'type']) { const v = union(k); if (v.length) parts.push(`${k}=${v.join(',')}`); }
    // a flag the row's own kind implies is not written (C87 N2): a class is constructible,
    // a function or method callable
    for (const f of ['callable', 'constructible']) if (es.some((e) => e.flags.has(f)) && IMPLIED[kind] !== f) parts.push(f);
    parts.push(...extraFlags);
    if (globals.has(id)) parts.push(`global=${[...globals.get(id)].sort().join(',')}`);
    if (aliases.has(id)) parts.push(`aliases=${[...aliases.get(id)].sort().join(',')}`);
    if (es.every((e) => e.inherited)) parts.push('inherited');
    if (es.every((e) => e.deprecated)) parts.push('deprecated');
    return parts.join(';') || '-';
  };
  const kindOf = (es) => KIND_RANK[Math.min(...es.map((e) => KIND_RANK.indexOf(e.kind)))];
  for (const [id, es] of entries) {
    const members = es.filter((e) => e.member);
    const sides = new Set(members.map((e) => e.static));
    // an interface is a type: it merges into the value of its id (C67 (3)). Two values of
    // one side from different symbols, or a member value beside a top-level one, are two
    // things under one id: printed twice, refused by the merge (C61)
    const values = es.filter((e) => e.kind !== 'interface');
    const clash = (members.length && members.length < values.length)
      || [true, false].some((side) => new Set(members.filter((e) => e.static === side && !e.inherited).map((e) => e.sym)).size > 1);
    const groups = clash ? [...new Set(es.map((e) => e.sym))].map((s) => es.filter((e) => e.sym === s)) : [es];
    for (const g of groups) rows.push([id, kindOf(g), detail(id, kindOf(g), g, sides.size > 1 && !clash ? ['static-mixed'] : [])]);
  }
  for (const id of events) rows.push([id, 'event', '-']);
  const out = [];
  for (const [id, kind, d] of rows.sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0))) {
    const mod = id.slice(0, id.indexOf('.'));
    if (UNPRINTABLE.test(id) || /\t/.test(d)) throw new Refused(1, `an id holds a control or format character: ${id}`);
    if (!packages.has(mod)) throw new Refused(1, `${id}: no built-in module ${mod}`);
    out.push(`${id}\t${kind}\t${mod}\t${d}`);
  }
  if (!out.length) throw new Refused(1, 'the typings gave no row');   // never report success on zero work
  return [`#typings\t${ts.version}/${typesVersion}`, ...[...packages].sort().map((m) => `#package\t${m}`), ...out].join('\n') + '\n';
}

// ---- surface --express (express-map C3, C10, C13, C17, C25, C28, C62, C64, C67) ----------
// One Express major's surface: every declaration of `@types/express` and
// `@types/express-serve-static-core` (EXPRESS_OWNING) in the tool package's pinned copies,
// named by the oracle's Express id rule (expressIdRule): `express.<Name>` for an interface,
// class, function or variable, wherever it is declared, so `e.Request extends core.Request {}`
// and the global `Express.Request` fold into core's row (no `bases=` to itself, C64), and an
// interface merges into the value of its name (`e.Router`, C28); `express.<Owner>.<member>`
// for a member. A member core redeclares over a Node member (`Request.url`, one signature,
// C24) is no own row. Prints `#typings\texpress<N> <digest>` (the oracle's set digest),
// `#package\texpress`, then `<id>\t<kind>\texpress\t<detail>` per id, sorted. `bases=`,
// `returns=` and `type=` name the Express and Node classes and interfaces a declaration
// names; every one must be an id of this run or of --base (the Node surface), else exit 3
// (C17).
function expressSurface(a) {
  const major = Number(a['--express']);
  const tool = loadTool(a['--tool'], major);
  const { ts } = tool;
  const ex = tool.express;
  const SF = ts.SymbolFlags;
  const baseRows = readSurfaceRows(a['--base']);

  const realCache = new Map();
  const realOf = (p) => {
    p = path.resolve(p);
    if (realCache.has(p)) return realCache.get(p);
    let r;
    try { r = fs.realpathSync.native(p); } catch { const d = path.dirname(p); r = d === p ? p : path.join(realOf(d), path.basename(p)); }
    realCache.set(p, r);
    return r;
  };
  const options = {
    noEmit: true, strict: false, lib: ['lib.esnext.d.ts'], types: ['node'], typeRoots: [path.join(tool.nm, '@types')],
    module: ts.ModuleKind.NodeNext, moduleResolution: ts.ModuleResolutionKind.NodeNext,
    target: ts.ScriptTarget.ESNext, resolveJsonModule: false, libReplacement: false,
  };
  const ok = (p) => inside(realOf(p), tool.nm);
  const ROOT_FILE = path.join(tool.nm, '__jsmap_express_surface__.ts');     // a virtual root importing express
  const ROOT_TEXT = "import 'express';\nexport {};\n";
  const refusedReads = [];
  const read = (p) => { if (ok(p)) return true; refusedReads.push(realOf(p)); return false; };
  const base = ts.createCompilerHost(options, true);
  const host = {
    ...base,
    getCurrentDirectory: () => tool.root,
    getDefaultLibLocation: () => tool.tsLib,
    getDefaultLibFileName: () => path.join(tool.tsLib, 'lib.esnext.d.ts'),
    fileExists: (p) => p === ROOT_FILE || (ok(p) && base.fileExists(p)),
    directoryExists: (p) => ok(p) && base.directoryExists(p),
    getDirectories: (p) => (ok(p) ? base.getDirectories(p) : []),
    realpath: (p) => (ok(p) ? base.realpath(p) : p),
    readFile: (p) => (p === ROOT_FILE ? ROOT_TEXT : read(p) ? base.readFile(p) : undefined),
    getSourceFile: (p, ...rest) => (p === ROOT_FILE ? ts.createSourceFile(p, ROOT_TEXT, ts.ScriptTarget.ESNext, true)
      : read(p) ? base.getSourceFile(p, ...rest) : undefined),
    writeFile: () => { throw new Error('writeFile under noEmit'); },
  };
  delete host.trace;
  // the module table (C15): a closure name, imported or referenced as types, is the major's copy
  const viaTable = (spec, mode, redirected) => ts.resolveModuleName(expressAlias(major, EXPRESS_MODULES[spec]),
    path.join(tool.nm, '__jsmap__.ts'), options, host, undefined, redirected, mode);
  host.resolveModuleNameLiterals = (literals, containingFile, redirected, opts, containingSourceFile) =>
    literals.map((lit) => {
      const spec = lit.text;
      if (nodeModule.isBuiltin(spec)) return { resolvedModule: undefined };   // the ambient typings
      const mode = ts.getModeForUsageLocation(containingSourceFile, lit, opts);
      if (Object.hasOwn(EXPRESS_MODULES, spec) && ex.dirOf.has(EXPRESS_MODULES[spec])) return viaTable(spec, mode, redirected);
      return ts.resolveModuleName(spec, containingFile, opts, host, undefined, redirected, mode);
    });
  host.resolveTypeReferenceDirectiveReferences = (refs, containingFile, redirected, opts, containingSourceFile) =>
    refs.map((r) => {
      const name = typeof r === 'string' ? r : r.fileName.toLowerCase();
      const mode = typeof r === 'string' || !containingSourceFile ? undefined : ts.getModeForFileReference(r, containingSourceFile.impliedNodeFormat);
      if (Object.hasOwn(EXPRESS_MODULES, name) && ex.dirOf.has(EXPRESS_MODULES[name])) {
        const m = viaTable(name, undefined, redirected).resolvedModule;
        return { resolvedTypeReferenceDirective: m && { primary: false, resolvedFileName: m.resolvedFileName,
          packageId: m.packageId, isExternalLibraryImport: true } };
      }
      return ts.resolveTypeReferenceDirective(name, containingFile, opts, host, redirected, undefined, mode);
    });
  const program = ts.createProgram([ROOT_FILE], options, host);
  if (refusedReads.length) throw new Refused(1, `refused-read: ${[...new Set(refusedReads)].sort().join(', ')} outside the tool`);
  const files = program.getSourceFiles();
  checkExpressSet(files, realOf, ex);
  const typingsRoots = new Set();
  for (const sf of files) {
    const m = /^(.*\/node_modules\/(?:@types\/node|types-node-\d+))\//.exec(realOf(sf.fileName));
    if (m) typingsRoots.add(m[1]);
  }
  if (typingsRoots.size !== 1 || !typingsRoots.has(tool.typesNode))
    throw new Refused(1, `${typingsRoots.size} @types/node root(s) in the program, want exactly the pinned one`);
  const closure = libClosure(ts, tool.tsLib);

  const checker = program.getTypeChecker();
  const pkgCache = new Map();
  const pkgOf = (sf) => {
    if (!pkgCache.has(sf)) {
      const r = realOf(sf.fileName);
      let pkg = null;
      for (const [dir, p] of ex.dirs) if (inside(r, dir) && !inside(r, path.join(dir, 'node_modules'))) pkg = p;
      pkgCache.set(sf, pkg);
    }
    return pkgCache.get(sf);
  };
  const nodeFile = (sf) => { const r = realOf(sf.fileName); return inside(r, tool.typesNode) || closure.has(r); };
  const ids = idRule(ts, checker, program, nodeFile);
  const exr = expressIdRule(ts, checker, pkgOf, ids.pinned, () => false, new Set());
  const owningFile = (sf) => EXPRESS_OWNING.has(pkgOf(sf));
  const resolve = ids.resolve;
  const symOf = (d) => resolve((d.name && checker.getSymbolAtLocation(d.name)) || d.symbol);
  const nameText = (n) => (n && (ts.isIdentifier(n) || ts.isStringLiteral(n) || ts.isNumericLiteral(n)) ? n.text : null);
  const isPrivate = (d) => (d.name && ts.isPrivateIdentifier(d.name)) || (ts.getCombinedModifierFlags(d) & ts.ModifierFlags.Private) !== 0;
  const memberKind = (m) => (ts.isMethodSignature(m) || ts.isMethodDeclaration(m) ? 'method'
    : ts.isPropertySignature(m) || ts.isPropertyDeclaration(m) || ts.isGetAccessorDeclaration(m) || ts.isSetAccessorDeclaration(m) ? 'property' : null);
  const isRow = (id) => typeof id === 'string' && id.startsWith('express.');

  // the surface id of a class or interface symbol: Express's, else Node's, else null
  const typeId = (s) => {
    s = resolve(s);
    if (!s || !s.declarations || !(s.flags & (SF.Class | SF.Interface))) return null;
    for (const d of s.declarations) if (exr.owning(d) && (ts.isInterfaceDeclaration(d) || ts.isClassDeclaration(d))) return exr.ofDecl(d);
    if (s.declarations.some(ids.pinned)) { const id = ids.ofSymbol(s); return typeof id === 'string' && id.includes('.') ? id : null; }
    return null;
  };
  const heritageSym = (x) => {
    const s = resolve(checker.getSymbolAtLocation(ts.isPropertyAccessExpression(x.expression) ? x.expression.name : x.expression));
    if (!s || !(s.flags & SF.TypeAlias)) return s;
    const t = checker.getDeclaredTypeOfSymbol(s);
    return t && t.getSymbol() ? resolve(t.getSymbol()) : s;
  };
  // the classes and interfaces a declared type names, unions and intersections flattened,
  // Promise<T> read as T (the Node surface's C33 rule: @types/node's, and Express's own)
  const typeIds = (t, out, depth = 0) => {
    if (!t || depth > 6) return out;
    if (t.flags & (ts.TypeFlags.Union | ts.TypeFlags.Intersection)) { for (const u of t.types) typeIds(u, out, depth + 1); return out; }
    const s = t.getSymbol();
    if (!s) return out;
    if (s.name === 'Promise' && (s.declarations || []).some((d) => closure.has(realOf(d.getSourceFile().fileName)))) {
      if (t.objectFlags & ts.ObjectFlags.Reference) for (const x of checker.getTypeArguments(t)) typeIds(x, out, depth + 1);
      return out;
    }
    // a lib type (Array, Date) is no receiver class, as in the Node surface: Node ids from @types/node only
    const id = (s.declarations || []).some((d) => inside(realOf(d.getSourceFile().fileName), tool.typesNode) || exr.owning(d)) ? typeId(s) : null;
    if (id) out.add(id);
    return out;
  };

  // a callback parameter's type as a surface id: an Express or Node (lib included) class or
  // interface, else '-' (a union, `any`, a primitive)
  const paramId = (t) => (t && !(t.flags & (ts.TypeFlags.Union | ts.TypeFlags.Intersection)) && t.getSymbol() ? typeId(t.getSymbol()) || '-' : '-');
  // C25, C62: the callback runs of a callable's signatures -> Map(`<first>[+]` -> Map(arity ->
  // {types, full})). A rest parameter `...handlers: Array<H>` is a run from its index (`1+`), a
  // fixed one a run of its own (`1`); each handler signature of N parameters gives arity N, and
  // N - 1 when its last parameter is express.NextFunction (`(req, res) =>`), unless a handler of
  // N - 1 parameters gives that arity; arities 2-5 only. Two handlers giving one arity
  // different types refuse the run (exit 1)
  const addRuns = (runs, sigs, where) => {
    const put = (key, arity, types, full) => {
      if (arity < 2 || arity > 5) return;
      if (!runs.has(key)) runs.set(key, new Map());
      const run = runs.get(key), had = run.get(arity);
      if (!had || (full && !had.full)) { run.set(arity, { types, full }); return; }
      if (had.full === full && had.types.join(',') !== types.join(','))
        throw new Refused(1, `${where}: callback arity ${arity} at ${key} has two type lists (${had.types.join(',')}; ${types.join(',')})`);
    };
    for (const sig of sigs) {
      if (!sig) continue;
      sig.parameters.forEach((p, i) => {
        const pd = p.valueDeclaration;
        const rest = !!(pd && ts.isParameter(pd) && pd.dotDotDotToken);
        let t = checker.getTypeOfSymbol(p);
        if (rest) t = checker.isArrayType(t) ? checker.getTypeArguments(t)[0] : null;
        for (const types of expressHandlers(ts, checker, t, exr.owning, paramId)) {
          const key = `${i}${rest ? '+' : ''}`;
          put(key, types.length, types, true);
          if (types[types.length - 1] === 'express.NextFunction') put(key, types.length - 1, types.slice(0, -1), false);
        }
      });
    }
    return runs;
  };
  const formatRuns = (runs) => [...runs].sort(([x], [y]) => parseInt(x, 10) - parseInt(y, 10) || x.length - y.length)
    .map(([key, run]) => `${key}:${[...run].sort(([x], [y]) => x - y).map(([n, r]) => `${n}=${r.types.join(',')}`).join('/')}`)
    .join('|');

  const entries = new Map();
  const add = (id, e) => { if (!isRow(id)) return; if (!entries.has(id)) entries.set(id, []); entries.get(id).push(e); };
  const entryOf = (d, kind, extra) => {
    const e = { kind, flags: new Set(), bases: new Set(), returns: new Set(), type: new Set(),
      deprecated: !!ts.getJSDocDeprecatedTag(d), inherited: false, ...extra };
    if (kind === 'interface' || kind === 'class') {
      for (const h of d.heritageClauses || []) for (const x of h.types) { const id = typeId(heritageSym(x)); if (id) e.bases.add(id); }
      for (const m of d.members) {
        if (ts.isCallSignatureDeclaration(m)) e.flags.add('callable');
        if (ts.isConstructSignatureDeclaration(m)) e.flags.add('constructible');
      }
    } else if (kind === 'function' || kind === 'method') {
      const sig = checker.getSignatureFromDeclaration(d);
      if (sig) typeIds(checker.getReturnTypeOfSignature(sig), e.returns);
      e.callback = addRuns(new Map(), [sig], nameText(d.name));
    } else {
      const s = symOf(d);
      const t = s && checker.getTypeOfSymbolAtLocation(s, d);
      if (t) {
        typeIds(t, e.type);
        e.callback = addRuns(new Map(), checker.getSignaturesOfType(checker.getNonNullableType(t), ts.SignatureKind.Call), nameText(d.name));
        const nn = checker.getNonNullableType(t);
        if (checker.getSignaturesOfType(nn, ts.SignatureKind.Call).length) e.flags.add('callable');
        if (checker.getSignaturesOfType(nn, ts.SignatureKind.Construct).length) e.flags.add('constructible');
      }
    }
    return e;
  };
  // C24: an interface's member that core redeclares over a Node member (one property or
  // method signature, the name on a Node type above it) keeps the Node id: no own row
  const redeclaresNode = (owner, m) => {
    const s = symOf(m);
    const ds = (s && s.declarations) || [];
    if (ds.length !== 1 || !(ts.isPropertySignature(m) || ts.isMethodSignature(m))) return false;
    const queue = [...checker.getBaseTypes(checker.getDeclaredTypeOfSymbol(symOf(owner)))];
    const seen = new Set();
    for (let i = 0; i < queue.length && i < 200; i++) {
      const t = queue[i];
      if (!t || seen.has(t)) continue;
      seen.add(t);
      if (t.flags & ts.TypeFlags.Intersection) { queue.push(...t.types); continue; }
      const ts0 = t.getSymbol();
      if (ts0 && (ts0.declarations || []).some(ids.pinned)) {
        const p = checker.getPropertyOfType(t, s.escapedName);
        if (p && (p.declarations || []).some(ids.pinned)) return true;
        continue;
      }
      const target = t.objectFlags & ts.ObjectFlags.Reference ? t.target : t;
      if (target.objectFlags & ts.ObjectFlags.ClassOrInterface) queue.push(...checker.getBaseTypes(target));
    }
    return false;
  };
  const events = new Map();               // own event id -> true
  const keysOf = (t, out, depth = 0) => {
    if (!t || depth > 4) return out;
    if (t.flags & ts.TypeFlags.StringLiteral) out.add(t.value);
    else if (t.flags & ts.TypeFlags.Union) for (const u of t.types) keysOf(u, out, depth + 1);
    return out;
  };
  const owners = new Map();               // owner id -> [interface or class declarations]
  const redeclared = new Set();           // `<owner>.<member>` ids core redeclares over a Node member
  const membersOf = (o) => {
    const oid = exr.ofDecl(o);
    if (!isRow(oid)) return;
    if (!owners.has(oid)) owners.set(oid, []);
    owners.get(oid).push(o);
    for (const m of o.members) {
      const kind = memberKind(m);
      const name = nameText(m.name);
      if (!kind || name === null || isPrivate(m)) continue;
      // an Express subscription signature (core's `on: (event: "mount", …) => this`) gives an
      // Express event for each literal key, as the oracle names it (express-map C63)
      if (SUBSCRIBE.has(name)) {
        const s = symOf(m);
        const t = s && checker.getTypeOfSymbolAtLocation(s, m);
        const sigs = kind === 'method' ? [checker.getSignatureFromDeclaration(m)] : t ? checker.getSignaturesOfType(t, ts.SignatureKind.Call) : [];
        const keys = new Set();
        for (const sig of sigs) if (sig && sig.parameters.length) keysOf(checker.getTypeOfSymbol(sig.parameters[0]), keys);
        for (const k of keys) events.set(`${oid}.event:${encodeKey(k)}`, true);
      }
      if (redeclaresNode(o, m)) { redeclared.add(`${oid}.${encodeKey(name)}`); continue; }
      add(`${oid}.${encodeKey(name)}`, entryOf(m, kind));
    }
  };
  const walk = (statements) => {
    for (const st of statements) {
      if (ts.isModuleDeclaration(st)) {
        let b = st.body;
        while (b && ts.isModuleDeclaration(b)) b = b.body;
        if (b && ts.isModuleBlock(b)) walk(b.statements);
      } else if (ts.isVariableStatement(st)) {
        for (const d of st.declarationList.declarations) if (ts.isIdentifier(d.name)) add(exr.ofDecl(d), entryOf(d, 'variable'));
      } else if (ts.isFunctionDeclaration(st) && st.name) {
        add(exr.ofDecl(st), entryOf(st, 'function'));
      } else if ((ts.isClassDeclaration(st) && st.name) || ts.isInterfaceDeclaration(st)) {
        const kind = ts.isClassDeclaration(st) ? 'class' : 'interface';
        add(exr.ofDecl(st), entryOf(st, kind));
        membersOf(st);
      }
    }
  };
  for (const sf of files) if (owningFile(sf)) walk(sf.statements);
  if (!entries.size) throw new Refused(1, 'the Express typings gave no row');   // never report success on zero work

  // -- C10, C28, C67: an owner's Node members, as `inherited` rows. An owner whose heritage
  // names a Node class or interface (`Request extends http.IncomingMessage`) gets a row for
  // each instance member TypeScript gives it from Node (or core redeclares over Node), as
  // that member's row on the first such base in --base, kind and `returns=`/`type=` and
  // flags copied, and one per event row of that base (`express.Request.event:data`) --
  const fromBase = (row) => {
    const values = { returns: new Set(), type: new Set() }, flags = new Set();
    for (const part of row[3] === '-' ? [] : row[3].split(';')) {
      const [k, v] = part.split('=');
      if (v !== undefined && (k === 'returns' || k === 'type')) v.split(',').forEach((x) => values[k].add(x));
      else if (v === undefined && (k === 'callable' || k === 'constructible')) flags.add(k);
    }
    return { kind: row[0], flags, bases: new Set(), returns: values.returns, type: values.type, deprecated: false, inherited: true };
  };
  for (const [oid, decls] of owners) {
    const nodeBases = [...new Set((entries.get(oid) || []).flatMap((e) => [...e.bases]))].filter((b) => !isRow(b));
    if (!nodeBases.length) continue;
    const names = new Set();
    for (const d of decls)
      for (const p of checker.getPropertiesOfType(checker.getDeclaredTypeOfSymbol(symOf(d)))) {
        if (p.name.startsWith('__@') || p.name.startsWith('#')) continue;
        const id = `${oid}.${encodeKey(p.name)}`;
        if (redeclared.has(id) || (!entries.has(id) && (p.declarations || []).some(ids.pinned))) names.add(id);
      }
    for (const id of [...names].sort()) {
      const member = id.slice(oid.length + 1);
      const b = nodeBases.find((x) => baseRows.has(`${x}.${member}`) && ['method', 'property'].includes(baseRows.get(`${x}.${member}`)[0]));
      if (b) add(id, fromBase(baseRows.get(`${b}.${member}`)));
    }
    for (const b of nodeBases)
      for (const [bid, row] of baseRows)
        if (bid.startsWith(`${b}.event:`) && row[0] === 'event') {
          const id = `${oid}.${bid.slice(b.length + 1)}`;
          if (!entries.has(id) && !events.has(id)) add(id, fromBase(row));
        }
  }

  // -- one row per id --
  const known = (id) => entries.has(id) || baseRows.has(id) || events.has(id);
  const rows = [];
  const detail = (id, kind, es) => {
    const union = (k) => [...new Set(es.flatMap((e) => [...e[k]]))].filter((x) => x !== id).sort();
    const parts = [];
    for (const k of ['bases', 'returns', 'type']) {
      const v = union(k);
      for (const x of v) if (!known(x)) throw new Refused(3, `${id}: ${k}=${x} names an id in neither surface (express-map C17)`);
      if (v.length) parts.push(`${k}=${v.join(',')}`);
    }
    // C17: every callback type is an id of this run or of --base
    const runs = new Map();
    for (const e of es) for (const [key, run] of e.callback || []) for (const [n, r] of run) {
      if (!runs.has(key)) runs.set(key, new Map());
      const had = runs.get(key).get(n);
      if (!had || (r.full && !had.full)) runs.get(key).set(n, r);
    }
    for (const run of runs.values()) for (const r of run.values()) for (const x of r.types)
      if (x !== '-' && !known(x)) throw new Refused(3, `${id}: callback type ${x} names an id in neither surface (express-map C17)`);
    if (runs.size) parts.push(`callback=${formatRuns(runs)}`);
    for (const f of ['callable', 'constructible']) if (es.some((e) => e.flags.has(f)) && IMPLIED[kind] !== f) parts.push(f);
    if (es.every((e) => e.inherited)) parts.push('inherited');
    if (es.every((e) => e.deprecated)) parts.push('deprecated');
    return parts.join(';') || '-';
  };
  const kindOf = (es) => (es.every((e) => e.kind === 'event') ? 'event' : KIND_RANK[Math.min(...es.map((e) => KIND_RANK.indexOf(e.kind)))]);
  for (const [id, es] of entries) rows.push([id, kindOf(es), detail(id, kindOf(es), es)]);
  for (const id of events.keys()) if (!entries.has(id)) rows.push([id, 'event', '-']);
  const out = [];
  for (const [id, kind, d] of rows.sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0))) {
    if (UNPRINTABLE.test(id) || /\t/.test(d)) throw new Refused(1, `an id holds a control or format character: ${id}`);
    out.push(`${id}\t${kind}\texpress\t${d}`);
  }
  return [`#typings\texpress${major} ${ex.digest}`, '#package\texpress', ...out].join('\n') + '\n';
}

// express-map C13, C25, C37, C62: the Express handler callbacks a parameter type `t` accepts:
// each call signature of each function member of `t` (a union flattened, an array member
// left out) whose type is declared in a surface-owning package (`owning(declaration)`) and
// has no property (a function type, or an interface of call signatures only), and which
// has a parameter of an Express type -> [[the surface id of each parameter's
// type (`idOf`), or '-'], …]. RequestHandler gives (req, res, next), ErrorRequestHandler
// (err, req, res, next), RequestParamHandler (req, res, next, value, name); Application's
// own call signature (two unions) and render's `(err, html)` callback give none. Shared by
// `surface --express` (callback rows) and the oracle's `inline-route` tag
function expressHandlers(ts, checker, t, owning, idOf) {
  const out = [];
  for (const u of t && t.flags & ts.TypeFlags.Union ? t.types : t ? [t] : []) {
    if (checker.isArrayType(u)) continue;
    const decls = [u.aliasSymbol, u.getSymbol()].flatMap((x) => (x && x.declarations) || []);
    // a handler is only callable: an app or router (Application's `subApplication`) has members
    if (!decls.some(owning) || checker.getPropertiesOfType(u).length) continue;
    for (const cs of checker.getSignaturesOfType(u, ts.SignatureKind.Call)) {
      const types = cs.parameters.map((p) => idOf(checker.getTypeOfSymbol(p)));
      if (types.some((x) => x.startsWith('express.'))) out.push(types);
    }
  }
  return out;
}

// a surface file's rows: id -> [kind, since, deprecated, detail]; refused (exit 1) unreadable or malformed
function readSurfaceRows(file) {
  let text;
  try { text = fs.readFileSync(file, 'utf8'); } catch { throw new Refused(1, 'unreadable --base'); }
  const rows = new Map();
  text.split('\n').forEach((line, i) => {
    if (!line || line.startsWith('#')) return;
    const f = line.split('\t');
    if (f.length !== 5 || !f[0]) throw new Refused(1, `--base line ${i + 1}: not 5 tab-separated fields`);
    rows.set(f[0], f.slice(1));
  });
  if (!rows.size) throw new Refused(1, '--base holds no row');
  return rows;
}

// ---- runtime (C11, C59) ---------------------------------------------------------
// `<module>\t<export>` for each own enumerable export of each built-in module, a
// leading `node:` stripped from the builtinModules entry first (v26.7.0 lists
// node:sea, node:sqlite, node:test, node:test/reporters with it). Modules load
// through process.getBuiltinModule, which loads nothing but a built-in.
function runtime(argv) {
  const a = parseArgs(argv, ['--tool'], ['--tool']);
  loadTool(a['--tool']);
  process.noDeprecation = true;                 // loading _http_agent, _tls_wrap, … warns on stderr
  const lines = new Set();
  for (const entry of nodeModule.builtinModules) {
    const m = entry.replace(/^node:/, '');
    const exports = process.getBuiltinModule(`node:${m}`);
    if (exports === undefined) throw new Refused(1, `builtin module ${m} does not load`);
    for (const k of Object.keys(exports)) {
      if (UNPRINTABLE.test(m + k)) throw new Refused(1, `builtin module ${m} has an export with a control or format character`);
      lines.add(`${m}\t${k}`);
    }
  }
  if (!lines.size) throw new Refused(1, 'no built-in module exports anything');   // never report success on zero work
  return [...lines].sort().join('\n') + '\n';
}

// ---- anchors (C17, C28, C29, C35, C47, C56) ------------------------------------
// One line per function-like span of each LIST file, parsed alone (no program, no
// checker, no import followed): only the listed files are read, each at a real path
// under --root. Positions are the engine's: lines end at LF only, columns are
// 1-based UTF-8 byte columns, the end one past the span's last character
// (probe: scan-results enclosing_context on a file with é, an astral character,
// U+2028 and a lone CR). A file that cannot be read or whose parse or walk throws
// (a RangeError on deep nesting) prints only `#count\tanchor-failure\t<file>\t1`.
const NAME_CAP = 200;
const CUT_MARK = '\\u2026';          // six ASCII characters; escaping never produces U+2026

// a name's text JSON-escaped, every Cc/Cf/Cs/Zl/Zp UTF-16 unit as \uXXXX (C28), as a
// list of printed units: `\\`, `\"`, one `\uXXXX` or one code point (feed's _NAME_UNIT)
function escapedUnits(text) {
  const out = [];
  for (const ch of text) {                             // by code point: an astral Cf is one character
    if (ch === '\\') out.push('\\\\');
    else if (ch === '"') out.push('\\"');
    else if (/^[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]$/u.test(ch))
      for (let i = 0; i < ch.length; i++) out.push('\\u' + ch.charCodeAt(i).toString(16).padStart(4, '0'));
    else out.push(ch);
  }
  return out;
}

const HIGH_ESCAPE = /^\\ud[89ab]/i, LOW_ESCAPE = /^\\ud[c-f]/i;

// {raw, sentinel} -> the printed name: escaped, cut at NAME_CAP printed units with
// CUT_MARK, never between the two escapes of a surrogate pair (feed's js_name counts
// the same units, so it keeps a cut name as it is), and `\` before a corpus name that
// begins with `<` (C28, C56)
function printName(n) {
  const units = escapedUnits(n.raw);
  let shown = units.join('');
  if (units.length > NAME_CAP) {
    const keep = HIGH_ESCAPE.test(units[NAME_CAP - 1]) && LOW_ESCAPE.test(units[NAME_CAP]) ? NAME_CAP - 1 : NAME_CAP;
    shown = units.slice(0, keep).join('') + CUT_MARK;
  }
  return !n.sentinel && n.raw.startsWith('<') ? '\\' + shown : shown;
}

function scriptKind(ts, file) {
  if (/\.(ts|mts|cts)$/.test(file)) return ts.ScriptKind.TS;
  if (file.endsWith('.tsx')) return ts.ScriptKind.TSX;
  if (file.endsWith('.jsx')) return ts.ScriptKind.JSX;
  return ts.ScriptKind.JS;
}

function spansOf(ts, text, file) {
  const K = ts.SyntaxKind;
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.ESNext, true, scriptKind(ts, file));
  const lineStarts = [0];
  for (let i = text.indexOf('\n'); i !== -1; i = text.indexOf('\n', i + 1)) lineStarts.push(i + 1);
  // bytes[i]: the UTF-8 byte offset of UTF-16 index i, so a column costs O(1) however many
  // functions share a line (security review: one 160,000-function line took 10.6 s).
  // A surrogate pair is 4 bytes (no node starts between its halves); a lone surrogate
  // is U+FFFD, 3 bytes, as Buffer.byteLength counts it
  const bytes = new Uint32Array(text.length + 1);
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    const pair = c >= 0xd800 && c <= 0xdbff && i + 1 < text.length
      && text.charCodeAt(i + 1) >= 0xdc00 && text.charCodeAt(i + 1) <= 0xdfff;
    if (pair) { bytes[i + 1] = bytes[i] + 4; bytes[i + 2] = bytes[i] + 4; i++; continue; }
    bytes[i + 1] = bytes[i] + (c < 0x80 ? 1 : c < 0x800 ? 2 : 3);
  }
  const at = (pos) => {
    let lo = 0, hi = lineStarts.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (lineStarts[mid] <= pos) lo = mid; else hi = mid - 1; }
    return [lo + 1, bytes[pos] - bytes[lineStarts[lo]] + 1];
  };
  const anon = (node) => ({ raw: `<anonymous>:${at(node.getStart(sf))[0]}`, sentinel: true });
  const corpus = (raw) => ({ raw, sentinel: false });
  const dot = (n, member) => ({ raw: `${n.raw}.${member}`, sentinel: n.sentinel });
  const propName = (name) => {
    if (ts.isComputedPropertyName(name)) return `[${name.expression.getText(sf)}]`;
    return name.text;                                    // identifier, #private, string, number
  };
  const isDefault = (node) => (ts.getCombinedModifierFlags(node) & ts.ModifierFlags.Default) !== 0;
  // module.exports, exports.x, a.b['c'], this.x: an assignment target named by its chain
  const chain = (e) => {
    if (ts.isIdentifier(e)) return e.text;
    if (e.kind === K.ThisKeyword) return 'this';
    if (ts.isPropertyAccessExpression(e)) { const l = chain(e.expression); return l === null ? null : `${l}.${e.name.text}`; }
    if (ts.isElementAccessExpression(e) && (ts.isStringLiteralLike(e.argumentExpression) || ts.isNumericLiteral(e.argumentExpression))) {
      const l = chain(e.expression); return l === null ? null : `${l}.${e.argumentExpression.text}`;
    }
    return null;
  };
  // the name a function or class expression is bound to, or null
  const binding = (node) => {
    let n = node;
    while (n.parent && (ts.isParenthesizedExpression(n.parent) || ts.isAsExpression(n.parent)
      || ts.isSatisfiesExpression(n.parent) || ts.isTypeAssertionExpression(n.parent) || ts.isNonNullExpression(n.parent))) n = n.parent;
    const p = n.parent;
    if (!p) return null;
    if (ts.isVariableDeclaration(p) && p.initializer === n && ts.isIdentifier(p.name)) return corpus(p.name.text);
    if (ts.isPropertyAssignment(p) && p.initializer === n) return corpus(propName(p.name));
    if (ts.isPropertyDeclaration(p) && p.initializer === n && ts.isClassLike(p.parent)) return dot(className(p.parent), propName(p.name));
    if (ts.isBinaryExpression(p) && p.right === n && p.operatorToken.kind === K.EqualsToken) {
      const c = chain(p.left);
      if (c !== null) return corpus(c);
    }
    if (ts.isExportAssignment(p)) return corpus('default');
    return null;
  };
  const className = (c) => (c.name ? corpus(c.name.text) : binding(c) || (isDefault(c) ? corpus('default') : anon(c)));
  const kindOf = { [K.FunctionDeclaration]: 'function', [K.FunctionExpression]: 'function-expression', [K.ArrowFunction]: 'arrow',
    [K.MethodDeclaration]: 'method', [K.GetAccessor]: 'getter', [K.SetAccessor]: 'setter', [K.Constructor]: 'constructor' };
  const nameOf = (node) => {
    switch (node.kind) {
      case K.FunctionDeclaration:
        return node.name ? corpus(node.name.text) : isDefault(node) ? corpus('default') : anon(node);
      case K.MethodDeclaration: case K.GetAccessor: case K.SetAccessor: case K.Constructor: {
        const member = node.kind === K.Constructor ? 'constructor' : propName(node.name);
        return ts.isClassLike(node.parent) ? dot(className(node.parent), member) : corpus(member);
      }
      default:                                           // an arrow or a function expression
        return binding(node) || (node.name ? corpus(node.name.text) : anon(node));
    }
  };
  const out = [];
  const walk = (node) => {
    if (node.kind in kindOf && (node.body || node.kind === K.ArrowFunction)) {
      const [sl, sc] = at(node.getStart(sf));
      const [el, ec] = at(node.end);
      out.push([sl, sc, el, ec, kindOf[node.kind], printName(nameOf(node))]);
    }
    ts.forEachChild(node, walk);
  };
  walk(sf);
  return out.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
}

function anchors(argv) {
  const a = parseArgs(argv, ['--tool', '--root', '--files'], ['--tool', '--root', '--files']);
  const { ts } = loadTool(a['--tool']);
  const root = realDir(a['--root'], '--root');
  const { roots, missing } = readList(a['--files'], root);
  const lines = [];
  const failures = missing.map((f) => `#count\tanchor-failure\t${f}\t1`);
  for (const [real, file] of roots) {
    let found;
    try {
      found = spansOf(ts, fs.readFileSync(real, 'utf8'), file);
    } catch {
      failures.push(`#count\tanchor-failure\t${file}\t1`);
      continue;
    }
    for (const s of found) lines.push(`${file}\t${s.join('\t')}`);
  }
  return [...lines, ...failures.sort()].map((l) => l + '\n').join('');
}

const USAGE = 'usage: jsmap.js oracle --tool DIR --surface FILE [--surface FILE] --root DIR --files LIST --deps DIR [--paths FILE] [--express {4|5}]'
  + ' | anchors --tool DIR --root DIR --files LIST | surface --tool DIR --node {22|24|26}'
  + ' | surface --tool DIR --express {4|5} --base FILE | runtime --tool DIR'
  + ' | builtins --tool DIR --surface FILE';

function main(argv) {
  guard();
  const mode = argv[0];
  if (mode === 'oracle') return oracle(argv.slice(1));
  if (mode === 'anchors') return anchors(argv.slice(1));
  if (mode === 'surface') return surface(argv.slice(1));
  if (mode === 'runtime') return runtime(argv.slice(1));
  if (mode === 'builtins') return builtins(argv.slice(1));
  throw new Refused(2, USAGE);
}

try {
  const out = main(process.argv.slice(2));
  process.stdout.write(out);
} catch (e) {
  process.stderr.write(`jsmap: ${ascii(e instanceof Refused ? e.message : 'internal error: ' + (e && e.stack || e))}\n`);
  process.exitCode = e instanceof Refused ? e.code : 1;
}

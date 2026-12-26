The shape fixture (express-map slice 2, E7; C30, C33, C35, C37, C56): one Express site
per shape tag the oracle writes in its `shape=` column, run with the Node surface,
coverage/javascript-ext-express-api-surface.txt and `--express 5` (witness step 4).
`expected.tsv` is the oracle's whole output; test_jsmap.py's E7 test names each
site's tag independently of it:

- inline.ts:3 `inline-route` (a handler inline on `express.Router()`), :5 `inline-route`
  (annotated and inline on a maker-bound `app`: the claimed tags rank first);
- untyped.ts:4 `untyped-receiver` (inline on a route call whose receiver is an
  unannotated parameter typed by its default);
- typed.ts:4 `typed` (a renamed type-only import, a namespace-qualified type), :5
  `typed` (`Req & {u}`), :6 `typed` for `status`, `chain` for `.json`, :7 `typed` on a
  Node member (`http.IncomingMessage.url`);
- alias.ts:4 `alias` (a project alias of an Express type);
- wrapper.ts:4 `wrapper` (a project wrapper's callback parameter), :5 `destructured`;
- module.ts:3, :4 `module` (a named import, the default import), :6 `maker`.

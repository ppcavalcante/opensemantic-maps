// csharp-map slice 2, S91 (C91; probe-3 §1): probe-3's 01-indexer/a.cs, `// L<n>` its own lines;
// IConfiguration's indexer reads: L8, L9 (a field), L13 (a two-line access, at its first line), and
// L17, a read on an assignment's right-hand side (slice 2 review item 1); L18's write has none;
// L19 and L22's reads in an indexer write's index; L20 and L21's writes have none.
using Microsoft.AspNetCore.Http;  // L1
using Microsoft.Extensions.Configuration;  // L2
class K {  // L3
  IConfiguration _cfg;  // L4
  void M(HttpResponse res, IHeaderDictionary h, IConfiguration cfg, IHeaderDictionary? hn) {  // L5
    h["X-A"] = "1";  // L6
    var a = h["X-B"];  // L7
    // ruleid: poi-csharp-source-env--Microsoft-Extensions-Configuration-IConfiguration-Item
    var b = cfg["k"];  // L8
    // ruleid: poi-csharp-source-env--Microsoft-Extensions-Configuration-IConfiguration-Item
    var c = _cfg["k2"];  // L9
    hn?["X-C"] = "2";  // L10
    var d = hn?["X-D"];  // L11
    res.Headers["X-E"] = "3";  // L12
    // ruleid: poi-csharp-source-env--Microsoft-Extensions-Configuration-IConfiguration-Item
    var e = cfg  // L13
      ["multi"];  // L14
    // ruleid: poi-csharp-source-env--Microsoft-Extensions-Configuration-IConfiguration-Item
    d["ConnStr"] = cfg["ConnStr"];  // L17
    cfg["w"] = "x";  // L18
    var d2 = new System.Collections.Generic.Dictionary<string, int>();
    // a read in an indexer write's index (review round 2 item 2)
    // ruleid: poi-csharp-source-env--Microsoft-Extensions-Configuration-IConfiguration-Item
    d2[cfg["Key"]] = 1;  // L19
    // a chained assignment's inner target and a deconstruction's element are writes (round 2 item 7)
    cfg["a"] = cfg["b"] = "lit";  // L20
    (cfg["a"], d) = ("p", "q");  // L21
    // ruleid: poi-csharp-source-env--Microsoft-Extensions-Configuration-IConfiguration-Item
    cfg[cfg["k"]] = "x";  // L22
  }  // L15
}  // L16

// csharp-map slice 2, S91 (C91; probe-3 §1): probe-3's 01-indexer/a.cs, `// L<n>` its own lines;
// IHeaderDictionary's indexer, writes included (config writes, C91); not L12, a chain.
using Microsoft.AspNetCore.Http;  // L1
using Microsoft.Extensions.Configuration;  // L2
class K {  // L3
  IConfiguration _cfg;  // L4
  void M(HttpResponse res, IHeaderDictionary h, IConfiguration cfg, IHeaderDictionary? hn) {  // L5
    // ruleid: poi-csharp-config-header--Microsoft-AspNetCore-Http-IHeaderDictionary-Item
    h["X-A"] = "1";  // L6
    // ruleid: poi-csharp-config-header--Microsoft-AspNetCore-Http-IHeaderDictionary-Item
    var a = h["X-B"];  // L7
    var b = cfg["k"];  // L8
    var c = _cfg["k2"];  // L9
    // ruleid: poi-csharp-config-header--Microsoft-AspNetCore-Http-IHeaderDictionary-Item
    hn?["X-C"] = "2";  // L10
    // ruleid: poi-csharp-config-header--Microsoft-AspNetCore-Http-IHeaderDictionary-Item
    var d = hn?["X-D"];  // L11
    // ok: poi-csharp-config-header--Microsoft-AspNetCore-Http-IHeaderDictionary-Item
    res.Headers["X-E"] = "3";  // L12
    var e = cfg  // L13
      ["multi"];  // L14
  }  // L15
}  // L16

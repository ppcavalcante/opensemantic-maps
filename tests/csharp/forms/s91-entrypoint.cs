// csharp-map slice 2, S91 (C49 (d), C53, C91; probe-3 §2): probe-3's 04-kinds/a.cs, `// L<n>`
// its own lines, then an operator and a method group, which give no point.
using System;  // L1
using System.Diagnostics;  // L2
class K {  // L3
  void M(Process p, EventHandler h) {  // L4
    // ruleid: poi-csharp-entrypoint-event--System-Diagnostics-Process-Exited
    p.Exited += h;  // L5
    // ruleid: poi-csharp-entrypoint-event--System-Diagnostics-Process-Exited
    p  // L6
      .Exited += h;  // L7
    var q = new Process {  // L8
      StartInfo = new ProcessStartInfo("sh"),  // L9
      EnableRaisingEvents = true  // L10
    };  // L11
    var r = new ProcessStartInfo  // L12
    {  // L13
      FileName = "sh"  // L14
    };  // L15
  }  // L16
}  // L17

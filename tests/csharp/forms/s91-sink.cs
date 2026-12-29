// csharp-map slice 2, S91 (C49 (d), C53, C91; probe-3 §2): probe-3's 04-kinds/a.cs, `// L<n>`
// its own lines, then an operator and a method group, which give no point.
using System;  // L1
using System.Diagnostics;  // L2
class K {  // L3
  void M(Process p, EventHandler h) {  // L4
    p.Exited += h;  // L5
    p  // L6
      .Exited += h;  // L7
    // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-Process, poi-csharp-sink-process-exec--System-Diagnostics-Process-StartInfo
    var q = new Process {  // L8
      // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
      StartInfo = new ProcessStartInfo("sh"),  // L9
      EnableRaisingEvents = true  // L10
    };  // L11
    // ruleid: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
    var r = new ProcessStartInfo  // L12
    {  // L13
      // ok: poi-csharp-sink-process-exec--System-Diagnostics-ProcessStartInfo
      FileName = "sh"  // L14
    };  // L15
  }  // L16
}  // L17
class MethodGroup
{
    void M(System.Func<string, string> f)
    {
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        f = System.IO.File.ReadAllText;  // L101
        // ok: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        Run(File.ReadAllText);  // L102
        // ruleid: poi-csharp-sink-file-read--System-IO-File-ReadAllText
        File.ReadAllText("x");
    }
}

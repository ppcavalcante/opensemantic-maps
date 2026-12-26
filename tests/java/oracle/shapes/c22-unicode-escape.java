package shapes;

// ENGINE-NOTES §9b probe (C22): code that javac reads through a JLS 3.3 Unicode
// escape (a backslash, then u and four hex digits). Each c22-escape line is a real
// JDK use; the c22-control lines are the same uses written plainly.
class C22UnicodeEscape {
    void f(String cmd) throws Exception {
        Runtime.getRuntime().exec(cmd);                       // probe: c22-control expect: hit
        new ProcessBuilder(cmd);                              // probe: c22-control expect: hit
        Runtime.getRuntime().\u0065xec(cmd);                  // probe: c22-escape expect: hit
        \u0052untime.getRuntime().exec(cmd);                  // probe: c22-escape expect: hit
        new \u0050rocessBuilder(cmd);                         // probe: c22-escape expect: hit
        // a comment \u000a Runtime.getRuntime().exec(cmd);   // probe: c22-escape expect: hit
    }
}

package shapes;

import java.io.FilterOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.concurrent.TimeUnit;

// C40 holder-call: an instance JDK method whose receiver is a JDK field: a
// static field or enum constant by its type, or an instance field inherited
// directly from a JDK superclass
class HolderCall extends FilterOutputStream {
    HolderCall(OutputStream o) { super(o); }

    static class Console {
        static final Console out = new Console();
        void println(String s) {}
    }

    void f(String s) throws Exception {
        System.out.println(s);                           // shape: holder-call expect: hit
        java.lang.System.err.println(s);                 // shape: holder-call expect: hit
        TimeUnit.SECONDS.toNanos(1);                     // shape: holder-call expect: hit
        out.write(1);                                    // shape: holder-call expect: hit
        this.out.flush();                                // shape: holder-call expect: hit
        super.out.write(2);                              // shape: holder-call expect: hit
        Console.out.println(s);                          // shape: holder-call expect: miss
    }
}

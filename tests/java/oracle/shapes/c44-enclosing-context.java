package shapes;

import java.util.function.Supplier;
import java.util.logging.Logger;

// ENGINE-NOTES §9b probe (C44): the engine's enclosing context for code outside a
// method: a field initialiser, a static block, an instance initialiser, an enum
// constant body, a lambda in a field initialiser, and a method for comparison
class C44EnclosingContext {
    static final Logger LOG = Logger.getLogger("a");                     // probe: c44-context expect: hit
    final Supplier<Logger> lazy = () -> Logger.getLogger("b");           // probe: c44-context expect: hit

    static {
        Logger.getLogger("c");                                           // probe: c44-context expect: hit
    }

    {
        Logger.getLogger("d");                                           // probe: c44-context expect: hit
    }

    enum Mode {
        PLAIN {
            void run() {
                Logger.getLogger("e");                                   // probe: c44-context expect: hit
            }
        },
        FAST(Logger.getLogger("f"));                                     // probe: c44-context expect: hit

        Mode() {}

        Mode(Logger l) {}

        void run() {}
    }

    void method() {
        Logger.getLogger("g");                                           // probe: c44-context expect: hit
    }
}

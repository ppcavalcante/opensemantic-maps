package shapes;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;
import java.util.logging.*;
import javax.net.ssl.SSLEngine;

// C40 static-field-ref: a read of a static JDK field or enum constant (not a
// compile-time constant, which the oracle counts apart), qualified by its type
// or named bare as a switch case label
class StaticFieldRef {
    static class Levels {
        static final Object WARNING = new Object();
    }

    enum Mine { SECONDS, OTHER }

    void f(Logger log, TimeUnit u, SSLEngine eng, Mine m) {
        Object a = File.separator;                       // shape: static-field-ref expect: hit
        Object b = StandardCharsets.UTF_8;               // shape: static-field-ref expect: hit
        Object c = TimeUnit.SECONDS;                     // shape: static-field-ref expect: hit
        log.log(Level.WARNING, "x");                     // shape: static-field-ref expect: hit
        Object d = java.util.concurrent.TimeUnit.MINUTES;   // shape: static-field-ref expect: hit
        Object e = System.out;                           // shape: static-field-ref expect: hit
        Object g = Levels.WARNING;                       // shape: static-field-ref expect: miss
        switch (u) {
            case SECONDS:                                // shape: static-field-ref expect: hit
                break;
            case MINUTES:                                // shape: static-field-ref expect: hit
                break;
            default:
                break;
        }
        switch (eng.getHandshakeStatus()) {
            case NEED_TASK:                              // shape: static-field-ref expect: hit
                break;
            case FINISHED:                               // shape: static-field-ref expect: hit
                break;
            default:
                break;
        }
        switch (m) {
            case SECONDS:                                // shape: static-field-ref expect: miss
                break;
            default:
                break;
        }
    }
}

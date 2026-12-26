package shapes;

import java.util.regex.Pattern;
import java.util.logging.*;

// C40 static-call: a static JDK method called on a type name
class StaticCall {
    static class Formats {
        static String format(String f, Object a) { return f; }
    }

    void f(String s) {
        Pattern.compile(s);                    // shape: static-call expect: hit
        java.util.regex.Pattern.compile(s);    // shape: static-call expect: hit
        Logger.getLogger(s);                   // shape: static-call expect: hit
        System.getenv(s);                      // shape: static-call expect: hit
        java.lang.System.getenv(s);            // shape: static-call expect: hit
        String.format("%s", s);                // shape: static-call expect: hit
        Formats.format("%s", s);               // shape: static-call expect: miss
        Env.getenv(s);                         // shape: static-call expect: miss
    }
}

class Env {
    static String getenv(String s) { return s; }
}

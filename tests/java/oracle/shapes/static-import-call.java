package shapes;

import static java.lang.Math.max;
import static java.util.Objects.*;

// C40 static-import-call: a static JDK method called with no receiver, through a static import
class StaticImportCall {
    void f(String s) {
        max(1, 2);                             // shape: static-import-call expect: hit
        requireNonNull(s);                     // shape: static-import-call expect: hit
        Calc.max(1, 2);                        // shape: static-import-call expect: miss
    }
}

class Calc {
    static int max(int a, int b) { return a; }
}

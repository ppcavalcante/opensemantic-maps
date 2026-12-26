package shapes;

import java.io.FilterOutputStream;
import java.io.IOException;
import java.io.OutputStream;

// C40 ctor-chain: an explicit super(..) call to a JDK constructor
class CtorChain extends IOException {
    CtorChain(String m) {
        super(m);                                        // shape: ctor-chain expect: hit
    }

    static class Out extends FilterOutputStream {
        Out(OutputStream o) {
            super(o);                                    // shape: ctor-chain expect: hit
        }
    }

    static class Failure extends RuntimeException {
        Failure(Throwable t) {
            super(t);                                    // shape: ctor-chain expect: hit
        }
    }

    static class Mid {
        Mid(String s) {}
    }

    static class Leaf extends Mid {
        Leaf(String s) {
            super(s);                                    // shape: ctor-chain expect: miss
        }
    }
}

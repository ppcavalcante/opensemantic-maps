package shapes;

import java.util.List;
import java.util.stream.Collectors;

// C40 chain-call: an instance JDK method whose receiver is the result of a JDK
// method with a concrete declared return type
class ChainCall {
    static class Names {
        Names map(Object f) { return this; }
        int count() { return 0; }
        int collect(Object c) { return 0; }
    }

    void f(Object o, List<String> l, StringBuilder sb, Names n, Thread t) throws Exception {
        Runtime.getRuntime().exec("x");                          // shape: chain-call expect: hit
        o.getClass().getName();                                  // shape: chain-call expect: hit
        sb.append("a").append("b");                              // shape: chain-call expect: hit
        l.stream().map(x -> x).collect(Collectors.toList());     // shape: chain-call expect: hit
        String.valueOf(1).trim();                                // shape: chain-call expect: hit
        Thread.currentThread().interrupt();                      // shape: chain-call expect: hit
        t.getName().isEmpty();                                   // shape: chain-call expect: hit
        getClass().getName();                                    // shape: chain-call expect: hit
        n.map(null).collect(null);                               // shape: chain-call expect: miss
    }
}

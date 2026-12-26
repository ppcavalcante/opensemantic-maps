package shapes;

import java.util.List;
import java.util.Map;

// C40 var-receiver-call: the receiver is a local or parameter with no written
// type: a `var` local, or an implicitly typed lambda parameter
class VarReceiverCall {
    static class Buf {
        Buf append(String s) { return this; }
    }

    void f(List<String> l, Map<String, String> m, String s) {
        var sb = new StringBuilder();
        sb.append(s);                                    // shape: var-receiver-call expect: hit
        var e2 = m.entrySet().iterator().next();
        e2.getKey();                                     // shape: var-receiver-call expect: hit
        for (var e : m.entrySet()) {
            e.getValue();                                // shape: var-receiver-call expect: hit
        }
        l.forEach(x -> x.trim());                        // shape: var-receiver-call expect: hit
        var b = new Buf();
        b.append(s);                                     // shape: var-receiver-call expect: miss
    }
}

package shapes;

import java.util.List;
import java.util.Map;

// C40 untyped-chain-call (split from chain-call in slice 4): an instance JDK method
// whose receiver is the result of a project method, or of a JDK method whose
// declared return type is a type variable (List.get, Map.get)
class UntypedChainCall {
    String helper() { return "x"; }

    static String shelper() { return "x"; }

    static class Box {
        String trim() { return ""; }
    }

    Box box() { return new Box(); }

    void f(List<String> l, Map<String, String> m) {
        helper().trim();                                 // shape: untyped-chain-call expect: hit
        shelper().trim();                                // shape: untyped-chain-call expect: hit
        l.get(0).trim();                                 // shape: untyped-chain-call expect: hit
        m.get("k").isEmpty();                            // shape: untyped-chain-call expect: hit
        box().trim();                                    // shape: untyped-chain-call expect: miss
    }
}

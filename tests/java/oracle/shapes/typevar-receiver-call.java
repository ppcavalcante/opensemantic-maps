package shapes;

import java.util.List;

// C40 typevar-receiver-call (split in slice 4 from receiver-call and
// subtype-receiver-call): an instance JDK method whose receiver's static type is a
// type variable; the oracle keys the id on the variable's bound
class TypevarReceiverCall<E extends CharSequence> {
    E field;

    static class Text {
        int length() { return 0; }
    }

    <X extends CharSequence> void f(X x, E e, Text t) {
        x.length();                                      // shape: typevar-receiver-call expect: hit
        field.length();                                  // shape: typevar-receiver-call expect: hit
        e.charAt(0);                                     // shape: typevar-receiver-call expect: hit
        t.length();                                      // shape: typevar-receiver-call expect: miss
    }
}

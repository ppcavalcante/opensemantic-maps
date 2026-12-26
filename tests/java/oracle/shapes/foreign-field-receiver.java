package shapes;

import java.awt.Point;
import java.nio.ByteBuffer;
import java.util.List;

// C40 foreign-field-receiver (split in slice 4 from receiver-call,
// subtype-receiver-call, instance-field-ref and field-write): a JDK member used on a
// receiver that is a project field no class enclosing the use declares: an
// inherited field, or another object's field. ForeignBase is a project class
// declared in another file, with fields `List<String> inherited` and `ByteBuffer data`.
class ForeignFieldReceiver extends ForeignBase {
    static class Holder {
        List<String> items;
        static StringBuilder SB = new StringBuilder();
        ByteBuffer bb;
        Point pt;
        Text text;
    }

    static class Text {
        Text append(String s) { return this; }
    }

    static class Local {
        protected List<String> items;
    }

    static class Sub extends Local {
        void g(String s) {
            items.add(s);                                // shape: foreign-field-receiver expect: hit
            super.items.add(s);                          // shape: foreign-field-receiver expect: hit
        }
    }

    void f(Holder h, String s) {
        inherited.add(s);                                // shape: foreign-field-receiver expect: hit
        this.inherited.add(s);                           // shape: foreign-field-receiver expect: hit
        h.items.add(s);                                  // shape: foreign-field-receiver expect: hit
        Holder.SB.append(s);                             // shape: foreign-field-receiver expect: hit
        h.bb.remaining();                                // shape: foreign-field-receiver expect: hit
        data.remaining();                                // shape: foreign-field-receiver expect: hit
        int x = h.pt.x;                                  // shape: foreign-field-receiver expect: hit
        h.pt.y = 2;                                      // shape: foreign-field-receiver expect: hit
        h.text.append(s);                                // shape: foreign-field-receiver expect: miss
    }
}

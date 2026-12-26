package shapes;

import java.io.FileInputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.List;
import java.util.Set;

// C40 subtype-receiver-call: an instance JDK method keyed on a JDK supertype of
// the receiver's static type (ByteBuffer -> java.nio.Buffer.remaining)
class SubtypeReceiverCall {
    private final ByteBuffer field = ByteBuffer.allocate(8);

    static class Chunk {
        int remaining() { return 0; }
    }

    void f(FileInputStream in, List<String> l, Set<String> st, Chunk ch) {
        ByteBuffer bb = ByteBuffer.allocate(8);
        bb.remaining();                                  // shape: subtype-receiver-call expect: hit
        field.position();                                // shape: subtype-receiver-call expect: hit
        in.mark(1);                                      // shape: subtype-receiver-call expect: hit
        l.stream();                                      // shape: subtype-receiver-call expect: hit
        st.stream();                                     // shape: subtype-receiver-call expect: hit
        try {
            in.read();
        } catch (IOException e) {
            e.getMessage();                              // shape: subtype-receiver-call expect: hit
        }
        try {
            in.read();
        } catch (IOException e) {
            e.getCause();                                // shape: subtype-receiver-call expect: hit
        } finally {
            st.clear();
        }
        ch.remaining();                                  // shape: subtype-receiver-call expect: miss
    }
}

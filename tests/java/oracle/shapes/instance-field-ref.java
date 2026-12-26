package shapes;

import java.awt.Point;
import java.io.FilterOutputStream;
import java.io.IOException;
import java.io.OutputStream;

// C40 instance-field-ref: a read of an instance JDK field, on a typed receiver or
// inherited directly from a JDK superclass
class InstanceFieldRef extends FilterOutputStream {
    InstanceFieldRef(OutputStream o) { super(o); }

    static class Pt {
        int x;
    }

    void f(Point p, Pt q) throws IOException {
        int a = p.x;                                     // shape: instance-field-ref expect: hit
        Point loc = new Point();
        int b = loc.y;                                   // shape: instance-field-ref expect: hit
        Object c = out;                                  // shape: instance-field-ref expect: hit
        Object d = this.out;                             // shape: instance-field-ref expect: hit
        int e = q.x;                                     // shape: instance-field-ref expect: miss
    }

    void g(byte[] out) throws IOException {
        write(out, 0, 4);                                // shape: instance-field-ref expect: miss
    }
}

package shapes;

import java.awt.Point;
import java.io.InterruptedIOException;

// C40 field-write: an assignment, compound assignment, ++ or -- of a JDK field
class FieldWrite {
    static class Pt {
        int x;
    }

    void f(Point p, InterruptedIOException ie, Pt q) {
        p.x = 3;                                         // shape: field-write expect: hit
        p.y += 2;                                        // shape: field-write expect: hit
        p.x++;                                           // shape: field-write expect: hit
        ie.bytesTransferred = 4;                         // shape: field-write expect: hit
        q.x = 3;                                         // shape: field-write expect: miss
    }
}

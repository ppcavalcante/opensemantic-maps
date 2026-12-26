package shapes;

import java.io.FilterOutputStream;
import java.io.OutputStream;

// C40 project-super-member (split in slice 4 from this-call, holder-call,
// instance-field-ref and field-write): a JDK member inherited through a project
// superclass, used with no receiver or on this or super (a method called, a field
// read, or a call on such a field). ProjectSuperBase is a project class declared
// in another file that extends Thread.
class ProjectSuperMember extends ProjectSuperBase {
    void f() {
        start();                                         // shape: project-super-member expect: hit
        this.setName("x");                               // shape: project-super-member expect: hit
    }

    static class Mid extends FilterOutputStream {
        Mid(OutputStream o) { super(o); }
    }

    static class Leaf extends Mid {
        Leaf(OutputStream o) { super(o); }

        void g() throws Exception {
            out.write(1);                                // shape: project-super-member expect: hit
            flush();                                     // shape: project-super-member expect: hit
            Object o = this.out;                         // shape: project-super-member expect: hit
        }
    }

    static class Plain {
        void start() {}

        void h() {
            start();                                     // shape: project-super-member expect: miss
        }
    }
}

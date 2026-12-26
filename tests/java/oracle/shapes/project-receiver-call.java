package shapes;

import java.io.FileInputStream;
import java.io.IOException;

// C40 project-receiver-call: an instance JDK method whose receiver's static type
// is a project type (a project subclass, enum or interface)
class ProjectReceiverCall {
    static class MyStream extends FileInputStream {
        MyStream(String n) throws IOException { super(n); }
    }

    enum Color { RED, GREEN }

    static class Worker extends Thread {
    }

    void f(MyStream ms, Color c, Worker w) throws IOException {
        ms.read();                                       // shape: project-receiver-call expect: hit
        c.compareTo(Color.GREEN);                        // shape: project-receiver-call expect: hit
        w.start();                                       // shape: project-receiver-call expect: hit
        w.getClass();                                    // shape: project-receiver-call expect: hit
    }

    static class Job {
        void start() {}
    }

    void g(Job j) {
        j.start();                                       // shape: project-receiver-call expect: miss
    }
}

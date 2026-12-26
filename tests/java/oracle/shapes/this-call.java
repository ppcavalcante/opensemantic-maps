package shapes;

import java.util.HashMap;

// C40 this-call: an instance JDK method called with no receiver, or on this or
// super, in a class that extends the declaring JDK type directly (or any class,
// for java.lang.Object's methods)
class ThisCall extends Thread {
    synchronized void f() throws InterruptedException {
        start();                                         // shape: this-call expect: hit
        this.setName("x");                               // shape: this-call expect: hit
        super.interrupt();                               // shape: this-call expect: hit
        getClass();                                      // shape: this-call expect: hit
        notifyAll();                                     // shape: this-call expect: hit
        wait(1);                                         // shape: this-call expect: hit
        Runnable r = () -> setDaemon(true);              // shape: this-call expect: hit
    }

    public void run() {
        super.run();                                     // shape: this-call expect: hit
    }

    class Inner {
        void h() {
            ThisCall.this.interrupt();                   // shape: this-call expect: hit
            synchronized (ThisCall.this) {
                ThisCall.this.notifyAll();               // shape: this-call expect: hit
            }
        }
    }

    static class Table extends HashMap<String, String> {
        void g() {
            put("k", "v");                               // shape: this-call expect: hit
        }
    }

    static class Plain {
        void h() {
            Thread t = new Thread() {
                public void run() {
                    setName("y");                        // shape: this-call expect: hit
                }
            };
            start();                                     // shape: this-call expect: miss
        }

        void start() {}
    }
}

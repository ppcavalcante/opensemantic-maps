package shapes;

import java.io.InputStream;
import java.util.Comparator;
import java.util.concurrent.Callable;

// C40 anonymous-new: an anonymous subclass of a JDK class or interface
class AnonymousNew {
    interface Task {
        void run();
    }

    void f() {
        InputStream in = new InputStream() {             // shape: anonymous-new expect: hit
            public int read() { return 0; }
        };
        Runnable r = new Runnable() {                    // shape: anonymous-new expect: hit
            public void run() {}
        };
        Callable<String> c = new Callable<String>() {    // shape: anonymous-new expect: hit
            public String call() { return ""; }
        };
        Comparator<String> cmp = new Comparator<>() {    // shape: anonymous-new expect: hit
            public int compare(String a, String b) { return 0; }
        };
        Thread t = new Thread("n") {                     // shape: anonymous-new expect: hit
        };
        Task k = new Task() {                            // shape: anonymous-new expect: miss
            public void run() {}
        };
    }
}

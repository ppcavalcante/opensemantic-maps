package shapes;

import java.io.FileInputStream;
import java.io.IOException;
import java.util.*;

// C40 new: a JDK class instantiated with `new`
class New {
    static class ArrayList2<T> {
    }

    void f(String s) throws IOException {
        new java.io.File(s);                             // shape: new expect: hit
        new FileInputStream(s);                          // shape: new expect: hit
        new StringBuilder();                             // shape: new expect: hit
        List<String> a = new ArrayList<>();              // shape: new expect: hit
        List<String> b = new ArrayList<String>();        // shape: new expect: hit
        Map<String, Integer> c = new HashMap<>();        // shape: new expect: hit
        Map<String, Integer> d = new HashMap<String, Integer>(4);   // shape: new expect: hit
        throw new IOException("x");                      // shape: new expect: hit
    }

    void g() {
        new ArrayList2<String>();                        // shape: new expect: miss
    }
}

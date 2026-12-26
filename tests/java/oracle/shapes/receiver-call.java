package shapes;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.net.URISyntaxException;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;
import java.util.logging.Logger;
import java.util.regex.Pattern;

// C40 receiver-call: an instance JDK method whose receiver's static type is the
// id's own type, the receiver typed where the engine can see it: a local, a
// parameter, a field of an enclosing class, or the expression itself
class ReceiverCall {
    private static final Logger LOGGER = Logger.getLogger("x");
    private final StringBuilder buf = new StringBuilder();
    private List<String> names;

    static class Text {
        String trim() { return ""; }
    }

    static class Entry {
        String getKey() { return ""; }
    }

    class Inner {
        void g(String s) {
            names.add(s);                                // shape: receiver-call expect: hit
        }
    }

    void g(List<Pattern> ps, Pattern[] pa, Map<String, Integer> m, Object o, Class<?>[] ks, Entry mine, String s) {
        for (Pattern p : ps) p.matcher(s);               // shape: receiver-call expect: hit
        for (Pattern p : pa) p.matcher(s);               // shape: receiver-call expect: hit
        for (final Pattern p : ps) p.matcher(s);         // shape: receiver-call expect: hit
        for (Map.Entry<String, Integer> en : m.entrySet()) en.getKey();   // shape: receiver-call expect: hit
        if (o instanceof Pattern p1) p1.matcher(s);      // shape: receiver-call expect: hit
        for (Pattern p6 = ps.get(0); p6 != null; p6 = null) p6.matcher(s);   // shape: receiver-call expect: hit
        for (Iterator<Pattern> it = ps.iterator(); it.hasNext(); ) it.next();   // shape: receiver-call expect: hit
        ((Map<?, ?>) o).entrySet();                      // shape: receiver-call expect: hit
        ks[0].getName();                                 // shape: receiver-call expect: hit
        mine.getKey();                                   // shape: receiver-call expect: miss
    }

    void f(String s, List<String> l, Map<String, Integer> m, Object o, String[] arr, Text t,
           List<? extends CharSequence> w, boolean b, Class<?> k) throws IOException {
        s.trim();                                        // shape: receiver-call expect: hit
        String local = s;
        local.trim();                                    // shape: receiver-call expect: hit
        l.add(s);                                        // shape: receiver-call expect: hit
        m.put(s, 1);                                     // shape: receiver-call expect: hit
        w.get(0);                                        // shape: receiver-call expect: hit
        buf.append(s);                                   // shape: receiver-call expect: hit
        this.buf.append(s);                              // shape: receiver-call expect: hit
        names.add(s);                                    // shape: receiver-call expect: hit
        LOGGER.info(s);                                  // shape: receiver-call expect: hit
        ReceiverCall.LOGGER.info(s);                     // shape: receiver-call expect: hit
        ((String) o).trim();                             // shape: receiver-call expect: hit
        "x".trim();                                      // shape: receiver-call expect: hit
        (b ? s : "y").trim();                            // shape: receiver-call expect: hit
        new StringBuilder().append(s);                   // shape: receiver-call expect: hit
        ReceiverCall.class.getName();                    // shape: receiver-call expect: hit
        List.class.isAssignableFrom(k);                  // shape: receiver-call expect: hit
        ForeignBase.class.getName();                     // shape: receiver-call expect: hit
        arr[0].trim();                                   // shape: receiver-call expect: hit
        for (String e : l) e.trim();                     // shape: receiver-call expect: hit
        try (BufferedReader r = new BufferedReader(new FileReader(s))) {
            r.readLine();                                // shape: receiver-call expect: hit
        }
        try {
            new java.net.URI(s);
        } catch (URISyntaxException e) {
            e.getInput();                                // shape: receiver-call expect: hit
        } finally {
            s.trim();                                    // shape: receiver-call expect: hit
        }
        Consumer<String> c = (String x) -> x.trim();     // shape: receiver-call expect: hit
        Runnable r = () -> names.add(s);                 // shape: receiver-call expect: hit
        t.trim();                                        // shape: receiver-call expect: miss
    }
}

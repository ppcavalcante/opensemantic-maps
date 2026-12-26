package shapes;

import java.util.Map;
import java.util.Map.Entry;
import java.lang.Thread.State;

// ENGINE-NOTES §9b probe (C14): a rule written with a canonical nested name
// (java.util.Map.Entry, java.lang.Thread.State) against each way code names the type
class C14NestedNames {
    static class Outer {
        static class Entry {
            String getKey() { return ""; }
        }
    }

    void f(Map<String, String> m, Map.Entry<String, String> a, Entry<String, String> b,
           java.util.Map.Entry<String, String> c, Outer.Entry d) {
        a.getKey();                                      // probe: c14-nested expect: hit
        b.getKey();                                      // probe: c14-nested expect: hit
        c.getKey();                                      // probe: c14-nested expect: hit
        Object s1 = Thread.State.NEW;                    // probe: c14-java-lang-implicit expect: hit
        Object s2 = State.RUNNABLE;                      // probe: c14-nested expect: hit
        Object s3 = java.lang.Thread.State.BLOCKED;      // probe: c14-nested expect: hit
        Map.Entry.comparingByKey();                      // probe: c14-nested expect: hit
        d.getKey();                                      // probe: c14-nested expect: miss
    }
}

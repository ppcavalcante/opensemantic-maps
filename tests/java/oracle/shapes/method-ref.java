package shapes;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.function.Predicate;
import java.util.stream.Collectors;

// C40 method-ref: a JDK method named by a method reference, on a type or on a
// receiver expression
class MethodRef {
    static class Text {
        static String trim(String s) { return s; }
    }

    void f(List<String> l, String host, Map<String, String> props) {
        l.stream().map(String::trim).collect(Collectors.toList());     // shape: method-ref expect: hit
        Predicate<String> p = Predicate.not(String::isEmpty);          // shape: method-ref expect: hit
        Function<Duration, Long> h = Duration::toHours;                // shape: method-ref expect: hit
        Function<Map.Entry<String, String>, String> k = Map.Entry::getKey;   // shape: method-ref expect: hit
        Predicate<String> e = host::endsWith;                          // shape: method-ref expect: hit
        Function<String, String> g = props::get;                       // shape: method-ref expect: hit
        Function<String, String> t = Text::trim;                       // shape: method-ref expect: miss
    }
}

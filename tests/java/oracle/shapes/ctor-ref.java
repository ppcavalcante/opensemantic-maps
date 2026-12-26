package shapes;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;
import java.util.function.Supplier;
import java.util.stream.Collectors;

// C40 ctor-ref: a JDK constructor named by a constructor reference
class CtorRef {
    static class Bag {
    }

    void f(List<String> l) {
        l.stream().collect(Collectors.toCollection(ArrayList::new));   // shape: ctor-ref expect: hit
        Function<String, java.io.File> mk = java.io.File::new;         // shape: ctor-ref expect: hit
        Supplier<StringBuilder> sb = StringBuilder::new;               // shape: ctor-ref expect: hit
        Supplier<Bag> b = Bag::new;                                    // shape: ctor-ref expect: miss
    }
}

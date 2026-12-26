package shapes;

import java.lang.annotation.Documented;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

// C40 annotation: a use of a JDK annotation type
@Retention(RetentionPolicy.RUNTIME)                      // shape: annotation expect: hit
@Target({ElementType.METHOD, ElementType.TYPE})          // shape: annotation expect: hit
@Documented                                              // shape: annotation expect: hit
@interface Mine {
}

@Deprecated                                              // shape: annotation expect: hit
class Annotation {
    @java.lang.Deprecated                                // shape: annotation expect: hit
    private int field;

    @Override                                            // shape: annotation expect: hit
    public String toString() { return ""; }

    @SuppressWarnings("unchecked")                       // shape: annotation expect: hit
    void f(@Deprecated int p) {                          // shape: annotation expect: hit
        @SuppressWarnings("x") int v = 1;                // shape: annotation expect: hit
    }

    @Mine                                                // shape: annotation expect: miss
    void g() {}
}

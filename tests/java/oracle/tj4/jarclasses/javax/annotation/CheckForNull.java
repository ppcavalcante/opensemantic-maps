// TJ4 canary (java-map T11): compiled at test time into the canary jar, so a jar
// class in a JDK-like package reaches a clean corpus file; never a JDK element
package javax.annotation;

public @interface CheckForNull {
    String reason() default "";
}

// a stand-in for SpotBugs' annotation, so the fixture compiles with no jar
package edu.umd.cs.findbugs.annotations;

public @interface SuppressFBWarnings {
    String[] value() default {};
    String justification() default "";
}

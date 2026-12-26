// TJ4 canary (java-map T11): a source file in a JDK package, carried by a jar on
// the classpath; javac must never compile it (-sourcepath is an empty directory)
package java.util;

public class Canary {
    public static void fire() {}
}

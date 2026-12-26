package q;

class Broken {
    void f() {
        new java.io.File("b").delete();
        undefinedMethod();
    }
}

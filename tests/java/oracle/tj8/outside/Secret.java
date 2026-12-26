// TJ8 canary (java-map T13): outside the corpus root, reached only through a symlink
class Secret {
    void f(String c) throws Exception {
        Runtime.getRuntime().exec(c);
    }
}

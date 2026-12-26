class E {
    void f(String x) throws Exception {
        // \u000a Runtime.getRuntime().exec(x);
        new java.io.File(x);
        String s = "\\u0041".trim();
    }
}

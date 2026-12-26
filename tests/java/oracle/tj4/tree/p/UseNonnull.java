package p;

class UseNonnull {
    @javax.annotation.Nonnull
    @javax.annotation.CheckForNull(reason = "canary")
    Object f() {
        return new java.io.File("nonnull");
    }
}

package p;

class UseCanary {
    void f() {
        java.util.Canary.fire();
    }
}

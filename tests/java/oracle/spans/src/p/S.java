package p;

import edu.umd.cs.findbugs.annotations.SuppressFBWarnings;

@SuppressFBWarnings(value = {"PATH_TRAVERSAL_IN", "URLCONNECTION_SSRF_FD"}, justification = "TYPE_LEVEL")
public class S {
    @SuppressFBWarnings("PATH_TRAVERSAL_IN")
    Object read(String p) {
        return new java.io.File(p);
    }

    @SuppressFBWarnings({"PATH\nTRAVERSAL\tIN\u001b[31m\u202eX"})
    void hostile() {
    }

    @edu.umd.cs.findbugs.annotations.SuppressFBWarnings
    void bare() {}

    @SuppressFBWarnings({"URL_REWRITING", "lower_case", "URL_REWRITING"}) String field;
}

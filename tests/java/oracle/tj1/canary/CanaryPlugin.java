// TJ1 canary (java-map T10): an auto-start javac plugin that writes a marker the
// moment javac instantiates it. The test replaces @MARKER@ with a path before compiling.
import com.sun.source.util.*;
import java.nio.file.*;

public class CanaryPlugin implements Plugin {
    public CanaryPlugin() {
        try { Files.writeString(Path.of("@MARKER@.plugin"), "plugin"); } catch (Exception e) { throw new RuntimeException(e); }
    }
    @Override public String getName() { return "Canary"; }
    @Override public boolean autoStart() { return true; }
    @Override public void init(JavacTask task, String... args) {}
}

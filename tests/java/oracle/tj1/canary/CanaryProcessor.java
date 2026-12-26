// TJ1 canary (java-map T10): an annotation processor that writes a marker the
// moment javac loads it. The test replaces @MARKER@ with a path before compiling.
import java.nio.file.*;
import java.util.Set;
import javax.annotation.processing.*;
import javax.lang.model.SourceVersion;
import javax.lang.model.element.TypeElement;

public class CanaryProcessor extends AbstractProcessor {
    public CanaryProcessor() {
        try { Files.writeString(Path.of("@MARKER@.processor"), "processor"); } catch (Exception e) { throw new RuntimeException(e); }
    }
    @Override public Set<String> getSupportedAnnotationTypes() { return Set.of("*"); }
    @Override public SourceVersion getSupportedSourceVersion() { return SourceVersion.latestSupported(); }
    @Override public boolean process(Set<? extends TypeElement> a, RoundEnvironment r) { return false; }
}

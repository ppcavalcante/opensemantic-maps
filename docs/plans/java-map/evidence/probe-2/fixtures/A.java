package q;
import java.io.IOException;
import org.missing.BoundedInputStream;
public class A extends java.io.FilterInputStream { A() { super(null); }
    private final class B extends BoundedInputStream {
        B() { super(null); }
        @Override
        public int read(final byte[] b, final int off, final int len) throws IOException {
            return super.read(b, off, len);
        }
    }
}

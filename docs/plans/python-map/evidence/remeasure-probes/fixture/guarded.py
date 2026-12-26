# the `import` branch: name plus an `import G` guard (probe-3 prefix semantics).
import zipfile
import tarfile
import http.server


def by_name(z):
    return z.namelist()  # EXPECT zipfile.ZipFile.namelist call import MATCH


def method_ctor(tf, n):
    m = tf.getmember(n)
    return m.name  # EXPECT tarfile.TarInfo.name read main MATCH


def write_attr(tf, f):
    tf.extraction_filter = f  # EXPECT tarfile.TarFile.extraction_filter write import MATCH


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.path = "/x"  # EXPECT http.server.BaseHTTPRequestHandler.path read import NO-MATCH
        return self.path  # EXPECT http.server.BaseHTTPRequestHandler.path read import MATCH

    def do_POST(self, other):
        other.path = self.path  # EXPECT http.server.BaseHTTPRequestHandler.path read import MATCH

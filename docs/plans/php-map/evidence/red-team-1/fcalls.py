import os, re, sys, collections, subprocess
sys.path.insert(0, '.')
import mhelp
s = open('map.php').read()
a = s.index('const FUNCTIONS'); b = s.index('const CONSTANTS')
CORE = set("apache bcmath bz2 calendar Core ctype curl date dba dom enchant exif FFI fileinfo filter fpm ftp gd gettext gmp hash iconv imap interbase intl json ldap libxml mbstring mcrypt mssql mysql mysqli oci8 odbc openssl pcntl pcre PDO pdo_ibm pdo_mysql pdo_pgsql pdo_sqlite pgsql Phar posix pspell random readline recode Reflection regex session shmop SimpleXML snmp soap sockets sodium SPL sqlite3 standard sybase sysvmsg sysvsem sysvshm tidy tokenizer wddx xml xmlreader xmlwriter xmlrpc xsl zip zlib".split())
fn = {k.lower(): p.split('/')[0] for k, p in re.findall(r"'([^']+)' => '([^']+)'", s[a:b]) if '\\' not in k}
root = sys.argv[1]; excl = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
files = subprocess.run(['git', '-C', root, 'ls-files', '*.php', '*.phtml'], capture_output=True, text=True).stdout.split('\n')
call = re.compile(r"(?<![\w$>:\\])\\?([A-Za-z_]\w*)\s*\(")
decl = re.compile(r"function\s+&?\s*([A-Za-z_]\w*)\s*\(", re.I)
C = collections.Counter(); D = collections.Counter(); own = set()
for f in files:
    if not f or (excl and excl.search(f)): continue
    p = os.path.join(root, f)
    if os.path.islink(p) or not os.path.isfile(p): continue
    t = mhelp.strip_comments(open(p, encoding='utf-8', errors='replace').read())
    own |= {m.lower() for m in decl.findall(t)}
    for m in call.finditer(t):
        n = m.group(1).lower()
        if t[max(0, m.start()-9):m.start()].rstrip().endswith('function'): continue
        if n in fn: C[n] += 1; D[fn[n]] += 1
shadow = {n for n in C if n in own}
tot = sum(C.values()); core = sum(v for n, v in C.items() if fn[n] in CORE)
print('builtin-name calls', tot, 'in CORE dirs', core, 'distinct', len(C), 'own-declared same name', sorted(shadow)[:20], sum(C[n] for n in shadow))
print('dirs', D.most_common(12))
print('top', C.most_common(25))

#!/usr/bin/env python3
"""secfloor.py <root> <files-list>: @SuppressFBWarnings annotations carrying a
security key (find-sec-bugs / SpotBugs SECURITY category), with the kind of
declaration they annotate (heuristic: the first following line that is not an
annotation continuation)."""
import re, sys, collections, pathlib
SEC = set("""URLCONNECTION_SSRF_FD PATH_TRAVERSAL_IN PATH_TRAVERSAL_OUT UNENCRYPTED_SOCKET UNENCRYPTED_SERVER_SOCKET
OBJECT_DESERIALIZATION DESERIALIZATION_GADGET IMPROPER_UNICODE WEAK_TRUST_MANAGER WEAK_HOSTNAME_VERIFIER
INFORMATION_EXPOSURE_THROUGH_AN_ERROR_MESSAGE FORMAT_STRING_MANIPULATION REDOS HARD_CODE_PASSWORD HARD_CODE_KEY
CIPHER_INTEGRITY STATIC_IV WEAK_MESSAGE_DIGEST_MD5 WEAK_MESSAGE_DIGEST_SHA1 PREDICTABLE_RANDOM COMMAND_INJECTION
URL_REWRITING XSS_SERVLET XSS_REQUEST_WRAPPER HTTPONLY_COOKIE INSECURE_COOKIE UNVALIDATED_REDIRECT
REQUESTDISPATCHER_FILE_DISCLOSURE FILE_UPLOAD_FILENAME GROOVY_SHELL XXE_DOCUMENT XXE_SAXPARSER XXE_XMLREADER
XXE_XMLSTREAMREADER XXE_DTD_TRANSFORM_FACTORY XXE_XSLT_TRANSFORM_FACTORY SQL_INJECTION SQL_INJECTION_JDBC
LDAP_INJECTION XPATH_INJECTION SCRIPT_ENGINE_INJECTION EL_INJECTION CRLF_INJECTION_LOGS HTTP_RESPONSE_SPLITTING
DMI_CONSTANT_DB_PASSWORD DMI_EMPTY_DB_PASSWORD SQL_NONCONSTANT_STRING_PASSED_TO_EXECUTE
SQL_PREPARED_STATEMENT_GENERATED_FROM_NONCONSTANT_STRING PT_ABSOLUTE_PATH_TRAVERSAL PT_RELATIVE_PATH_TRAVERSAL
HRS_REQUEST_PARAMETER_TO_HTTP_HEADER HRS_REQUEST_PARAMETER_TO_COOKIE XSS_REQUEST_PARAMETER_TO_SERVLET_WRITER
SSL_CONTEXT DEFAULT_HTTP_CLIENT TRUST_BOUNDARY_VIOLATION PERMISSIVE_CORS SPRING_ENDPOINT JAXRS_ENDPOINT
SERVLET_PARAMETER SERVLET_HEADER COOKIE_USAGE""".split())
root, lst = pathlib.Path(sys.argv[1]), sys.argv[2]
n = 0; kinds = collections.Counter(); keys = collections.Counter(); ex = []
for rel in open(lst).read().split():
    text = (root / rel).read_text(encoding="utf-8", errors="replace").splitlines()
    for i, l in enumerate(text):
        if not re.search(r"@(edu\.umd\.cs\.findbugs\.annotations\.)?SuppressFBWarnings\b", l): continue
        # collect the annotation text up to balanced parens
        j, depth, blob = i, 0, ""
        while j < len(text):
            blob += text[j] + " "
            depth += text[j].count("(") - text[j].count(")")
            if depth <= 0 and "(" in blob or ("(" not in blob and j > i): break
            j += 1
        vals = blob.split("justification")[0]
        k = [x for x in re.findall(r'"([^"]+)"', vals) if x in SEC]
        if not k: continue
        n += 1; keys.update(k)
        nxt = ""
        for m in range(j + 1, min(j + 8, len(text))):
            s = text[m].strip()
            if s and not s.startswith("@") and not s.startswith("//"): nxt = s; break
        if re.search(r"\b(class|interface|enum|record)\b", nxt): kind = "type"
        elif re.search(r"\)\s*(throws [\w.,\s]+)?\{?\s*$", nxt) and "=" not in nxt.split("(")[0]: kind = "method/ctor"
        elif re.match(r"(private|protected|public|static|final|\s)*[\w<>\[\],.? ]+\s+\w+\s*(=|;)", nxt) and \
             re.match(r"(private|protected|public|static)", nxt): kind = "field"
        else: kind = "local/other"
        kinds[kind] += 1
        if len(ex) < 3: ex.append(f"{rel}:{i+1}: {' '.join(blob.split())[:120]} -> {nxt[:70]}")
print(f"security @SuppressFBWarnings annotations: {n}; targets {dict(kinds)}")
print("  keys:", dict(keys.most_common()))
for e in ex: print("   ", e)

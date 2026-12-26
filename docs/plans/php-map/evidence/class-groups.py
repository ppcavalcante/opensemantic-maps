#!/usr/bin/env python3
"""
Assign every PHP surface id to the classification slice that decides it (php-map C97, C121);
stdout is evidence/class-groups.tsv, one line per distinct id, `<group>\t<id>`, sorted by group,
then by id in code-point order. No header or comment line.

    .venv/bin/python docs/plans/php-map/evidence/class-groups.py > docs/plans/php-map/evidence/class-groups.tsv

The groups are the slices (C97 as amended by C121):

    8   request input and process: superglobals, the constructs but `echo` and `print`, Core,
        the SAPIs, session, filter, pcntl, posix, FFI, Reflection, and standard's exec, env
        and process functions
    9   output: `echo`, `print`, and the functions whose effect is writing to the output
    10  files and streams
    11  network and URLs
    12  databases
    13  crypto and randomness
    14  parsing, serialization and XML
    15  everything else

An id's package is its first dot-separated segment (`standard.exec` -> `standard`; the surface's
`# package` header lines name the same 73). A package whose effect is one group goes there
whole (PACKAGES). A mixed package is split by the commented name rules below (MIXED): a rule
names the id's member path after the package, and a class or interface name covers its members
too (`SPL.SplFileObject` and `SPL.SplFileObject.fgets`). Each mixed package's rules end in an
explicit default, which the comment beside it states.

Exit 1 when: the surface has no ids; an id's package is in neither table (it cannot be placed);
a package of the tables, or a name of a rule, is not in the surface (a typo would silently move
ids to a default); or a group 8-15 would be empty.

The surface's ids are the first column of `coverage/php-api-surface.txt`, on lines that are not
empty and do not start with `#`. An id on two rows (none today: 6,016 rows, 6,016 ids) is printed
once.
"""
import collections, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
SURFACE = ROOT / "coverage/php-api-surface.txt"
GROUPS = range(8, 16)

# Packages whose effect is one group. The judgement calls are in slice-7.md.
PACKAGES = {
    # 8: request input and process. C97 (1) names superglobals, Core, the SAPIs (apache, fpm,
    # litespeed, phpdbg), session, filter, pcntl, posix, FFI and Reflection. Beside them:
    # readline (the CLI's terminal input), com_dotnet (COM objects, which start and drive other
    # programs), opcache (compiles and caches script files, as include does), and the System V
    # and shmop IPC packages (shared memory, semaphores and message queues between processes).
    **dict.fromkeys(["superglobals", "apache", "fpm", "litespeed", "phpdbg", "session", "filter",
                     "pcntl", "posix", "FFI", "Reflection", "readline", "com_dotnet", "opcache",
                     "shmop", "sysvmsg", "sysvsem", "sysvshm"], 8),
    # 10: files and streams. The archives and compressed files (Phar, zip, bz2, zlib), the file
    # type and image metadata readers (fileinfo, exif) and the stream poller (io: Io\Poll).
    **dict.fromkeys(["Phar", "zip", "bz2", "zlib", "fileinfo", "exif", "io"], 10),
    # 11: network and URLs.
    **dict.fromkeys(["curl", "ftp", "sockets", "snmp", "imap", "soap", "uri"], 11),
    # 12: databases, with dba (key-value database files) and ldap (directory queries).
    **dict.fromkeys(["PDO", "mysqli", "pgsql", "sqlite3", "oci8", "odbc", "dba", "ldap"], 12),
    # 13: crypto and randomness.
    **dict.fromkeys(["openssl", "sodium", "hash", "random"], 13),
    # 14: parsing, serialization and XML, with tidy (HTML), tokenizer (PHP source), pcre
    # (regular expressions) and xmlrpc (XML-RPC encoding and its method dispatch).
    **dict.fromkeys(["json", "libxml", "dom", "SimpleXML", "xml", "xmlreader", "xmlwriter", "xsl",
                     "tidy", "tokenizer", "pcre", "xmlrpc"], 14),
    # 15: everything else: arithmetic, calendars, character classes, dates, spelling, images,
    # translation, character sets and internationalisation.
    **dict.fromkeys(["bcmath", "calendar", "ctype", "date", "enchant", "gd", "gettext", "iconv",
                     "intl", "pspell"], 15),
}


def names(s):
    return frozenset(s.split())


# Mixed packages: package -> ([(group, names)], default group). The first rule naming the id wins.
MIXED = {
    # The constructs: `echo` and `print` are output (C121); the rest are group 8 (C97 (1)).
    "language": ([(9, names("echo print"))], 8),
    # The stream wrappers: the request body is request input, read with the superglobals it
    # sits beside (C97 (1)); the network transports and URL schemes are network; every other
    # wrapper (file, glob, data, phar, zip, the compression filters, php://memory, temp, fd,
    # filter, stdin, stdout, stderr, output) is files and streams. Matched on the whole name.
    "stream": ([(8, names("php://input")),
                (11, names("http:// https:// ftp:// ftps:// ssl:// sslv3:// tcp:// tls:// tlsv1.0:// "
                           "tlsv1.1:// tlsv1.2:// tlsv1.3:// udg:// udp:// unix://"))], 10),
    # Core is group 8 (C97 (1)) but for debug_print_backtrace, which writes the backtrace to the
    # output (C121's effect).
    "Core": ([(9, names("debug_print_backtrace"))], 8),
    # SPL: the file and directory classes are files and streams; the autoloader, which loads
    # code as include does, is group 8; the data structures, iterators, exceptions and class
    # helpers are everything else.
    "SPL": ([(10, names("SplFileInfo SplFileObject SplTempFileObject DirectoryIterator FilesystemIterator "
                        "RecursiveDirectoryIterator GlobIterator")),
             (8, names("spl_autoload spl_autoload_call spl_autoload_extensions spl_autoload_functions "
                       "spl_autoload_register spl_autoload_unregister"))], 15),
    # mbstring: its mail sender is network and its query-string parser is parsing (as standard's
    # mail and parse_str); the rest, string functions, is everything else.
    "mbstring": ([(11, names("mb_send_mail")), (14, names("mb_parse_str"))], 15),
    # gmp: its random number functions are randomness; the rest is arithmetic.
    "gmp": ([(13, names("gmp_random gmp_random_bits gmp_random_range gmp_random_seed"))], 15),
    # standard (C97: "`standard` mixes effects"), by name:
    "standard": ([
        # 8: running commands and their shell escapes; the environment, ini configuration and
        # include path; the process's identity and lifetime; the request's headers and body
        # (apache_request_headers, getallheaders, request_parse_body, get_browser on the
        # User-Agent, the connection state); dynamic code and callbacks (assert, dl,
        # call_user_func*, forward_static_call*, extract, constant, the tick and shutdown
        # functions); error state; ftok, the key of the IPC packages; and the stubs' spellings
        # of the eval, exit, die and __halt_compiler constructs.
        (8, names("""
            exec system passthru shell_exec popen pclose proc_open proc_close proc_get_status proc_nice
            proc_terminate escapeshellarg escapeshellcmd
            getenv putenv getopt get_cfg_var ini_alter ini_get ini_get_all ini_parse_quantity ini_restore
            ini_set php_ini_loaded_file php_ini_scanned_files set_include_path get_include_path
            restore_include_path get_magic_quotes_gpc get_magic_quotes_runtime set_time_limit
            ignore_user_abort
            php_sapi_name php_uname phpversion getmypid getmyuid getmygid getmyinode get_current_user
            cli_get_process_title cli_set_process_title sapi_windows_cp_conv sapi_windows_cp_get
            sapi_windows_cp_is_utf8 sapi_windows_cp_set sapi_windows_generate_ctrl_event
            sapi_windows_set_ctrl_handler sapi_windows_vt100_support
            apache_request_headers getallheaders request_parse_body get_browser connection_aborted
            connection_status
            dl assert assert_options AssertionError call_user_func call_user_func_array forward_static_call
            forward_static_call_array extract constant register_shutdown_function register_tick_function
            unregister_tick_function error_get_last error_clear_last
            ftok
            PS_UNRESERVE_PREFIX_eval PS_UNRESERVE_PREFIX_exit PS_UNRESERVE_PREFIX_die
            PS_UNRESERVE_PREFIX___halt_compiler""")),
        # 9: writing to the output (C121): the printf family whole (sprintf and vsprintf, which
        # return, and fprintf and vfprintf, which write to a stream, are decided with it); the
        # dumpers; output buffering and flush; the functions that write a stream's or a file's
        # bytes to the output (fpassthru, readfile, highlight_file, show_source; a path's file
        # read is decided with its output write); phpinfo and phpcredits; highlight_string; the
        # response's status, headers and cookies; and the HTML encoders that guard the output
        # (htmlspecialchars and its kin, strip_tags, nl2br).
        (9, names("""
            printf vprintf fprintf vfprintf sprintf vsprintf
            print_r var_dump var_export debug_zval_dump
            flush ob_clean ob_end_clean ob_end_flush ob_flush ob_get_clean ob_get_contents ob_get_flush
            ob_get_length ob_get_level ob_get_status ob_implicit_flush ob_list_handlers ob_start
            output_add_rewrite_var output_reset_rewrite_vars
            fpassthru readfile highlight_file show_source phpinfo phpcredits highlight_string
            header header_remove header_register_callback headers_list headers_sent http_response_code
            setcookie setrawcookie
            htmlspecialchars htmlspecialchars_decode htmlentities html_entity_decode
            get_html_translation_table strip_tags nl2br""")),
        # 10: paths, files, directories and local streams. Among them the functions that take a
        # path and parse its file (php_strip_whitespace, getimagesize, iptcembed), the upload
        # checks, and the loggers (error_log, syslog, openlog, closelog).
        (10, names("""
            basename dirname pathinfo realpath realpath_cache_get realpath_cache_size chdir chroot getcwd
            chgrp chmod chown lchgrp lchown clearstatcache copy dir getdir Directory opendir readdir
            closedir rewinddir scandir glob disk_free_space disk_total_space diskfreespace
            fclose fdatasync feof fflush fgetc fgetcsv fgets fgetss file file_exists file_get_contents
            file_put_contents fileatime filectime filegroup fileinode filemtime fileowner fileperms
            filesize filetype flock fnmatch fopen fputcsv fputs fread fscanf fseek fstat fsync ftell
            ftruncate fwrite getlastmod is_dir is_executable is_file is_link is_readable is_writable
            is_writeable link linkinfo lstat mkdir readlink rename rewind rmdir set_file_buffer stat
            symlink sys_get_temp_dir tempnam tmpfile touch umask unlink
            php_strip_whitespace getimagesize iptcembed
            is_uploaded_file move_uploaded_file
            error_log syslog openlog closelog
            stream_bucket_append stream_bucket_make_writeable stream_bucket_new stream_bucket_prepend
            stream_clear_errors stream_copy_to_stream stream_filter_append stream_filter_prepend
            stream_filter_register stream_filter_remove stream_get_contents stream_get_filters
            stream_get_line stream_get_meta_data stream_get_wrappers stream_is_local stream_isatty
            stream_last_errors stream_register_wrapper stream_resolve_include_path stream_select
            stream_set_blocking stream_set_chunk_size stream_set_read_buffer stream_set_timeout
            stream_set_write_buffer stream_supports_lock stream_wrapper_register stream_wrapper_restore
            stream_wrapper_unregister
            StreamBucket StreamError StreamErrorCode StreamErrorMode StreamErrorStore StreamException
            StreamPollHandle php_user_filter""")),
        # 11: DNS, sockets, mail, outbound HTTP and URL handling; the stream contexts (where a
        # program sets TLS verification and HTTP options) and the socket stream functions.
        (11, names("""
            checkdnsrr dns_check_record dns_get_mx dns_get_record getmxrr gethostbyaddr gethostbyname
            gethostbynamel gethostname getprotobyname getprotobynumber getservbyname getservbyport
            inet_ntop inet_pton ip2long long2ip net_get_interfaces
            fsockopen pfsockopen get_headers get_meta_tags http_build_query
            http_clear_last_response_headers http_get_last_response_headers mail ezmlm_hash
            parse_url rawurldecode rawurlencode urldecode urlencode
            stream_context_create stream_context_get_default stream_context_get_options
            stream_context_get_params stream_context_set_default stream_context_set_option
            stream_context_set_options stream_context_set_params stream_get_transports
            stream_socket_accept stream_socket_client stream_socket_enable_crypto
            stream_socket_get_crypto_status stream_socket_get_name stream_socket_pair
            stream_socket_recvfrom stream_socket_sendto stream_socket_server stream_socket_shutdown
            socket_get_status socket_set_blocking socket_set_timeout""")),
        # 13: password hashing, digests and checksums (md5_file and sha1_file with them), and the
        # random choices (uniqid, array_rand, shuffle, str_shuffle).
        (13, names("""
            crypt password_algos password_get_info password_hash password_needs_rehash password_verify
            md5 md5_file sha1 sha1_file crc32 uniqid array_rand shuffle str_shuffle""")),
        # 14: serialization and decoding: serialize, unserialize and its incomplete class, base64,
        # hex, uuencode, quoted-printable, pack, the ini and query-string parsers, CSV text and
        # IPTC blocks.
        (14, names("""
            serialize unserialize __PHP_Incomplete_Class base64_decode base64_encode bin2hex hex2bin
            convert_uudecode convert_uuencode quoted_printable_decode quoted_printable_encode pack unpack
            parse_ini_file parse_ini_string parse_str str_getcsv iptcparse""")),
    ],
        # Everything else in standard is 15: strings, arrays, sorting, math, types, time and
        # sleep, memory use, Generator and the enums, and the stubs' other helpers.
        15),
}


def head(pkg, rest):
    """The name a rule matches: the whole name for a stream, else the member path's first part."""
    return rest if pkg == "stream" else rest.split(".", 1)[0]


def group(sid):
    pkg, _, rest = sid.partition(".")
    if pkg in PACKAGES:
        return PACKAGES[pkg]
    if pkg in MIXED:
        rules, default = MIXED[pkg]
        h = head(pkg, rest)
        for g, ns in rules:
            if h in ns:
                return g
        return default
    sys.exit(f"error: {sid}: package {pkg!r} has no group (add it to PACKAGES or MIXED)")


def main():
    ids = sorted({line.split("\t", 1)[0] for line in SURFACE.read_text(encoding="utf-8").splitlines()
                  if line and not line.startswith("#")})
    if not ids:
        sys.exit(f"error: {SURFACE}: no ids")
    pkgs = {i.partition(".")[0] for i in ids}
    both = set(PACKAGES) & set(MIXED)
    if both:
        sys.exit(f"error: in PACKAGES and MIXED: {sorted(both)}")
    gone = sorted((set(PACKAGES) | set(MIXED)) - pkgs)
    if gone:
        sys.exit(f"error: packages not in the surface: {gone}")
    heads = collections.defaultdict(set)
    for i in ids:
        p, _, r = i.partition(".")
        heads[p].add(head(p, r))
    for p, (rules, _) in MIXED.items():
        missing = sorted(n for _, ns in rules for n in ns if n not in heads[p])
        if missing:
            sys.exit(f"error: {p}: names not in the surface: {missing}")
        seen = collections.Counter(n for _, ns in rules for n in ns)
        dup = sorted(n for n, k in seen.items() if k > 1)
        if dup:
            sys.exit(f"error: {p}: names in two rules: {dup}")
    rows = sorted((group(i), i) for i in ids)
    empty = sorted(set(GROUPS) - {g for g, _ in rows})
    if empty:
        sys.exit(f"error: empty groups: {empty}")
    if any(g not in GROUPS for g, _ in rows):
        sys.exit("error: a group outside 8-15")
    sys.stdout.write("".join(f"{g}\t{i}\n" for g, i in rows))


if __name__ == "__main__":
    main()

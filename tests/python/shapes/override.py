# T44 (C75): a member's receivers are its class and the public subclasses whose
# MRO resolves the member to that class; a subclass that overrides it (or
# inherits it from a class before it on the MRO) is not one. Rules:
# `iobase` = io.IOBase.read, `textio` = io.TextIOBase.read (source, via
# [ctor, typed]); `mixin` = socketserver.ThreadingMixIn.process_request,
# `baseserver` = socketserver.BaseServer.process_request (sink, via [ctor, typed]).
import http.server
import io
import socketserver


def opened(p):
    # open() builds TextIOWrapper, FileIO, BufferedReader...: each overrides
    # IOBase.read on its way down (TextIOBase, RawIOBase/FileIO, BufferedIOBase)
    return open(p).read()  # MATCH textio NO-MATCH iobase


def text_wrapper():
    f: io.TextIOWrapper
    return f.read()  # MATCH textio NO-MATCH iobase


def io_base():
    f: io.IOBase
    return f.read()  # MATCH iobase NO-MATCH textio


def threading_server(r, a):
    # ThreadingHTTPServer(ThreadingMixIn, HTTPServer): the mixin's process_request
    # comes first on the MRO
    s: http.server.ThreadingHTTPServer
    s.process_request(r, a)  # MATCH mixin NO-MATCH baseserver


def threading_server_built(addr, h, r, a):
    s = http.server.ThreadingHTTPServer(addr, h)
    s.process_request(r, a)  # MATCH mixin NO-MATCH baseserver


def plain_server(r, a):
    s: socketserver.TCPServer
    s.process_request(r, a)  # MATCH baseserver NO-MATCH mixin


def plain_http_server(addr, h, r, a):
    s = http.server.HTTPServer(addr, h)
    s.process_request(r, a)  # MATCH baseserver NO-MATCH mixin

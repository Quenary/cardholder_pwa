"""Download a logo from a link typed by the user.

The server must not be usable to reach its own network: only public addresses
are contacted, checked on the connected socket, redirects included.
"""

import http.client
import ipaddress
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 10


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_global and not ip.is_multicast


def _check(connection: http.client.HTTPConnection) -> None:
    if not is_public(connection.sock.getpeername()[0]):
        connection.close()
        raise OSError("Address not allowed")


class _HTTPConnection(http.client.HTTPConnection):
    def connect(self) -> None:
        super().connect()
        _check(self)


class _HTTPSConnection(http.client.HTTPSConnection):
    def connect(self) -> None:
        super().connect()
        _check(self)


class _HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_HTTPConnection, req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_HTTPSConnection, req)


def _opener() -> urllib.request.OpenerDirector:
    # Built by hand: no file, ftp, data or proxy handlers.
    opener = urllib.request.OpenerDirector()
    for handler in (
        _HTTPHandler(),
        _HTTPSHandler(),
        urllib.request.HTTPRedirectHandler(),
        urllib.request.HTTPDefaultErrorHandler(),
        urllib.request.HTTPErrorProcessor(),
    ):
        opener.add_handler(handler)
    return opener


def fetch(url: str, limit: int) -> tuple[bytes, str]:
    """``(body, content type)``. Raises OSError or ValueError."""
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Only web links are accepted")
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    response = _opener().open(request, timeout=TIMEOUT)
    if response is None:
        raise ValueError("Unsupported link")
    with response:
        body = response.read(limit + 1)
        kind = response.headers.get_content_type()
    if len(body) > limit:
        raise ValueError("The file at this link is too large")
    return body, kind

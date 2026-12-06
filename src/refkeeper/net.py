"""HTTPS requests that also work inside the standalone builds."""

from __future__ import annotations

import ssl
import urllib.error
import urllib.request
from http.client import HTTPResponse


def bundled_ca_context() -> ssl.SSLContext:
    """TLS context that trusts the certificate bundle shipped with the app."""
    import certifi

    return ssl.create_default_context(cafile=certifi.where())


def open_url(request: urllib.request.Request, timeout: float) -> HTTPResponse:
    """Open ``request``.

    The system certificate store is tried first so that corporate proxies keep
    working. A standalone build has no usable system store on some platforms
    (notably macOS), so a certificate failure is retried with the bundled one.
    """
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError:
        raise
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLError):
            raise
    return urllib.request.urlopen(request, timeout=timeout, context=bundled_ca_context())

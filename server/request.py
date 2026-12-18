import re
from dataclasses import dataclass
from config import HEADER_LIMIT, BODY_LIMIT


@dataclass
class Request:
    method: str
    target: str
    headers: dict[str, str]
    body: bytes


class HTTPError(Exception):
    def __init__(self, status):
        self.status = status


def read_request(stream):
    remaining = HEADER_LIMIT

    def line():
        nonlocal remaining
        raw = stream.readline(remaining + 1)
        remaining -= len(raw)
        if remaining < 0:
            raise HTTPError(431)
        if raw and not raw.endswith(b"\r\n"):
            raise HTTPError(400)
        return raw

    first = line()
    if not first:
        return None
    match = re.fullmatch(rb"([A-Z]+) (/[^\x00-\x20\x7f]*) HTTP/1\.1\r\n", first)
    if not match:
        raise HTTPError(400)
    method, target = (part.decode("utf-8") for part in match.groups())

    headers = {}
    while (raw := line()) != b"\r\n":
        key, sep, value = raw[:-2].partition(b":")
        if not sep or not re.fullmatch(rb"[A-Za-z0-9_-]+", key):
            raise HTTPError(400)
        name = key.decode().lower()
        if name in headers and name in ("host", "content-length"):
            raise HTTPError(400)
        headers[name] = value.decode("latin1").strip()

    if not headers.get("host"):
        raise HTTPError(400)
    if "transfer-encoding" in headers:
        raise HTTPError(501)
    if "expect" in headers:
        raise HTTPError(417)
    if method == "POST" and "content-length" not in headers:
        raise HTTPError(411)
    size = headers.get("content-length", "0")
    if not re.fullmatch(r"[0-9]{1,10}", size):
        raise HTTPError(400)
    if int(size) > BODY_LIMIT:
        raise HTTPError(413)
    body = stream.read(int(size))
    if len(body) != int(size):
        raise HTTPError(400)
    return Request(method, target, headers, body)

from dataclasses import dataclass, field
from email.utils import formatdate
from http import HTTPStatus
from config import BASE


@dataclass
class Response:
    status: int
    body: bytes
    mime: str = "text/html; charset=utf-8"
    headers: dict = field(default_factory=dict)

    def pack(self, keep):
        headers = {"Date": formatdate(usegmt=True), "Content-Type": self.mime,
                   "Content-Length": len(self.body),
                   "Connection": "keep-alive" if keep else "close", **self.headers}
        lines = [f"HTTP/1.1 {self.status} {HTTPStatus(self.status).phrase}"]
        lines.extend(f"{key}: {value}" for key, value in headers.items())
        return ("\r\n".join(lines) + "\r\n\r\n").encode() + self.body


def page(template, status=200, **values):
    html = (BASE / "templates" / f"{template}.html").read_text(encoding="utf8")
    return Response(status, html.format(**values).encode())


def error(status):
    result = page("error", status, code=status, reason=HTTPStatus(status).phrase)
    if status == 405:
        result.headers["Allow"] = "GET, POST"
    return result

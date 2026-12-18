from html import escape
from mimetypes import guess_type
from urllib.parse import parse_qsl, quote, unquote
from config import SITES
from .response import Response, page, error


def handle(req):
    host = req.headers["host"].lower().split(":")[0]
    root = SITES.get(host, SITES["site1.test"])
    raw, sep, query = req.target.partition("?")
    path = unquote(raw)
    if "\x00" in path:
        return error(400)
    if req.method == "POST":
        if path != "/submit":
            return error(404)
        if req.headers.get("content-type", "").split(";")[0].strip().lower() != "application/x-www-form-urlencoded":
            return error(415)
        fields = parse_qsl(req.body.decode(), keep_blank_values=True)
        rows = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in fields)
        return page("result", rows=rows)
    if req.method != "GET":
        return error(405)

    file = (root / path.lstrip("/")).resolve()
    if not file.is_relative_to(root) or "private" in file.relative_to(root).parts:
        return error(403)
    if file.is_dir():
        if not path.endswith("/"):
            location = quote(path, safe="/") + "/" + sep + quote(query, safe="=&%+")
            return Response(301, b"", headers={"Location": location})
        if not (file / "index.html").is_file():
            items = []
            for child in sorted(file.iterdir()):
                if child.name == "private" or child.is_symlink():
                    continue
                name = child.name + ("/" if child.is_dir() else "")
                items.append(f'<li><a href="{quote(name)}">{escape(name)}</a></li>')
            return page("directory", path=escape(path), items="".join(items))
        file = (file / "index.html").resolve()
        if not file.is_relative_to(root) or "private" in file.relative_to(root).parts:
            return error(403)
    if not file.is_file():
        return error(404)
    mime = guess_type(file.name)[0] or "application/octet-stream"
    if mime.startswith("text/"):
        mime += "; charset=utf-8"
    return Response(200, file.read_bytes(), mime)

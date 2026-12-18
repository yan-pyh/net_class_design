import socket
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from time import perf_counter
import config
from .handler import handle
from .logger import access, errors
from .request import read_request, HTTPError
from .response import error


def connection(conn, addr):
    conn.settimeout(config.TIMEOUT)
    with conn, conn.makefile("rb") as stream:
        for number in range(1, config.MAX_REQUESTS + 1):
            req, keep = None, False
            try:
                req = read_request(stream)
                if req is None:
                    return
                start = perf_counter()
                result = handle(req)
                tokens = req.headers.get("connection", "").lower().split(",")
                keep = number < config.MAX_REQUESTS and "close" not in map(str.strip, tokens)
            except (TimeoutError, ConnectionError):
                return
            except HTTPError as exc:
                result = error(exc.status)
            except UnicodeError:
                result = error(400)
            except PermissionError:
                result = error(403)
            except Exception:
                errors.exception("处理失败 %s", addr)
                result = error(500)

            elapsed = perf_counter() - start if req else 0
            sent = perf_counter()
            try:
                conn.sendall(result.pack(keep))
            except OSError:
                return
            ms = (elapsed + perf_counter() - sent) * 1000
            access.info("%s:%s #%d %r %s %r %d %.2fms", *addr, number,
                        req.headers["host"] if req else "-", req.method if req else "-",
                        req.target if req else "-", result.status, ms)
            if not keep:
                return


def serve(host=config.HOST, port=config.PORT, workers=config.WORKERS, ready=None, stop=None):
    slots = BoundedSemaphore(workers + config.PENDING)
    with socket.create_server((host, port), backlog=128) as listener, ThreadPoolExecutor(workers) as pool:
        if ready:
            ready(listener.getsockname()[1])
        listener.settimeout(0.3)
        while stop is None or not stop.is_set():
            if not slots.acquire(timeout=0.3):
                continue
            try:
                conn, addr = listener.accept()
            except TimeoutError:
                slots.release()
                continue
            task = pool.submit(connection, conn, addr)
            task.add_done_callback(lambda _: slots.release())

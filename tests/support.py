from contextlib import contextmanager
from queue import Queue
from threading import Thread, Event
from server.tcp_server import serve


@contextmanager
def running(workers=16):
    ready, stop = Queue(), Event()
    thread = Thread(target=serve, args=("127.0.0.1", 0, workers, ready.put, stop), daemon=True)
    thread.start()
    try:
        yield ready.get(timeout=3)
    finally:
        stop.set()
        thread.join(timeout=8)

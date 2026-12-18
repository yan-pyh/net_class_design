import socket
import unittest
from unittest.mock import patch
from .support import running

GET = b"GET / HTTP/1.1\r\nHost: site1.test\r\n\r\n"
LAST = b"GET /missing HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"


class ConnectionTests(unittest.TestCase):
    def connect(self):
        port = self.enterContext(running())
        return self.enterContext(socket.create_connection(("127.0.0.1", port), 3))

    def test_stream(self):
        sock = self.connect()
        sock.sendall(b"POST /submit HTTP/1.1\r\nHo")
        sock.sendall(b"st: localhost\r\nContent-Type: application/x-www-form-urlencoded\r\n")
        sock.sendall(b"Content-Length: 3\r\n\r\nx=1" + LAST)
        with sock.makefile("rb") as stream:
            data = stream.read()
        self.assertIn(b"<dd>1</dd>", data)
        self.assertIn(b"Connection: keep-alive", data)
        self.assertIn(b"HTTP/1.1 404", data)
        self.assertIn(b"Connection: close", data)

    def test_bad_request(self):
        sock = self.connect()
        sock.sendall(b"GET / HTTP/1.1\r\n\r\n")
        self.assertTrue(sock.recv(100).startswith(b"HTTP/1.1 400"))

    @patch("config.TIMEOUT", 0.15)
    def test_idle(self):
        sock = self.connect()
        sock.sendall(GET)
        with sock.makefile("rb") as stream:
            self.assertIn(b"200 OK", stream.read())

    @patch("config.MAX_REQUESTS", 2)
    def test_limit(self):
        sock = self.connect()
        sock.sendall(GET * 2)
        with sock.makefile("rb") as stream:
            self.assertEqual(stream.read().count(b"HTTP/1.1 200"), 2)

    def test_disconnect(self):
        sock = self.connect()
        sock.sendall(b"GET /")
        sock.close()

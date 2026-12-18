import unittest
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from unittest.mock import patch
from urllib.parse import urlencode
from .support import running


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = cls.enterClassContext(running())

    def fetch(self, path="/", method="GET", body=None, host="site1.test"):
        client = HTTPConnection("127.0.0.1", self.port, timeout=4)
        try:
            client.request(method, path, body, {"Host": host, "Content-Type": "application/x-www-form-urlencoded"})
            res = client.getresponse()
            data = res.read()
            self.assertEqual(len(data), int(res.getheader("Content-Length")))
            return res.status, data, res.headers
        finally:
            client.close()

    def test_sites(self):
        self.assertIn("HTTP 实验室".encode(), self.fetch()[1])
        self.assertIn("校园资料室".encode(), self.fetch(host="SITE2.test:8080")[1])

    def test_files(self):
        self.assertIn(b"notes.txt", self.fetch("/files/")[1])
        self.assertEqual(bytes(range(256)), self.fetch("/files/sample.bin")[1])
        self.assertIn("text/css", self.fetch("/style.css")[2]["Content-Type"])
        self.assertIn("image/svg", self.fetch("/mark.svg")[2]["Content-Type"])
        self.assertEqual(self.fetch("/app.js")[0], 200)

    def test_redirect(self):
        code, _, headers = self.fetch("/files?x=1")
        self.assertEqual((code, headers["Location"]), (301, "/files/?x=1"))

    def test_form(self):
        code, data, _ = self.fetch("/submit", "POST", urlencode({"留言": "你好 + <a>"}))
        self.assertEqual(code, 200)
        self.assertIn("你好 + &lt;a&gt;".encode(), data)

    def test_errors(self):
        self.assertEqual(self.fetch("/private/")[0], 403)
        self.assertEqual(self.fetch("/missing")[0], 404)
        self.assertEqual(self.fetch("/", "PUT")[0], 405)
        with patch("server.tcp_server.handle", side_effect=OSError("模拟读取异常")):
            self.assertEqual(self.fetch()[0], 500)
        self.assertEqual(self.fetch()[0], 200)

    def test_concurrent(self):
        with ThreadPoolExecutor(24) as pool:
            results = list(pool.map(self.fetch, ["/"] * 80))
        self.assertTrue(all(r[0] == 200 for r in results))

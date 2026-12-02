import json
import unittest
from http import HTTPStatus
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

from service import Handler


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.addClassCleanup(server.server_close)
        worker = Thread(target=server.serve_forever)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)
        cls.base_url = f"http://127.0.0.1:{server.server_port}"

    def test_healthz_returns_ok(self):
        with urlopen(f"{self.base_url}/healthz", timeout=2) as response:
            self.assertEqual(response.status, HTTPStatus.OK)
            self.assertEqual(response.headers.get_content_type(), "application/json")
            self.assertEqual(json.load(response), {"status": "ok"})

    def test_version_returns_release_version(self):
        with urlopen(f"{self.base_url}/version", timeout=2) as response:
            self.assertEqual(response.status, HTTPStatus.OK)
            self.assertEqual(response.headers.get_content_type(), "application/json")
            self.assertEqual(json.load(response), {"version": "0.1.0"})

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(f"{self.base_url}/does-not-exist", timeout=2).close()
        with error.exception as response:
            self.assertEqual(response.code, HTTPStatus.NOT_FOUND)

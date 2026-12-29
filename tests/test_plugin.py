"""Run as the README says, with a Hermes Agent 1.1.0 or later checkout and its own Python.

No test leaves this machine. The model lists come from a server on 127.0.0.1.
"""

import importlib.util
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

spec = importlib.util.spec_from_file_location("aiapi_network", Path(__file__).parents[1] / "__init__.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
(declared,) = module.plugin.providers

ROWS = [
    {"id": "tools-model", "type": "text", "context_length": 128000, "features": ["tools", "vision"]},
    {"id": "no-tools-model", "type": "text", "context_length": 128000, "features": []},
    {"id": "speech-model", "type": "audio", "context_length": None, "features": None},
    {"id": "embedding-model", "type": "embeddings", "context_length": 8191},
]


class Server:
    """A one-answer server that remembers what it was asked."""

    def __init__(self, status, body=None, location=None):
        self.asked = asked = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append((self.path, self.headers.get("Authorization")))
                self.send_response(status)
                if location:
                    self.send_header("Location", location)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def log_message(self, *args):
                pass

        self.http = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.http.server_port}/v1"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.http.shutdown()
        self.http.server_close()


class PluginTest(unittest.TestCase):
    def setUp(self):
        declared.invalidate_catalog_cache()

    def test_declares_one_provider_at_one_address(self):
        self.assertEqual(declared.name, "aiapi-network")
        self.assertEqual(declared.base_url, "https://api.aiapi.network/v1")
        self.assertEqual(declared.env_vars, ("AI_API_KEY",))
        self.assertEqual(declared.fallback_models, ())
        self.assertEqual(declared.default_aux_model, "")

    def test_lists_text_models_with_tools(self):
        with Server(200, {"object": "list", "data": ROWS}) as server:
            self.assertEqual(declared.fetch_models(api_key="k", base_url=server.url), ["tools-model"])
            self.assertEqual(server.asked, [("/v1/models", "Bearer k")])

    def test_reads_the_context_length_once(self):
        with Server(200, {"object": "list", "data": ROWS}) as server:
            for _ in range(2):
                self.assertEqual(declared.live_context_length("tools-model", api_key="k", base_url=server.url), 128000)
            self.assertIsNone(declared.live_context_length("other", api_key="k", base_url=server.url))
            self.assertEqual(len(server.asked), 1)
            declared.invalidate_catalog_cache()
            declared.live_context_length("tools-model", api_key="k", base_url=server.url)
            self.assertEqual(len(server.asked), 2)

    def test_the_key_does_not_follow_a_redirect(self):
        with Server(200, {"data": ROWS}) as other, Server(302, location=other.url + "/models") as server:
            self.assertIsNone(declared.fetch_models(api_key="k", base_url=server.url))
            self.assertEqual(other.asked, [])

    def test_a_refused_key_or_an_odd_answer_gives_no_list(self):
        for status, body in ((401, {"error": {"code": "invalid_api_key"}}), (200, []), (200, {"data": None})):
            with Server(status, body) as server:
                self.assertIsNone(declared.fetch_models(api_key="k", base_url=server.url))

    def test_asks_nothing_without_a_key(self):
        with Server(200, {"data": ROWS}) as server:
            self.assertIsNone(declared.fetch_models(base_url=server.url))
            self.assertEqual(server.asked, [])


if __name__ == "__main__":
    unittest.main()

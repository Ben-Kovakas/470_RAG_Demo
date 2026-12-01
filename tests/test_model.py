import json
import os
import unittest
from unittest.mock import patch

from backend.model import ModelUnavailable, generate


class OllamaTests(unittest.TestCase):
    def test_forwards_role_tagged_messages_and_returns_assistant_text(self):
        messages = [
            {"role": "system", "content": "Use these warranty details."},
            {"role": "user", "content": "How long is the warranty?"},
        ]
        with (
            patch.dict(os.environ, {"RAG_PREVIEW": "0", "OLLAMA_MODEL": "test-model"}),
            patch("backend.model.HTTPConnection") as connect,
        ):
            connection = connect.return_value
            reply = connection.getresponse.return_value.__enter__.return_value
            reply.status = 200
            reply.read.return_value = b'{"message":{"content":"18 months [1]"}}'

            self.assertEqual(generate(messages), "18 months [1]")

        connect.assert_called_once_with("127.0.0.1", 11434, timeout=90)
        method, path, body, headers = connection.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        self.assertEqual(headers["Content-Type"], "application/json")
        payload = json.loads(body)
        self.assertEqual(payload["messages"], messages)
        self.assertEqual(payload["model"], "test-model")
        self.assertFalse(payload["stream"])
        connection.close.assert_called_once()

    def test_missing_model_reports_how_to_pull_it(self):
        with (
            patch.dict(os.environ, {"RAG_PREVIEW": "0", "OLLAMA_MODEL": "missing-model"}),
            patch("backend.model.HTTPConnection") as connect,
        ):
            connect.return_value.getresponse.return_value.__enter__.return_value.status = 404

            with self.assertRaisesRegex(ModelUnavailable, "ollama pull missing-model"):
                generate([])

    def test_preview_skips_ollama(self):
        with patch.dict(os.environ, {"RAG_PREVIEW": "1"}), patch("backend.model.HTTPConnection") as connect:
            self.assertIsNone(generate([]))
        connect.assert_not_called()

"""Generate replies using the Ollama server on this machine."""

import json
import os
from contextlib import closing
from http import HTTPStatus
from http.client import HTTPConnection, HTTPException
from typing import Literal, TypedDict

DEFAULT_MODEL = "qwen2.5:7b"


class Message(TypedDict):
    role: Literal["system", "user"]
    content: str


class ModelUnavailable(RuntimeError):
    """Ollama could not provide an answer."""


def generate(messages: list[Message]) -> str | None:
    """Send the prepared messages to Ollama, or return None in preview mode."""
    # Model and preview selection logic
    # Python's os.environ reads the runtime settings.
    if os.environ.get("RAG_PREVIEW") == "1":
        return None

    model = os.environ.get("OLLAMA_MODEL", "").strip() or DEFAULT_MODEL
    # Python's json library encodes the model request.
    request_body = json.dumps({
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256},
    }).encode("utf-8")
    try:
        # Python's http.client sends the request and contextlib.closing manages the connection.
        # Ollama runs the language model and generates the answer.
        with closing(HTTPConnection("127.0.0.1", 11434, timeout=90)) as connection:
            connection.request("POST", "/api/chat", request_body, {"Content-Type": "application/json"})
            with connection.getresponse() as response:
                if response.status == HTTPStatus.NOT_FOUND:
                    raise ModelUnavailable(f"Pull the Ollama model first with `ollama pull {model}`, then try again.")
                if response.status != HTTPStatus.OK:
                    raise ModelUnavailable(f"Ollama returned HTTP {response.status}. Check the Ollama server log.")
                # Python's json library decodes Ollama's response.
                answer = json.load(response)["message"]["content"]
    except TimeoutError as error:
        raise ModelUnavailable("Ollama took too long to respond. Try again after the model loads.") from error
    except (OSError, HTTPException) as error:
        raise ModelUnavailable("Could not reach Ollama on port 11434. Open Ollama or run `ollama serve`.") from error
    except (ValueError, KeyError, TypeError) as error:
        raise ModelUnavailable("Ollama returned an invalid chat response.") from error

    if not isinstance(answer, str) or not answer.strip():
        raise ModelUnavailable("Ollama returned an empty answer. Try again.")
    return answer.strip()

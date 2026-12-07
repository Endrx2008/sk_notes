"""Ollama REST client, connected exactly like the other SK apps: the host comes from
~/.config/skorpion-suite/settings.json and the models from what SKAI Manager chose for
sk_notes (skai_settings.app_config). Automatic model = the installed model with the most
parameters; the choice and the on/off switch are re-read on every call. Standard library only."""

from __future__ import annotations

import json
import logging
import socket
import re
import threading
import time
from typing import Iterator

from ..app.config import read_suite_ollama
from . import skai_settings

APP_ID = "sk_notes"  # the id in SKAI Manager (skai_apps.sk_notes)
LIST_TIMEOUT = 4
MAX_LINE = 4 * 1024 * 1024  # one streamed JSON line
INACTIVITY_TIMEOUT = 600  # seconds without a streamed token before giving up

log = logging.getLogger(__name__)


def abort(cancel: threading.Event) -> None:
    """Cancel a streamed request now, even while it waits for the server: shutting the
    socket down ends the blocked read, and Ollama stops generating when the client goes."""
    cancel.set()
    resp = getattr(cancel, "response", None)
    try:
        sock = resp.fp.raw._sock  # http.client response -> socket
        sock.shutdown(socket.SHUT_RDWR)
    except (AttributeError, OSError):
        pass


class OllamaError(Exception):
    """kind: unreachable | no_model | model_missing | timeout | interrupted | server | invalid | empty | cancelled"""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(f"{kind}: {detail}" if detail else kind)
        self.kind, self.detail = kind, detail


def parameter_count(size: str) -> float:
    m = re.match(r"\s*([\d.]+)\s*([kKmMbBtT])?", size or "")
    if not m:
        return 0.0
    mult = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}.get((m.group(2) or "").lower(), 1.0)
    return float(m.group(1)) * mult


class Ollama:
    def __init__(self):
        self._caps: dict[str, list] = {}
        self._missing_logged: str | None = None  # configured model reported missing (log it once)
        self._models: list[dict] | None = None
        self._models_ts = 0.0
        self.lock = threading.Lock()

    # ----------------------------------------------------------- config
    @staticmethod
    def config() -> tuple[str, str]:
        return read_suite_ollama()

    @staticmethod
    def skai() -> dict:
        """What SKAI Manager chose for sk_notes (read from the file on every call)."""
        return skai_settings.app_config(APP_ID)

    def enabled(self) -> bool:
        return bool(self.skai()["enabled"])

    def _require_enabled(self) -> None:
        """SKAI turned off in SKAI Manager: same path as "no model" (the shared "AI unavailable" message)."""
        if not self.enabled():
            raise OllamaError("no_model", "disabled")

    def _url(self, path: str) -> str:
        return self.config()[0].rstrip("/") + path

    def _request(self, path: str, payload: dict | None = None, timeout: float = LIST_TIMEOUT):
        import urllib.error  # imported here: urllib.request costs ~0.3 s at start-up
        import urllib.request
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self._url(path), data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
        try:
            return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310 - local Ollama URL from user config
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            try:
                msg = json.loads(body).get("error", body)
            except ValueError:
                msg = body
            if exc.code == 404:
                raise OllamaError("model_missing", msg) from exc
            raise OllamaError("server", msg) from exc
        except (urllib.error.URLError, OSError) as exc:
            if "timed out" in str(exc):
                raise OllamaError("timeout", str(exc)) from exc
            raise OllamaError("unreachable", str(exc)) from exc

    # ----------------------------------------------------------- models
    def models(self, refresh: bool = False) -> list[dict]:
        with self.lock:
            if self._models is not None and not refresh and time.time() - self._models_ts < 30:
                return self._models
        with self._request("/api/tags") as r:
            try:
                data = json.load(r)
            except ValueError as exc:
                raise OllamaError("invalid", "tags") from exc
        out = []
        for m in data.get("models", []):
            name = m.get("name")
            if not name:
                continue
            out.append({"name": name, "parameter_size": (m.get("details") or {}).get("parameter_size", ""),
                        "family": (m.get("details") or {}).get("family", ""),
                        "capabilities": self.capabilities(name)})
        with self.lock:
            self._models, self._models_ts = out, time.time()
        return out

    def capabilities(self, name: str) -> list:
        if name in self._caps:
            return self._caps[name]
        try:
            with self._request("/api/show", {"model": name}) as r:
                caps = json.load(r).get("capabilities") or []
        except (OllamaError, ValueError):
            caps = []
        if not caps:  # older Ollama: guess from the family
            caps = ["embedding"] if re.search(r"bert|embed|minilm|nomic", name, re.I) else ["completion"]
        self._caps[name] = caps
        return caps

    def chat_model(self) -> str:
        """Model chosen for sk_notes in SKAI Manager when it is installed, else the biggest installed chat model.
        (A model removed later with 'ollama rm', or missing on a remote PC, must not leave SKAI asking for a
        model that is not there.) Raises no_model when SKAI is off or no chat model is installed."""
        self._require_enabled()
        configured = self.skai()["chat_model"]
        models = self.models()
        chat = [m for m in models if "completion" in m["capabilities"] or "embedding" not in m["capabilities"]]
        if configured:
            names = {m["name"] for m in chat}  # an embedding model can't chat: never taken, even when chosen
            for candidate in (configured, f"{configured}:latest"):
                if candidate in names:
                    return candidate
            if self._missing_logged != configured:
                self._missing_logged = configured
                log.warning("model %r chosen in SKAI Manager is not installed: using the biggest one", configured)
        if not chat:
            raise OllamaError("no_model")
        return max(chat, key=lambda m: parameter_count(m["parameter_size"]))["name"]

    def embed_model(self) -> str | None:
        """None when SKAI is off, the embedding model is "off" in SKAI Manager, or none is installed (keyword search
        then); else the chosen model when installed, else the biggest installed embedding model."""
        if not self.enabled():
            return None
        configured = self.skai()["embed_model"]
        if configured == skai_settings.EMBED_OFF:
            return None
        emb = [m for m in self.models() if "embedding" in m["capabilities"]]
        if configured:
            names = {m["name"] for m in emb}  # a chat model can't embed: never taken, even when chosen
            for candidate in (configured, f"{configured}:latest"):
                if candidate in names:
                    return candidate
        if not emb:
            return None
        return max(emb, key=lambda m: parameter_count(m["parameter_size"]))["name"]

    def status(self) -> dict:
        if not self.enabled():  # off in SKAI Manager: nothing is asked of Ollama; no chat model = "AI unavailable"
            return {"online": True, "disabled": True, "host": self.config()[0], "chatModel": "", "embedModel": "",
                    "models": []}
        try:
            models = self.models(refresh=True)
        except OllamaError as exc:
            return {"online": False, "error": exc.kind, "host": self.config()[0]}
        try:
            chat = self.chat_model()
        except OllamaError:
            chat = ""
        return {"online": True, "host": self.config()[0], "chatModel": chat, "embedModel": self.embed_model() or "",
                "models": [m["name"] for m in models]}

    # ----------------------------------------------------------- chat
    def chat_stream(self, messages: list[dict], *, model: str | None = None, cancel: threading.Event | None = None,
                    json_mode: bool = False, options: dict | None = None) -> Iterator[str]:
        """Yield content pieces as they arrive. Raises OllamaError (kind) on failure."""
        self._require_enabled()
        model = model or self.chat_model()
        payload: dict = {"model": model, "messages": messages, "stream": True}
        if json_mode:
            payload["format"] = "json"
        if options:
            payload["options"] = options
        resp = self._request("/api/chat", payload, timeout=INACTIVITY_TIMEOUT)
        if cancel is not None:
            cancel.response = resp  # lets abort() end a read that is waiting for the server
            if cancel.is_set():
                resp.close()
                raise OllamaError("cancelled")
        got_any = False
        try:
            def lines():
                while True:
                    raw = resp.readline(MAX_LINE + 1)  # bounded: a reply line without an end exhausted memory (B2-14)
                    if not raw:
                        return
                    if len(raw) > MAX_LINE:
                        raise OllamaError("invalid", "reply line too long")
                    yield raw

            for raw in lines():
                if cancel is not None and cancel.is_set():
                    raise OllamaError("cancelled")
                line = raw.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except ValueError as exc:
                    raise OllamaError("invalid", line[:200].decode("utf-8", "replace")) from exc
                if obj.get("error"):
                    raise OllamaError("server", obj["error"])
                piece = (obj.get("message") or {}).get("content", "")
                if piece:
                    got_any = True
                    yield piece
                if obj.get("done"):
                    break
            else:
                if cancel is not None and cancel.is_set():
                    raise OllamaError("cancelled")  # abort() closed the stream
                if not got_any:
                    raise OllamaError("interrupted")
        except (OSError, TimeoutError, ValueError) as exc:
            if cancel is not None and cancel.is_set():
                raise OllamaError("cancelled") from exc
            raise OllamaError("timeout" if "timed out" in str(exc) else "interrupted", str(exc)) from exc
        finally:
            resp.close()
        if not got_any:
            raise OllamaError("empty")

    def chat(self, messages: list[dict], **kw) -> str:
        return "".join(self.chat_stream(messages, **kw)).strip()

    def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]:
        self._require_enabled()
        model = model or self.embed_model()
        if not model:
            raise OllamaError("no_model", "embedding")
        with self._request("/api/embed", {"model": model, "input": texts}, timeout=120) as r:
            try:
                data = json.load(r)
            except ValueError as exc:
                raise OllamaError("invalid", "embed") from exc
        vecs = data.get("embeddings")
        if not isinstance(vecs, list) or len(vecs) != len(texts):
            raise OllamaError("invalid", "embed size")
        return vecs

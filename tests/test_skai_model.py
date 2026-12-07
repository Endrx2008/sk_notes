"""Which Ollama models sk_notes uses: the choice made in SKAI Manager (skai_apps.sk_notes)."""

from __future__ import annotations

import json
import os
import shutil
import unittest
from pathlib import Path
from unittest import mock

from sk_notes.ai import ollama as ol
from sk_notes.ai import skai_settings

ROOT = Path(__file__).resolve().parent.parent
SCRATCH = Path(os.environ.get("SKNOTES_TEST_DIR", "/tmp/claude-1000/s/580840444454/scratchpad/sknotes_test"))

MODELS = [
    {"name": "small:latest", "parameter_size": "0.5B", "family": "qwen2", "capabilities": ["completion"]},
    {"name": "big:latest", "parameter_size": "14.8B", "family": "qwen2", "capabilities": ["completion", "tools"]},
    {"name": "all-minilm:latest", "parameter_size": "23M", "family": "bert", "capabilities": ["embedding"]},
    {"name": "nomic-embed-text:latest", "parameter_size": "137M", "family": "nomic-bert", "capabilities": ["embedding"]},
]


class SkaiModelTests(unittest.TestCase):
    def setUp(self):
        self.dir = SCRATCH / self.id().rsplit(".", 1)[-1]
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True)
        self.settings = self.dir / "settings.json"
        self.client = ol.Ollama()
        stack = [
            mock.patch.object(skai_settings, "SETTINGS_FILE", self.settings),
            mock.patch.object(skai_settings, "USER_APPS_DIR", self.dir / "apps.d"),
            mock.patch("sk_notes.ai.ollama.read_suite_ollama", lambda: ("http://localhost:1", "ignored-global-model")),
            mock.patch.object(self.client, "models", lambda refresh=False: MODELS),
        ]
        for m in stack:
            m.start()
            self.addCleanup(m.stop)

    def write(self, **app):
        data = {"ollama_host": "http://localhost:1", "ollama_model": "small", "skai_apps": {"sk_notes": app}}
        self.settings.write_text(json.dumps(data), encoding="utf-8")

    def test_automatic_chat_pick_is_the_biggest_chat_model(self):
        self.write(enabled=True, chat_model="")
        self.assertEqual(self.client.chat_model(), "big:latest")

    def test_missing_settings_file_is_automatic_and_on(self):
        self.assertEqual(self.client.chat_model(), "big:latest")
        self.assertEqual(self.client.embed_model(), "nomic-embed-text:latest")

    def test_global_ollama_model_is_not_used(self):
        self.write(chat_model="")  # the file also says ollama_model "small"
        self.assertEqual(self.client.chat_model(), "big:latest")

    def test_chosen_chat_model(self):
        self.write(chat_model="small")
        self.assertEqual(self.client.chat_model(), "small:latest")
        self.write(chat_model="big:latest")
        self.assertEqual(self.client.chat_model(), "big:latest")

    def test_chosen_chat_model_missing_falls_back_to_biggest(self):
        self.write(chat_model="removed-model:7b")
        self.assertEqual(self.client.chat_model(), "big:latest")

    def test_choice_is_read_again_on_every_call(self):
        self.write(chat_model="small")
        self.assertEqual(self.client.chat_model(), "small:latest")
        self.write(chat_model="")
        self.assertEqual(self.client.chat_model(), "big:latest")

    def test_embedding_models_are_never_chat_models(self):
        self.write(chat_model="")
        with mock.patch.object(self.client, "models", lambda refresh=False: [MODELS[2], MODELS[3]]):
            with self.assertRaises(ol.OllamaError) as cm:
                self.client.chat_model()
        self.assertEqual(cm.exception.kind, "no_model")

    def test_embed_automatic_and_chosen(self):
        self.write(embed_model="")
        self.assertEqual(self.client.embed_model(), "nomic-embed-text:latest")
        self.write(embed_model="all-minilm")
        self.assertEqual(self.client.embed_model(), "all-minilm:latest")
        self.write(embed_model="gone-embed")  # not installed: automatic
        self.assertEqual(self.client.embed_model(), "nomic-embed-text:latest")

    def test_embed_off(self):
        self.write(embed_model="off")
        self.assertIsNone(self.client.embed_model())
        with self.assertRaises(ol.OllamaError) as cm:
            self.client.embed(["x"])
        self.assertEqual(cm.exception.kind, "no_model")

    def test_embed_none_installed(self):
        self.write(embed_model="")
        with mock.patch.object(self.client, "models", lambda refresh=False: MODELS[:2]):
            self.assertIsNone(self.client.embed_model())

    def test_disabled_by_the_app_switch(self):
        self.write(enabled=False, chat_model="small")
        self._assert_disabled()

    def test_disabled_by_the_global_switch(self):
        data = {"skai_enabled": False, "skai_apps": {"sk_notes": {"enabled": True}}}
        self.settings.write_text(json.dumps(data), encoding="utf-8")
        self._assert_disabled()

    def _assert_disabled(self):
        for call in (self.client.chat_model, lambda: list(self.client.chat_stream([{"role": "user", "content": "hi"}])),
                     lambda: self.client.embed(["x"], model="all-minilm")):
            with self.assertRaises(ol.OllamaError) as cm:
                call()
            self.assertEqual(cm.exception.kind, "no_model")  # the shared "AI unavailable" message
        self.assertIsNone(self.client.embed_model())  # keyword search keeps working
        st = self.client.status()
        self.assertTrue(st["online"])
        self.assertTrue(st["disabled"])
        self.assertEqual((st["chatModel"], st["embedModel"]), ("", ""))

    def test_status_reports_the_picks(self):
        self.write(chat_model="small", embed_model="all-minilm")
        with mock.patch.object(self.client, "models", lambda refresh=False: MODELS):
            st = self.client.status()
        self.assertEqual((st["chatModel"], st["embedModel"]), ("small:latest", "all-minilm:latest"))
        self.assertNotIn("disabled", st)

    def test_register_app_writes_the_descriptor_packages_install(self):
        skai_settings.register_app("sk_notes", "sk_notes", "Notes: SKAI chat, summaries, questions about the whole vault",
                                   kinds=("chat", "embedding"), detect=None)
        written = json.loads((self.dir / "apps.d" / "sk_notes.json").read_text(encoding="utf-8"))
        packaged = json.loads((ROOT / "packaging/skorpion-suite/apps.d/sk_notes.json").read_text(encoding="utf-8"))
        self.assertEqual(written, packaged)
        self.assertEqual(written["models"], ["chat", "embedding"])


if __name__ == "__main__":
    unittest.main()

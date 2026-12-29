"""Проверки структуры кнопок запуска и уникальности идентификаторов."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InterfaceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.buttons = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "button" and attrs.get("id") in ("analyze", "research-analyze"):
            self.current = attrs["id"]
            self.buttons[self.current] = {"spans": [], "text": []}
        elif self.current and tag == "span":
            self.buttons[self.current]["spans"].append(attrs)

    def handle_endtag(self, tag):
        if tag == "button":
            self.current = None

    def handle_data(self, data):
        if self.current and data.strip():
            self.buttons[self.current]["text"].append(data.strip())


class InterfaceTextTests(unittest.TestCase):
    def setUp(self):
        self.html = InterfaceParser()
        self.html.feed((ROOT / "static/index.html").read_text(encoding="utf-8"))
        self.js = (ROOT / "static/app.js").read_text(encoding="utf-8")

    def test_button_labels_and_icons_are_separate(self):
        for id_, label in (("analyze", "Запустить анализ"),
                           ("research-analyze", "Запустить эксперимент")):
            button = self.html.buttons[id_]
            self.assertEqual(button["text"], [label])
            self.assertEqual(len(button["spans"]), 2)
            self.assertEqual(button["spans"][0]["data-icon"], "play")
            self.assertEqual(button["spans"][0]["aria-hidden"], "true")
            self.assertEqual(button["spans"][1]["id"], id_ + "-label")
            self.assertIn(f'$("{id_}-label").textContent=', self.js)
        self.assertNotIn('querySelector("span:last-child")', self.js)

    def test_unique_ids_and_version(self):
        self.assertTrue(all(n == 1 for n in Counter(self.html.ids).values()))
        self.assertIn("Версия 0.5.1", (ROOT / "static/index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

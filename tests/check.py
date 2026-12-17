"""Read-only structural checks for the unmodified starter kit."""
import base64
from collections import Counter
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import stat
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "maintain-ai-preferences"
KINDS = {"Projects", "Cases", "Preferences", "Methods", "Context"}
TEMPLATES = {"AI-Memory/Start.md"} | {"AI-Memory/" + k + "/_template.md" for k in KINDS}
FILES = TEMPLATES | {
    "INSTALL.md", "install.py", "LICENSE", "README.md", "README.en.md", "Start.html",
    "Review-Later/_template.md", "examples/Two-windows.md", "prompts/Manual.md",
    "docs/Guide.md", "docs/Privacy.md", "evals/Scenarios.md",
    "skills/maintain-ai-preferences/SKILL.md",
    "skills/maintain-ai-preferences/LICENSE",
    "skills/maintain-ai-preferences/agents/openai.yaml",
    "skills/maintain-ai-preferences/references/records.md",
    "skills/maintain-ai-preferences/references/review.md",
    "tests/test_install.py", "tests/check.py", "tests/browser.cjs", "tests/README.md",
}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.sources = []
        self.csp = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for name in ("src", "href", "action", "srcset", "formaction"):
            if name in attrs:
                self.sources.append(attrs[name])
        if attrs.get("http-equiv") == "Content-Security-Policy":
            self.csp = attrs["content"]


class Starter(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "Start.html").read_text(encoding="utf-8")

    def test_kit(self):
        for name in FILES:
            path = ROOT / name
            self.assertTrue(path.is_file() and not path.is_symlink(), name)
            self.assertIn(ROOT, path.resolve().parents)
        self.assertFalse((ROOT / "AGENTS.md").exists())
        self.assertFalse((ROOT / "AI-Memory/Review-Later").exists())
        self.assertFalse((ROOT / "AI-Memory/Inbox").exists())

    def test_license(self):
        s = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(s.startswith("MIT License\n\nCopyright (c) 2026 ICstudy"))
        self.assertEqual((SKILL / "LICENSE").read_text(encoding="utf-8"), s)
        self.assertIn("Permission is hereby granted", s)
        self.assertIn("THE SOFTWARE IS PROVIDED", s)

    def test_markdown(self):
        for name in FILES:
            if not name.endswith(".md"):
                continue
            s = (ROOT / name).read_text(encoding="utf-8")
            self.assertTrue(s.strip())
            self.assertEqual(s.count("~~~") % 2, 0)
            self.assertEqual(s.count("```") % 2, 0)
            for ref in re.findall(r"\]\(([^)]+)\)", s):
                if ref in {
                    "https://github.com/ICstudy/maintain-ai-preferences/releases/download/v0.2.0/Maintain-AI-Preferences-v0.2.0.zip",
                    "https://github.com/ICstudy/maintain-ai-preferences/releases/tag/v0.1.1",
                }:
                    self.assertIn(name, {"README.md", "README.en.md"})
                    continue
                target = ((ROOT / name).parent / ref).resolve().relative_to(ROOT)
                self.assertIn(target.as_posix(), FILES, name)

    def test_skill(self):
        s = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        front, body = s.removeprefix("---\n").split("\n---\n", 1)
        self.assertEqual(front.splitlines()[0], "name: " + SKILL.name)
        self.assertTrue(1 <= len(json.loads(front.splitlines()[1].split(": ", 1)[1])) <= 1024)
        self.assertIn('version: "0.2.0"', front)
        receipt = body.split("~~~text\n", 1)[1].split("\n~~~", 1)[0]
        self.assertEqual(len(receipt.splitlines()), 3)
        self.assertIn(receipt, (ROOT / "INSTALL.md").read_text(encoding="utf-8"))
        self.assertLess(len(body.splitlines()), 500)
        self.assertFalse((SKILL / "scripts").exists())

    def test_release(self):
        version = "v0.2.0"
        base = "https://github.com/ICstudy/maintain-ai-preferences/"
        for name in ("README.md", "README.en.md"):
            doc = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(base + "blob/" + version + "/INSTALL.md", doc)
            self.assertIn(base + "releases/download/" + version +
                          "/Maintain-AI-Preferences-" + version + ".zip", doc)
        self.assertIn("AI-Memory-" + version + ".zip", self.html)
        self.assertIn(">" + version + "</span>", self.html)

    def test_download(self):
        encoded = re.search(r"const starterBase64='([^']+)';", self.html).group(1)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(encoded, validate=True))) as z:
            self.assertCountEqual(z.namelist(), TEMPLATES | {"AI-Memory/LICENSE"})
            self.assertEqual(z.comment, b"")
            for i in z.infolist():
                self.assertTrue(stat.S_ISREG(i.external_attr >> 16))
                self.assertFalse(i.extra or i.comment)
                self.assertLess(i.file_size, 16384)
                member = "LICENSE" if i.filename == "AI-Memory/LICENSE" else i.filename
                self.assertEqual(z.read(i), (ROOT / member).read_bytes())

    def test_templates(self):
        types = json.loads(re.search(r"const types=(\[.*?\]);\n", self.html).group(1))
        self.assertCountEqual([t["dir"] for t in types], KINDS | {"Review-Later"})
        for t in types:
            base = ROOT if t["dir"] == "Review-Later" else ROOT / "AI-Memory"
            raw = (base / t["dir"] / "_template.md").read_text(encoding="utf-8")
            self.assertEqual(re.findall("^## (.+)$", raw, re.M), [f[0] for f in t["fields"]])
            self.assertIn(t["title"], raw)
            self.assertIn(t["status"], raw)
            self.assertNotIn("虚构示例", raw)

    def test_local_page(self):
        page = Page()
        page.feed(self.html)
        self.assertTrue(page.ids)
        self.assertEqual(max(Counter(page.ids).values()), 1)
        self.assertFalse(page.sources)
        self.assertIn("default-src 'none'", page.csp)
        self.assertIn("connect-src 'none'", page.csp)
        body = re.sub(r"const starterBase64='[^']+';", "", self.html)
        self.assertNotRegex(body, r"(?i)https?://|XMLHttpRequest|fetch\s*\(|WebSocket|sendBeacon|localStorage|sessionStorage|indexedDB|\.innerHTML\b")
        for id_ in re.findall(r"on\('([^']+)',", body):
            self.assertIn(id_, page.ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)

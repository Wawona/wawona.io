#!/usr/bin/env python3
"""Fixture-driven tests for Markdown scanner and fail-closed regression gate."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

PATH = Path(__file__).with_name("grade-docs.py")
spec = importlib.util.spec_from_file_location("grade_docs", PATH)
g = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = g
spec.loader.exec_module(g)
POLICY = json.loads((PATH.parents[1] / "docs/doc-quality-policy.json").read_text())


class GraderTests(unittest.TestCase):
    def fixture(self, body, filename="content/docs/user/example.md", extra=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / filename
            path.parent.mkdir(parents=True)
            path.write_text(body)
            for name, text in (extra or {}).items():
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
            pages, routes = g.pages(root)
            page = pages[Path(filename).relative_to("content").as_posix()]
            return g.grade(page, POLICY, pages, routes, root)

    def rules(self, page):
        return [f["rule"] for f in page["findings"]]

    def test_markdown_exclusions_and_visible_faq(self):
        text = """+++
title = "GPU &mdash;"
+++
<!-- CPU \u2014 ignore -->
<style>
.fake { content: "GPU \u2014 robust"; }
</style>
<details>
<summary>
    What does GPU mean?
    <button aria-label="GPU"><svg>CPU</svg>
        Link Copied
    </button>
</summary>
<div class="faq-answer">

A graphics processing unit (GPU) renders graphics. See `CPU \u2014` and ``[here](/bad/)``.

```sh
echo GPU \u2014 robust
```

Read [Wayland notes](https://example.org/GPU/robust).

</div>
</details>
"""
        page = self.fixture(text)
        self.assertNotIn("em-dash", self.rules(page))
        self.assertNotIn("voice", self.rules(page))
        self.assertNotIn("local-link", self.rules(page))
        self.assertNotIn("link-text", self.rules(page))
        self.assertNotIn("CPU", [f["key"] for f in page["findings"]])
        self.assertNotIn("acronym-first-use", self.rules(page))
        # FAQ summary is a human-visible first use; HTML heading exception is
        # modeled separately, so the opener can be defined in its own paragraph.
        self.assertGreater(page["metrics"]["prose_words"], 5)
        visible = " ".join(s.text for s in g.scan(text)[0])
        self.assertNotIn("Copied", visible)
        self.assertNotIn("fake", visible)
        self.assertIn("What does GPU mean?", visible)

    def test_hidden_fences_inline_code_comments_frontmatter(self):
        page = self.fixture("+++\ntitle = \"GPU \u2014\"\n+++\n\n```c\nCPU \u2014 robust\n```\n\n~~~text\nSSH \u2014\n~~~\n\n<!-- GPU \u2014 -->\n\nUse `GPU \u2014` and ``[here](/broken/)``.\n")
        self.assertEqual(page["findings"], [])

    def test_first_acronym_definition_and_heading(self):
        page = self.fixture("## GPU rendering\n\nA graphics processing unit (GPU) renders a scene.\n\nGPU drivers vary.\n")
        self.assertNotIn("acronym-first-use", self.rules(page))
        self.assertNotIn("acronym-first-use", self.rules(self.fixture("Virtual machines (VMs) run guests.\n")))
        late = self.fixture("GPU drives the display. A graphics processing unit (GPU) performs parallel work.\n")
        self.assertIn("acronym-first-use", self.rules(late))
        self.assertIn("acronym-first-use", self.rules(self.fixture("The GPU drives the display.\n")))
        self.assertIn("acronym-unclassified", self.rules(self.fixture("The XYZ subsystem.\n")))
        self.assertNotIn("acronym-first-use", self.rules(self.fixture("KDE is the desktop.\n")))

    def test_exact_path_line_and_dash_entities(self):
        page = self.fixture("+++\ntitle=\"ignored\"\n+++\n\nUse this &mdash; now.\nA\u2013B.\n5\u201315 MB.\n")
        dashes = [f for f in page["findings"] if f["rule"] in {"em-dash", "en-dash"}]
        self.assertEqual([f["line"] for f in dashes], [5, 6, 7])

    def test_local_links_aliases_and_generic_labels(self):
        page = self.fixture("See [here](/old/), [Page](@/docs/user/target.md), [Missing](/missing/).\n",
                            extra={"content/docs/user/target.md": '+++\naliases=["old"]\n+++\n\n## Setup\n'})
        self.assertEqual(self.rules(page).count("local-link"), 1)
        self.assertEqual(self.rules(page).count("link-text"), 1)

    def test_owner_fact_guard_distinguishes_past_and_remote(self):
        self.assertTrue(g.current_bundling_claim("Wawona bundles Weston and Niri."))
        self.assertTrue(g.current_bundling_claim("Weston and Niri are bundled with Wawona."))
        self.assertFalse(g.current_bundling_claim("Wawona does not bundle Weston."))
        self.assertFalse(g.current_bundling_claim("Wawona previously bundled Weston."))
        self.assertFalse(g.current_bundling_claim("Run Weston remotely using SSH."))
        self.assertIn("owner-fact-blocker", self.rules(self.fixture("Wawona ships with Niri.\n")))
        self.assertIn("review-compositor-delivery", self.rules(self.fixture("Wawona can run Weston from Machines.\n")))

    def test_faq_shipping_question_implied_claim(self):
        question = "<details>\n<summary>\n    What compositors ship?\n</summary>\n<div class=faq-answer>\n\n"
        original = "Wawona can run Weston and Niri as real desktop environments you start from Machines."
        page = self.fixture(question + original + "\n</div>\n</details>\n")
        self.assertIn("owner-fact-blocker", self.rules(page))
        clarified = self.fixture(question + "Wawona can run Weston and Niri remotely via SSH. Neither is bundled.\n</div>\n</details>\n")
        self.assertNotIn("owner-fact-blocker", self.rules(clarified))

    def test_length_headings_and_generated_scope(self):
        text = "### Skipped heading\n\n" + "word " * 42 + ".\n"
        page = self.fixture(text)
        self.assertIn("heading-skip", self.rules(page))
        self.assertIn("sentence-long", self.rules(page))
        p = self.fixture("<!-- AUTO-GENERATED -->\n\nGPU.\n")
        self.assertIsNone(p["score"])
        self.assertTrue(p["generated"])
        self.assertIn("acronym-first-use", self.rules(p))
        p = self.fixture("+++\nrender=false\n+++\n\nGPU.\n")
        self.assertIsNone(p["score"])
        self.assertFalse(p["rendered"])

    def test_regression_new_worsened_and_fixed(self):
        before = g.baseline([self.fixture("CPU and GPU.\n")])
        equal = g.baseline([self.fixture("\nCPU and GPU.\n")])
        better = g.baseline([self.fixture("A central processing unit (CPU). GPU.\n")])
        new = g.baseline([self.fixture("CPU, GPU, and SDK.\n")])
        self.assertFalse(g.regressions(before, equal))
        self.assertFalse(g.regressions(before, better))
        self.assertTrue(g.regressions(before, new))
        a = g.baseline([self.fixture("word " * 38 + ".")])
        b = g.baseline([self.fixture("word " * 50 + ".")])
        self.assertTrue(g.regressions(a, b))

    def test_table_and_list_labels_not_sentences(self):
        page = self.fixture("| Item | Details |\n| --- | --- |\n| GPU | " + "word " * 80 + "|\n\n- Short list.\n")
        self.assertIn("acronym-first-use", self.rules(page))
        self.assertNotIn("sentence-long", self.rules(page))


if __name__ == "__main__":
    unittest.main(verbosity=2)

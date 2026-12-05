"""Small, offline checks for the generated GitHub profile."""
import importlib.util
import json
import re
import unittest
from html.parser import HTMLParser
from html import unescape
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("renderer", ROOT / "scripts/render_readme.py")
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "sample-apps.json").read_text())
        cls.readme = renderer.render_readme(cls.data)

    def test_generated_readme_is_current(self):
        self.assertEqual(self.readme, (ROOT / "README.md").read_text())

    def test_six_distinct_features(self):
        apps = self.data["apps"]
        self.assertEqual(len(apps), 6)
        self.assertEqual(len({a["repo"] for a in apps}), 6)
        self.assertEqual(self.readme.count('<td width="50%"'), 6)

    def test_text_is_not_image_only(self):
        for app in self.data["apps"]:
            self.assertIn(app["blurb"], unescape(self.readme))
            self.assertIn("; ".join(app["features"]), self.readme)
            self.assertTrue(app["alt"])

    def test_local_images_exist_and_decode(self):
        for path in re.findall(r'(?:src|srcset)="(assets/[^"]+)"', self.readme):
            with Image.open(ROOT / path) as image:
                image.verify()

    def test_picture_has_theme_sources_and_fallback(self):
        self.assertEqual(self.readme.count("<picture>"), 14)
        self.assertEqual(self.readme.count('(prefers-color-scheme: dark)'), 14)
        self.assertEqual(self.readme.count('<img src="'), 26)

    def test_no_unverified_live_calls_to_action(self):
        self.assertNotIn(">Live", self.readme)
        self.assertNotIn("100.27.41.46", self.readme)
        self.assertNotIn("img.shields.io", self.readme)

    def test_healthcare_caveat_survives(self):
        self.assertIn("synthetic/public data and is not a medical device.", self.readme)

    def test_variable_project_counts(self):
        for count in (0, 1, 3, 6):
            data = {**self.data, "apps": self.data["apps"][:count]}
            self.assertEqual(renderer.render_readme(data).count('<td width="50%"'), count)

    def test_generated_dimensions(self):
        for mode in renderer.MODES:
            self.assertEqual(renderer.hero(mode, self.data["profile"]).size, (1600, 460))
            for app in self.data["apps"]:
                self.assertEqual(renderer.app_image(app, mode).size, (1000, 580))
                self.assertEqual(renderer.feature_capsules(app, mode).size, (1000, 150))

    def test_updated_editorial_direction(self):
        self.assertNotIn("Engineering focus", self.readme)
        self.assertNotIn("Hi, I'm", self.readme)
        self.assertNotIn(">Source code</a>", self.readme)
        self.assertEqual(self.readme.count("Prominent tech features"), 6)
        self.assertEqual(self.readme.count('alt="Watch demo"'), 5)
        self.assertEqual(self.readme.count('alt="Source code"'), 6)
        self.assertIn("Understand the problem. Choose what works.", self.readme)
        self.assertIn("**Solve the issue—tech or otherwise.**", self.readme)
        self.assertIn("From emerging tech to working systems.", self.readme)
        self.assertIn("Analyze. Explore. Build. Keep learning.", self.readme)
        self.assertIn("## Recent work", self.readme)
        self.assertIn("[Recent work](#recent-work)", self.readme)
        self.assertNotIn("Projects in practice", self.readme)
        self.assertIn("Apps · Applied AI · Cloud · Innovation", self.readme)
        self.assertNotIn("Selected builds", self.readme)

    def test_each_project_has_one_continuous_cell(self):
        for index in range(0, 6, 2):
            pair = renderer.project_pair(self.data["apps"][index:index + 2])
            self.assertEqual(pair.count("<tr>"), 1)
            self.assertEqual(pair.count('<td width="50%"'), 2)
            # Story follows fixed-height media/features, so text cannot move them.
            self.assertLess(pair.index("Prominent tech features"),
                            pair.index(renderer.escape(self.data["apps"][index]["blurb"])))

    def test_visual_principles_have_complete_text_alternative(self):
        for step in self.data["approach"]:
            self.assertIn(step["title"], self.readme)
            self.assertIn(step["body"], self.readme)
        for mode in renderer.MODES:
            self.assertEqual(renderer.approach_panel(self.data["approach"], mode).size, (1600, 330))

    def test_capsule_labels_fit_without_clipping(self):
        measure = renderer.ImageDraw.Draw(Image.new("RGB", (1, 1)))
        for app in self.data["apps"]:
            self.assertEqual(len(app["features"]), 4)
            for label in app["features"]:
                self.assertLess(measure.textlength(label, font=renderer.font(24)), 420)

    def test_capsule_surroundings_are_transparent(self):
        for mode in renderer.MODES:
            for app in self.data["apps"]:
                image = renderer.feature_capsules(app, mode)
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getpixel((0, 0))[3], 0)
                with Image.open(ROOT / "assets/cards" / f'{app["id"]}-features-{mode}.png') as saved:
                    self.assertEqual(saved.mode, "RGBA")
                    self.assertEqual(saved.getpixel((0, 0))[3], 0)

    def test_readme_html_is_balanced(self):
        class Balance(HTMLParser):
            def __init__(self):
                super().__init__()
                self.stack = []

            def handle_starttag(self, tag, attrs):
                if tag not in ("img", "source", "br", "hr"):
                    self.stack.append(tag)

            def handle_endtag(self, tag):
                self.assert_tag(tag)

            def assert_tag(self, tag):
                if not self.stack or self.stack.pop() != tag:
                    raise AssertionError(f"Unbalanced tag: {tag}")

        parser = Balance()
        parser.feed(self.readme)
        self.assertEqual(parser.stack, [])

    def test_render_is_reproducible(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with patch.object(renderer, "CARDS_DIR", directory):
                image = renderer.hero("light", self.data["profile"])
                renderer.save(image, "first.png")
                renderer.save(image, "second.png")
                self.assertEqual((directory / "first.png").read_bytes(),
                                 (directory / "second.png").read_bytes())


if __name__ == "__main__":
    unittest.main()

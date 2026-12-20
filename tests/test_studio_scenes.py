"""Scene prompts, replay and both offline viewers use the public PyDraw inputs."""

import argparse
import ast
import base64
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import features
from examples import replay, scene_book, studio_lab
from pydraw import plot
from pydraw.studio_scenes import recipe_code


class StudioScenes(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, PYDRAW_EXP="")
        env.start()
        self.addCleanup(env.stop)

    def test_unprefixed_words_keep_the_general_renderer(self):
        text = "a fox in a snowy forest"
        self.assertNotIn("studio_scene", plot(text, size=80).scene)
        cue = "studio scene of " + text
        self.assertIn("studio_scene", plot(cue, size=80).scene)
        with patch.dict(os.environ, PYDRAW_EXP="studio=0"):
            self.assertNotIn("studio_scene", plot(cue, size=80).scene)
            self.assertIn("studio_scene", plot(cue, style="studio", size=80).scene)
        face = plot("studio portrait of a woman in a red sweater", size=68)
        self.assertIn("studio", face.scene)
        self.assertNotIn("studio_scene", face.scene)

    def test_unknown_combinations_go_back_to_general_drawing(self):
        for words in (
            "two foxes",
            "a train and a castle",
            "a fox beside a blue teapot",
            "a bicycle, window light from the right",
        ):
            with self.subTest(words=words):
                image = plot("studio scene of " + words, size=84, seed=3)
                self.assertNotIn("studio_scene", image.scene)
                self.assertIn("Using the general renderer", "\n".join(image.trace))
                self.assertEqual(image.to_png(), plot(words, size=84, seed=3).to_png())

    def test_gallery_prompts_draw_without_images_or_saved_arrays(self):
        kinds = set()
        checksums = set()
        with (
            patch("PIL.Image.open", side_effect=AssertionError("read a picture")),
            patch("numpy.load", side_effect=AssertionError("read an array")),
        ):
            for row in scene_book.entries(size=77, seed=17):
                if row["version"] == 0:
                    continue
                with self.subTest(prompt=row["prompt"]):
                    image = plot(**row["recipe"])
                    meta = image.scene["studio_scene"]
                    kinds.add(meta["kind"])
                    self.assertEqual(meta["recipe"], row["recipe"])
                    self.assertEqual(image.to_pil().size, (77, 77))
                    digest = scene_book.digest(image.to_pil())
                    self.assertNotIn(digest, checksums)
                    checksums.add(digest)
                    ast.parse(recipe_code(meta["recipe"]))
        self.assertEqual(
            kinds,
            {"landscape", "wildlife", "woodland", "tabletop", "cosmos", "ocean", "owl", "flowers", "city"},
        )

    def test_prompt_flag_and_recipe_draw_identically(self):
        words = "two yellow ducks swimming on a lake at sunset, watercolor"
        for style, samples in (("studio", 1), ("studio-hq", 4)):
            with self.subTest(style=style):
                im = plot(words, style=style, seed=-2, size=119)
                meta = im.scene["studio_scene"]
                self.assertEqual((meta["medium"], meta["samples"], meta["ducks"]), ("watercolor", samples, 2))
                recipe = dict(text=style + " scene of " + words, seed=-2, size=119)
                self.assertEqual(meta["recipe"], recipe)
                self.assertEqual(im.to_png(), plot(**recipe).to_png())
                self.assertNotEqual(im.to_png(), plot(**dict(recipe, seed=7)).to_png())

    def test_objects_survive_adjacent_descriptive_words(self):
        for text, objects in (
            ("a red apple to the right of a green pear", ["pear", "apple"]),
            ("a red apple to the left of a green pear", ["apple", "pear"]),
            (
                "a steaming blue mug of coffee beside two pears, window light from the right",
                ["cup", "pear", "pear"],
            ),
        ):
            self.assertEqual(plot(text, style="studio", size=99).scene["studio_scene"]["objects"], objects)
        ocean = "an octopus underwater with coral and jellyfish"
        general = plot(ocean, size=90)
        self.assertIn("octopus", [e["concept"] for e in general.scene["entities"]])
        with patch.dict(os.environ, PYDRAW_LANG_OFF="underwater"):
            legacy = plot(ocean, size=90)
            self.assertNotIn("octopus", [e["concept"] for e in legacy.scene["entities"]])
        sea = plot("studio scene of " + ocean, size=90).scene["studio_scene"]
        self.assertEqual((sea["octopus"], sea["jellyfish"], sea["reef"]), (1, 1, True))

    def test_controlled_edits_and_new_prompts(self):
        for body, key, expected in (
            ("a blue planet with rings", "rings", True),
            ("five white tulips in a red vase", "flowers", 5),
            ("a rainy city street with a blue car", "car", True),
            ("four yellow mushrooms with fireflies", "mushrooms", 4),
            ("a white rabbit with blue eyes in spring", "animal", "rabbit"),
            ("a snowy owl perched on a branch", "plumage", "snowy"),
            ("a lighthouse in the rain, etching", "medium", "engraving"),
            ("a sleeping tabby cat, black and white", "medium", "monochrome"),
            ("a rocket in space, pixel art", "medium", "pixel"),
        ):
            with self.subTest(body=body):
                self.assertEqual(plot(body, style="studio", size=79).scene["studio_scene"][key], expected)

    def test_pasted_general_prompts_do_not_switch_to_studio(self):
        parser = argparse.ArgumentParser()
        for prefix in ("", "studio scene of ", "studio-hq scene of "):
            args = argparse.Namespace(
                prompt=prefix + "a sailboat on a lake", item=None, size=65, seed=4, style=None, replace=[]
            )
            recipe, expected = replay.choose(args, {}, parser)
            self.assertIsNone(expected)
            self.assertEqual(plot(**recipe).to_png(), plot(args.prompt, size=65, seed=4).to_png())
        args.style = "studio"
        recipe, _ = replay.choose(args, {}, parser)
        self.assertEqual(plot(**recipe).scene["studio_scene"]["samples"], 1)


class OfflineViewers(unittest.TestCase):
    @unittest.skipUnless(features.check("webp"), "WebP is required to pack the viewer")
    def test_scene_gallery_checks_the_words_and_png(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(scene_book, "STUDIES", scene_book.STUDIES[1:2]),
            redirect_stdout(StringIO()),
        ):
            path = Path(tmp)
            scene_book.render(path, size=88, seed=11)
            scene_book.package(path)
            self.assertEqual(scene_book.verify(path), 4)
            self.assertEqual(scene_book.verify(path, size=76), 4)
            html = (path / "Scene Gallery.html").read_text(encoding="utf8")
            self.assertIn("data:image/webp;base64,", html)
            self.assertNotIn("__SCENES__", html)
            self.assertNotIn("Portrait%20Lab.html", html)
            original = path / "scenes/beacon.png"
            original.write_bytes((path / "scenes/beacon-general.png").read_bytes())
            with self.assertRaisesRegex(ValueError, "Damaged PNG"):
                scene_book.package(path)
            with patch("sys.argv", ["render.py", "--book", tmp, "--verify"]):
                replay.main()  # The viewer is disposable. Only the recipe hashes count here.
            manifest = path / "recipes.json"
            rows = json.loads(manifest.read_text(encoding="utf8"))
            rows[1]["recipe"]["text"] = "a different prompt"
            manifest.write_text(json.dumps(rows), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "Inconsistent scene recipe"):
                scene_book.verify(path)

    def test_linked_lab_loads_one_pose_at_a_time_and_keeps_original_bytes(self):
        lab = studio_lab
        with (
            TemporaryDirectory() as tmp,
            patch.multiple(lab, AGES=(24, 78), TURNS=(-22,), EXPRESSIONS=("slight smile",)),
        ):
            path = Path(tmp)
            html = path / "Portrait Lab.html"
            poses = list(product(lab.AGES, lab.TURNS, lab.EXPRESSIONS))
            for pose in poses:
                for look in lab.LOOKS:
                    name = lab.frame_name(*pose, look)
                    (path / name).write_bytes(name.encode())
            lab.package(path, html, linked=True)
            text = html.read_text(encoding="utf8")
            data = json.loads(
                text.split('<script type="application/json" id="data">', 1)[1].split("</script>", 1)[0]
            )
            self.assertEqual(data["frames"], [])
            self.assertEqual(len(data["initial"]), 9)
            self.assertEqual(len(data["prompts"]), 18)
            self.assertEqual(len(data["bundles"]), len(poses))
            self.assertNotIn("__POSTER__", text)
            for key, pose in enumerate(poses):
                bundle = path / data["folder"] / data["bundles"][key]
                payload = (
                    bundle.read_text(encoding="utf8")
                    .strip()
                    .removeprefix(f"loadPortrait({key},")
                    .removesuffix(")")
                )
                for look, b64 in zip(lab.LOOKS, json.loads(payload), strict=True):
                    self.assertEqual(base64.b64decode(b64), (path / lab.frame_name(*pose, look)).read_bytes())
            bundle.write_text("different", encoding="utf8")
            with self.assertRaises(FileExistsError):
                lab.package(path, html, linked=True)

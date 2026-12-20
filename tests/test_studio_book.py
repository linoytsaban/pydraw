"""Studio's example pictures are reproducible public plot calls."""

import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pydraw import plot
from pydraw.figure.studio import compile_prompt
from examples import frame_cache, prompt_book as book, replay


class PromptBook(unittest.TestCase):
    def test_entries_are_plain_prompts(self):
        records = list(book.entries())
        self.assertEqual(len(records), len({r["id"] for r in records}))
        self.assertEqual(Counter(r["group"] for r in records), dict(portraits=12, edits=24, versions=8))
        for record in records:
            recipe = record["recipe"]
            self.assertEqual(set(recipe), {"text", "seed", "size", "style"})
            p = compile_prompt(recipe["text"], recipe["seed"])
            self.assertIsNotNone(p, record["id"])
            self.assertEqual(p.metadata(recipe["size"], 4)["recipe"], recipe)

    def test_edit_controls_only_change_words(self):
        changes = {
            (r["title"], r["expression"], r["light"]): r["recipe"]
            for r in book.entries()
            if r["group"] == "edits"
        }
        for (_, title, seed, who), (expression, words), (light, look) in product(
            book.SITTERS, book.EXPRESSIONS, book.LIGHTS
        ):
            recipe = changes[title, expression, light]
            self.assertEqual(recipe["seed"], seed)
            self.assertEqual(recipe["text"], ", ".join((who, book.HOLD, words, look)))

    def test_replay_edits_relinquish_exact_hash(self):
        item = next(book.entries())
        item["sha256_rgb"] = "recorded"
        index = {item["id"]: item}
        parser = argparse.ArgumentParser()
        args = argparse.Namespace(item=item["id"], size=None, style=None, seed=None, replace=[])
        self.assertEqual(replay.choose(args, index, parser), (item["recipe"], "recorded"))
        args.replace = [("crooked smile", "laughing")]
        recipe, check = replay.choose(args, index, parser)
        self.assertIsNone(check)
        self.assertIn("laughing", recipe["text"])
        self.assertIn("crooked smile", item["recipe"]["text"])

    def test_replay_can_preview_a_pasted_hq_prompt(self):
        parser = argparse.ArgumentParser()
        args = argparse.Namespace(
            prompt="Studio-HQ portrait of a woman with a smile",
            item=None,
            size=52,
            style=None,
            seed=3,
            replace=[],
        )
        for style, samples in [(None, 4), ("studio", 1), ("studio-hq", 4)]:
            args.style = style
            recipe, expected = replay.choose(args, {}, parser)
            self.assertIsNone(expected)
            info = plot(**recipe).scene["studio"]
            self.assertEqual(info["samples"], samples)
            self.assertEqual(info["recipe"], recipe)
            self.assertEqual(recipe["text"], args.prompt.replace("-HQ", "") if samples == 1 else args.prompt)

    def test_anatomy_uses_original_words_and_checked_pixels(self):
        from examples import anatomy

        first = next(book.entries(draft=True))
        with tempfile.TemporaryDirectory() as root, patch.object(anatomy, "ROWS", anatomy.ROWS[:1]):
            cache = Path(root)
            output = cache / "book"
            row = anatomy.make(output, size=192, hq=False)
            self.assertEqual(len(row), 4)
            self.assertEqual(len({r["recipe"]["seed"] for r in row}), 1)
            self.assertEqual(len({r["prompt"].removesuffix(r["title"]) for r in row}), 1)
            self.assertEqual(len({r["sha256_rgb"] for r in row}), 4)
            self.assertTrue(all(r["prompt"] == r["recipe"]["text"] for r in row))
            with patch.object(book, "entries", return_value=[first]):
                book.render(cache, draft=True)
                book.package(cache, output, draft=True, studies=row)
                self.assertEqual(json.loads((output / "recipes.json").read_text())[1:], row)
                log = StringIO()
                with (
                    patch("sys.argv", ["render.py", "--book", str(output), "--verify"]),
                    redirect_stdout(log),
                ):
                    replay.main()
                self.assertIn("5 plain prompts matched the saved RGB hashes", log.getvalue())
                row[-1]["sha256_rgb"] = "bad"
                with self.assertRaisesRegex(ValueError, "damaged anatomy"):
                    book.package(cache, output, draft=True, studies=row)

    def test_comparison_rejects_a_different_input_or_corrupt_png(self):
        record = next(r for r in book.entries(draft=True) if r["group"] == "versions")
        record["recipe"]["size"] = 40
        with tempfile.TemporaryDirectory() as folder, patch.object(book, "entries", return_value=[record]):
            tmp = Path(folder)
            frame = tmp / (record["id"] + ".png")
            before = tmp / "before"
            after = tmp / "after"
            book.render(tmp, draft=True)
            self.assertTrue(frame_cache.complete(frame))
            self.assertEqual(frame.read_bytes(), plot(**record["recipe"]).to_png())
            book.package(tmp, before, draft=True)
            self.assertEqual(book.verify(before), 1)
            book.package(tmp, after, draft=True, previous=before)
            recipes = json.loads((before / "recipes.json").read_text())
            self.assertEqual(recipes[0]["sha256_rgb"], book.digest(frame.read_bytes()))
            record["recipe"]["seed"] += 1
            with self.assertRaisesRegex(ValueError, "different input"):
                book.package(tmp, after, previous=before)
            record["recipe"]["seed"] -= 1
            recipes[0]["sha256_rgb"] = "bad"
            (before / "recipes.json").write_text(json.dumps(recipes))
            with self.assertRaisesRegex(ValueError, "damaged picture"):
                book.package(tmp, after, previous=before)
            frame.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "Unfinished"):
                book.package(tmp, after)

    def test_separate_medium_survives_replay(self):
        for text, style in [
            ("studio portrait of a woman", "ink"),
            ("studio-hq portrait of a man", "gouache"),
            ("portrait of a man", "anime"),
        ]:
            with self.subTest(text=text, style=style):
                with patch.dict("os.environ", PYDRAW_EXP="studio=1"):
                    im = plot(text, seed=9, size=42, style=style)
                with patch.dict("os.environ", PYDRAW_EXP=""):
                    again = plot(**im.scene["studio"]["recipe"])
                self.assertEqual(im.to_png(), again.to_png())


class PlainLanguagePortraits(unittest.TestCase):
    def portrait(self, words, seed=43):
        plan = compile_prompt("studio portrait of " + words, seed)
        self.assertIsNotNone(plan, words)
        return plan

    def test_age_words_and_unambiguous_framing(self):
        for words, age in (
            ("a man aged thirty-two", 32),
            ("a 34-year-old brunette", 34),
            ("a woman age fifty", 50),
        ):
            self.assertEqual(self.portrait(words).person.age, age)
        for words in (
            "a full-length man",
            "a woman, full body",
            "a woman, head to toe",
            "a man, waist up",
            "a man aged seventeen",
            "two women",
            "a woman with a dog",
        ):
            self.assertIsNone(compile_prompt("studio portrait of " + words), words)
        for word in ("diamond-shaped", "angular", "clean-shaven"):
            self.assertEqual(self.portrait("a man with a " + word + " face").framing, "portrait")

    def test_front_teeth_preserve_camera(self):
        for seed in (4, 11, 43):
            plan = self.portrait("a man", seed)
            for addition in (
                "with a gap between his two front teeth",
                "in front of a forest green wall",
                "with a grin, not showing his front teeth",
                "with a five o'clock shadow",
            ):
                edit = self.portrait("a man " + addition, seed)
                self.assertEqual(
                    (plan.pose.yaw, plan.pose.roll, plan.pose.pitch),
                    (edit.pose.yaw, edit.pose.roll, edit.pose.pitch),
                )
        self.assertEqual(self.portrait("a man, head turned 22 degrees to his left").pose.yaw, -22)
        self.assertEqual(self.portrait("a woman in greyscale").mode, "noir")

    def test_spoken_directions(self):
        self.assertEqual(self.portrait("a woman, her eyes are closed").head.action.closure, 1.0)
        self.assertTrue(self.portrait("a woman with one eye closed").head.action.wink)
        self.assertEqual(self.portrait("a woman, her left eye is shut").head.action.wink, 1.0)
        self.assertEqual(
            self.portrait("a man grinning but not showing his front teeth").head.action.opening, 0.0
        )
        self.assertFalse(self.portrait("a man smiling with no gap between his teeth").head.action.tooth_gap)
        self.assertGreater(self.portrait("a woman, her mouth is open").head.action.opening, 0.0)
        self.assertEqual(self.portrait("a man with 5 o'clock shadow").head.beard, "stubble")
        self.assertGreater(self.portrait("a woman, eyebrows raised").head.action.inner, 0.0)

    def test_under_eye_shape_and_colour_are_independent(self):
        import numpy as np
        from pydraw.figure.studio.skin import pigment

        base = "a man with dark eyes"
        a = self.portrait(base).head
        b = self.portrait(base + " and bags under his eyes").head
        c = self.portrait(base + " and dark circles under his eyes").head
        x = np.array([a.E[1][0], a.E[1][0]])
        y = np.array([0.001, 0.19])
        z = a.relief(x, y)
        np.testing.assert_array_equal(z, c.relief(x, y))
        self.assertGreater(b.relief(x, y)[0], z[0])
        self.assertLess(pigment(c, x, y, z)[0].mean(), pigment(a, x, y, z)[0].mean())
        self.assertEqual(a.p["bag"], c.p["bag"])
        self.assertEqual(a.p["under_eye"], b.p["under_eye"])

    def test_streaks_stay_with_their_noun(self):
        import numpy as np

        for seed in (9, 20, 94):
            a = self.portrait("a man with a buzz cut and a beard", seed).head
            b = self.portrait("a man with a buzz cut and a salt-and-pepper beard", seed).head
            self.assertTrue(b.p["silver_beard"])
            self.assertIsNone(b.p["silver_hair"])
            np.testing.assert_array_equal(a.hair_col, b.hair_col)
            c = self.portrait("a man with short salt and pepper hair with a black beard", seed).head
            self.assertFalse(c.p["silver_beard"])
            self.assertEqual(c.p["silver_hair"], "mixed")
            d = self.portrait("a man with silver temples and brown eyes", seed).head
            self.assertEqual(d.p["silver_hair"], "temples")

    def test_frontal_direction_and_eye_contact_are_distinct(self):
        for seed in (7, 21, 111):
            for words in ("facing the camera", "facing the viewer", "front-facing", "frontal view"):
                q = self.portrait("a woman, " + words, seed)
                self.assertEqual(q.pose.yaw, 0)
            q = self.portrait("a woman facing the camera, looking to the right", seed)
            self.assertEqual(q.pose.yaw, 0)
            self.assertGreater(q.head.gaze[0], 0.14)
            q = self.portrait("a woman facing 25 degrees right, looking at the camera", seed)
            self.assertEqual(q.pose.yaw, 25)
            self.assertLess(q.head.gaze[0], -0.14)

    def test_matte_dewy_freckles_and_flush_are_surface_only(self):
        import numpy as np

        text = "a woman with a long dark bob, head upright, chin level, looking at the camera"
        base = self.portrait(text).head
        a = np.linspace(-0.14, 0.14, 40)
        h = base.relief(a, a * 0.8)
        for word, field, wanted in [
            ("matte skin", "gloss", -1.0),
            ("dewy skin", "gloss", 1.0),
            ("flushed cheeks", "blush", 1.0),
            ("a few freckles", "freckles", 1.13),
            ("heavy freckles", "freckles", 4.6),
            ("without freckles", "freckles", 0.0),
        ]:
            test = self.portrait(text + ", " + word).head
            self.assertEqual(test.p[field], wanted, word)
            np.testing.assert_array_equal(h, test.relief(a, a * 0.8))
            np.testing.assert_array_equal(test.hair_col, base.hair_col)
            np.testing.assert_array_equal(test.skin, base.skin)
        im = plot("studio portrait of " + text + ", matte skin", seed=43, size=64)
        other = plot("studio portrait of " + text + ", dewy skin", seed=43, size=64)
        self.assertGreater(np.asarray(other.to_pil()).mean(), np.asarray(im.to_pil()).mean())

    def test_light_is_resolved_independently_of_identity(self):
        import numpy as np
        from pydraw.figure.studio.photography import portrait_key

        prefix = "a man with a copper beard and blue eyes, facing the camera, "
        person = self.portrait(prefix + "window light")
        for name in ("Rembrandt", "butterfly", "clamshell", "split"):
            a, b = (self.portrait(prefix + name + " lighting from the " + v) for v in ("left", "right"))
            self.assertEqual(a.mode, "photo")
            self.assertEqual(a.head.pattern, name.lower())
            self.assertEqual(a.head.p, person.head.p)
            np.testing.assert_array_equal(a.head.hair_col, person.head.hair_col)
            np.testing.assert_array_equal(a.head.iris, person.head.iris)
            np.testing.assert_allclose(portrait_key(a.head), portrait_key(b.head) * [-1, 1, 1], atol=0.00001)
            self.assertAlmostEqual(float(np.linalg.norm(portrait_key(a.head))), 1.0, places=6)
        self.assertEqual(self.portrait(prefix + "black and white, Rembrandt lighting").mode, "noir")
        self.assertEqual(self.portrait(prefix + "a Rembrandt oil painting").mode, "paint")

    def test_signed_curvature_has_no_silhouette_halo(self):
        import numpy as np
        from pydraw.figure.studio.skin import curvature

        shape = (65, 65)
        y, x = np.mgrid[-32:33, -32:33]
        mat = np.where(x * x + y * y < 29**2, 0, -1)
        unit = np.ones((*shape, 3), dtype=np.float32)
        np.testing.assert_allclose(curvature(unit * [0.6, 0.0, 0.8], mat, 192), 0, atol=0.00001)
        unit[..., 0] = x / 32
        unit[..., 1] = -y / 32
        outward = curvature(unit, mat, 192)
        self.assertGreater(outward[32, 32], 0.18)
        self.assertTrue((outward[mat == -1] == 0).all())
        np.testing.assert_allclose(outward, -curvature(-unit, mat, 192), atol=0.00001)

    def test_buzz_cut_culling_preserves_the_hairline(self):
        import numpy as np
        from pydraw.figure.studio import hair

        head = self.portrait("a man with a buzz cut").head
        x = np.linspace(-0.32, 0.32, 23, dtype=np.float32)
        x, y, z = np.meshgrid(x, x + 0.146, x + 0.031)
        skin = head.skin_head(x, y, z)
        actual = hair.distance(head, x, y, z, skin, limit=skin)
        expected = hair.cap(head, x, y, z, skin)
        np.testing.assert_allclose(np.minimum(skin, actual), np.minimum(skin, expected), atol=1e-6)

    def test_contact_sheet_is_text_only(self):
        from examples.anatomy import ROWS, prompts

        rows = list(prompts())
        self.assertEqual(len(rows), len(ROWS) * 4)
        self.assertEqual(len({key for key, *_ in rows}), len(rows))
        rigs = set()
        for key, name, seed, text, phrase in rows:
            self.assertTrue(text.endswith(phrase))
            q = compile_prompt(text, seed)
            self.assertIsNotNone(q, key)
            self.assertIn("studio-hq portrait", text)
            if name == "Light":
                rigs.add(q.head.pattern)
        self.assertEqual(rigs, {"split", "rembrandt", "butterfly", "clamshell"})
        for key, _, seed, text, _ in rows[::4]:
            image = plot(text, size=42, seed=seed)
            recipe = image.scene["studio"]["recipe"]
            self.assertEqual(recipe, dict(text=text, seed=seed, size=42, style="studio-hq"))
            self.assertEqual(image.to_png(), plot(**recipe).to_png(), key)

    def test_app_conversion_keeps_edits(self):
        import numpy as np
        from pydraw.canvas import NPCANVAS

        im = plot("studio portrait of a woman", seed=3, size=42)
        first = im.to_pil()
        if NPCANVAS:
            self.assertNotIn("pixels", vars(im))
        np.testing.assert_array_equal(np.asarray(first), im.pixels)
        im.pixels[4][8] = (29, 0, 48)
        self.assertEqual(im.to_pil().getpixel((8, 4)), (29, 0, 48))

    def test_build_words_belong_to_their_feature(self):
        for who, seed in (("a man", 8), ("a woman", 12), ("a woman with dark skin", 5)):
            q = self.portrait(who, seed)
            for change in (
                "heavy freckles",
                "heavily freckled",
                "large round glasses",
                "thin wire glasses",
                "heavy eyelids",
                "a thin mustache",
                "chubby cheeks",
                "large ears",
                "a long upper lip",
                "thin eyebrows",
                "heavy beard",
                "a long aquiline nose",
            ):
                with self.subTest(who=who, change=change):
                    edit = self.portrait(who + ", " + change, seed)
                    self.assertEqual(edit.person.build, q.person.build)
                    self.assertEqual(edit.person.skin, q.person.skin)
                    self.assertEqual(edit.head.hair, q.head.hair)
                    self.assertEqual(edit.head.hair_color, q.head.hair_color)
                    self.assertEqual(edit.pose.yaw, q.pose.yaw)
        self.assertLess(self.portrait("a thin woman wearing large round glasses").person.build, 0.5)
        self.assertGreater(self.portrait("a heavy man with thin wire spectacles").person.build, 0.5)

    def test_chin_follows_the_lower_lip(self):
        import numpy as np
        from pydraw.figure.studio import lips

        for word in ("frowning", "laughing", "surprised", "mouth open", "shouting", "a grin", "lips parted"):
            a = self.portrait("a woman, " + word).head.action
            top, bottom = lips.borders(a, np.asarray(0.0), np.asarray(0.0))
            self.assertAlmostEqual(float(top), -a.upper_lift)
            self.assertAlmostEqual(float(bottom), a.drop)
            self.assertAlmostEqual(a.upper_lift + a.drop, a.opening)
            self.assertGreater(a.chin_fold, a.drop)

    def test_each_copy_prompt_is_self_contained(self):
        from pydraw.figure import studio_cue

        for draft in (True, False):
            for r in book.entries(draft=draft):
                recipe = r["recipe"]
                words = book.typed_prompt(recipe["text"], recipe["style"])
                match = studio_cue(words)
                self.assertIsNotNone(match, words)
                self.assertEqual(bool(match["hq"]), not draft)
                self.assertEqual(words, book.typed_prompt(words, recipe["style"]))

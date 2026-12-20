"""The examples must be reproducible from the same public text interface."""

import ast
import json
import os
import unittest
from unittest.mock import patch

import numpy as np

from pydraw import plot
from pydraw.figure.studio import compile_prompt, develop
from pydraw.figure.studio import nose


class PromptRoundTrips(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, PYDRAW_EXP="")
        env.start()
        self.addCleanup(env.stop)

    def test_text_opt_in_and_explicit_off(self):
        text = "studio portrait of a woman, short hair, light from the left"
        direct = plot(text, size=78, seed=9)
        self.assertEqual(direct.scene["studio"]["light_side"], -1)
        self.assertEqual(direct.to_png(), plot(text, size=78, seed=9, style="studio").to_png())
        self.assertNotIn("studio", plot("portrait of a woman", size=66).scene)
        with patch.dict(os.environ, PYDRAW_EXP="studio=0"):
            self.assertNotIn("studio", plot(text, size=66).scene)
            self.assertIn("studio", plot(text, style="studio", size=66).scene)

    def test_quality_can_be_requested_in_words(self):
        text = "studio portrait of a man, looking left, wearing silver glasses"
        explicit = plot(text, seed=25, size=67, style="studio-hq")
        by_words = plot(text.replace("studio", "studio-hq"), seed=25, size=67)
        self.assertEqual(by_words.scene["studio"]["samples"], 4)
        self.assertEqual(explicit.to_png(), by_words.to_png())
        replay = by_words.scene["studio"]["recipe"]
        self.assertEqual(by_words.to_png(), plot(**replay).to_png())

    def test_incomplete_count_does_not_crash_the_scene_parser(self):
        from pydraw.understanding import match_noun

        self.assertEqual(match_noun(["a", "pair", "of"], 3), (None, 0))
        self.assertNotIn("studio", plot("studio portrait of a woman with a pair of", size=55).scene)

    def test_groups_and_scenes_still_fall_back(self):
        for text in (
            "studio portrait of two women",
            "studio portrait of a 12 year old child",
            "studio portrait of a cat",
            "studio portrait of Elizabeth Holmes and a colleague",
            "a bowl of fruit in a studio",
        ):
            with self.subTest(text=text):
                actual = plot(text, size=70)
                with patch.dict(os.environ, PYDRAW_EXP="studio=0"):
                    other = plot(text, size=70)
                self.assertNotIn("studio", actual.scene)
                self.assertEqual(actual.to_png(), other.to_png())

    def test_anyone_can_reuse_the_named_description(self):
        with (
            patch("PIL.Image.open", side_effect=AssertionError("picture read")),
            patch("numpy.load", side_effect=AssertionError("array read")),
        ):
            for prompt in (
                "studio portrait of Elizabeth Holmes holding one drop of Python",
                "studio headshot of Elizabeth Holmes with short red hair, glasses, laughing, in profile",
            ):
                image = plot(prompt, size=81, seed=3)
                info = image.scene["studio"]
                self.assertNotIn("holmes", info["expanded_prompt"].lower())
                self.assertEqual(info["preset"], "Elizabeth Holmes")
                ordinary = plot(info["expanded_prompt"], size=81, seed=3)
                self.assertIsNone(ordinary.scene["studio"]["preset"])
                self.assertEqual(ordinary.to_png(), image.to_png())
        self.assertEqual(info["hair"], "short")
        self.assertTrue(info["glasses"])
        self.assertEqual(info["emotion"], "joy")
        self.assertEqual(abs(info["yaw"]), 70)

    def test_stage_and_projector_are_not_tied_to_a_specific_face(self):
        from examples import pitch

        for reveal in (True, False):
            text = pitch.prompt(reveal)
            image = plot(text, seed=pitch.SEED, size=93)
            self.assertEqual(image.scene["studio"]["mode"], "stage")
            self.assertEqual(image.scene["studio"]["numbered_fingers"], reveal)
            self.assertEqual(image.scene["studio"]["sweating"], reveal)
            np.testing.assert_array_equal(image.pixels, pitch.portrait(reveal, 93, 1))
        prompt = "studio portrait of a woman, on stage, raising her hand, five fingers"
        a = plot(prompt, size=124, seed=3)
        b = plot(prompt + ", numbered fingertips", size=124, seed=3)
        self.assertFalse(b.scene["studio"]["stage_logo"])
        self.assertEqual(b.scene["studio"]["fingers"], 5)
        delta = np.any(np.asarray(a.pixels) != np.asarray(b.pixels), axis=-1)
        self.assertTrue(delta.any())
        self.assertFalse(delta[:, 90:].any())

    def test_pose_edits_to_a_description_are_independent(self):
        text = "studio portrait of Elizabeth Holmes"
        original = compile_prompt(text, 3)
        for cue, expected in [
            ("chin up 8 degrees", (-3, 8, 0, 10)),
            ("head tilted 7 degrees right", (-3, -2, 7, 10)),
            ("facing right 17 degrees", (17, -2, 0, 10)),
            ("shoulders turned 27 degrees left", (-3, -2, 0, -27)),
        ]:
            current = compile_prompt(text + ", " + cue, 3)
            p = current.pose
            self.assertEqual((p.yaw, p.pitch, p.roll, p.torso_yaw), expected)
            self.assertEqual(current.head.p, original.head.p)
            self.assertEqual(compile_prompt(current.words, 3).head.p, original.head.p)

    def test_scene_contains_a_complete_replay(self):
        for text, style in (
            ("portrait of a woman with long curly hair in the rain at night, neon lights", "studio"),
            ("studio headshot of a man with stubble, 46 years old, looking left, oil painting", "studio-hq"),
        ):
            image = plot(text, seed=18, size=65, style=style)
            recipe = json.loads(json.dumps(image.scene["studio"]["recipe"]))
            self.assertEqual(recipe["text"], text)
            self.assertEqual(plot(**recipe).to_png(), image.to_png())

    def test_lab_reuses_only_the_shared_exposure(self):
        from examples import studio_lab as lab

        pose = (51, 22, "worried")
        frame = lab.expose(*pose, 65, 1)
        for look in lab.LOOKS:
            with self.subTest(look=look):
                image = plot(lab.prompt(*pose, look), seed=lab.SEED, size=65)
                info = image.scene["studio"]
                self.assertEqual((info["age"], info["yaw"], info["roll"], info["pitch"]), (51, 22, -2, 0))
                self.assertEqual(info["mode"], look)
                preview = develop(frame, look, raining=look == "neon")
                np.testing.assert_array_equal(preview, image.pixels)

    def test_lamp_and_passes_are_promptable(self):
        from examples import relight as table

        rig = table.study(69, 1)
        for view in (-84, 0, 66, *table.PROBES):
            with self.subTest(view=view):
                image = plot(table.prompt(view), seed=4, size=69)
                if view in table.PROBES:
                    expected = rig.probe(view)
                else:
                    self.assertEqual(image.scene["studio"]["light_angle"], view)
                    expected = rig.expose(view)
                np.testing.assert_array_equal(expected, image.pixels)

    def test_python_replay_quotes_the_prompt(self):
        from pydraw.figure.studio import recipe_code

        text = """studio portrait of a woman called "Ada", in her mother's jacket"""
        image = plot(text, seed=117, size=67)
        recipe = image.scene["studio"]["recipe"]
        module = ast.parse(recipe_code(recipe))
        call = module.body[1].value
        self.assertEqual(call.func.id, "plot")
        self.assertEqual(ast.literal_eval(call.args[0]), text)
        self.assertEqual(
            {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords},
            {k: v for k, v in recipe.items() if k != "text"},
        )

    def test_fair_skin_is_one_person(self):
        image = plot("studio portrait of a woman, fair skin and blue eyes", size=68, seed=17)
        self.assertIn("studio", image.scene)
        self.assertIsNone(compile_prompt("studio portrait of two women, fair skin and blue eyes"))
        self.assertIsNone(compile_prompt("studio portrait of a woman, fair skin and a man"))

    def test_daylight_and_monochrome_are_photographic(self):
        person = "studio headshot of a woman, short black hair, brown eyes"
        window = plot(person + ", soft window light from the right", seed=9, size=71)
        self.assertEqual(window.scene["studio"]["mode"], "daylight")
        self.assertEqual(window.scene["studio"]["light_side"], 1)
        bw = plot(person + ", tight crop, black and white", seed=9, size=71)
        pixels = np.asarray(bw.pixels)
        self.assertGreater(np.ptp(pixels), 90)
        np.testing.assert_array_equal(pixels[..., 0], pixels[..., 1])
        np.testing.assert_array_equal(pixels[..., 0], pixels[..., 2])
        self.assertEqual(bw.scene["studio"]["framing"], "tight")
        self.assertEqual(bw.to_png(), plot(**bw.scene["studio"]["recipe"]).to_png())
        # A floating hand always takes priority over an incompatible crop.
        palm = compile_prompt(person + ", tight crop, with a raised hand", 9)
        self.assertNotEqual(palm.framing, "tight")
        self.assertEqual(palm.digits, 5)


class IndependentControls(unittest.TestCase):
    def test_lighting_and_background_preserve_face_and_hair(self):
        text = "studio portrait of a woman with wavy brown hair and chestnut eyes"
        ref = compile_prompt(text, 4)
        self.assertEqual(ref.person.eye_color, "brown")
        for edit, expected in (
            ("a bright smile", "photo"),
            ("charcoal backdrop", "photo"),
            ("black and white", "noir"),
            ("daylight", "daylight"),
            ("light brown background", "photo"),
            ("deep teal backdrop", "photo"),
            ("charcoal portrait on a white background", "ink"),
        ):
            with self.subTest(edit=edit):
                other = compile_prompt(text + ", " + edit, 4)
                self.assertEqual(other.mode, expected)
                for attr in ("skin", "hair_col", "iris", "cloth", "E"):
                    np.testing.assert_array_equal(getattr(ref.head, attr), getattr(other.head, attr))
        self.assertEqual(compile_prompt(text + ", charcoal backdrop", 4).head.paper[0], "charcoal backdrop")

    def test_nearby_words_stay_with_their_noun(self):
        base = "studio portrait of a 34yo woman with blue eyes"
        reference = compile_prompt(base, 3)
        for edit in ("short lashes", "long eyelashes", "short philtrum", "heavy lids", "left eyebrow raised"):
            with self.subTest(edit=edit):
                other = compile_prompt(base + ", " + edit, 3)
                self.assertEqual(other.person.age, 34)
                self.assertEqual(other.person.build, reference.person.build)
                self.assertEqual(other.head.hair, reference.head.hair)
                np.testing.assert_array_equal(other.head.gaze, reference.head.gaze)
        p = compile_prompt("studio portrait of a woman with blonde hair, charcoal jacket", 4)
        self.assertEqual((p.mode, p.person.hair_color), ("photo", "blonde"))
        p = compile_prompt("studio portrait of a man in a black jacket, brown hair and a pair of glasses", 4)
        self.assertEqual((p.person.hair_color, p.person.cloth_color), ("brown", "black"))
        self.assertTrue(p.person.glasses)
        p = compile_prompt("studio head-shot of a woman with two dimples and a gap-toothed smile", 2)
        self.assertTrue(p.head.p["dimples"])
        self.assertTrue(p.head.action.tooth_gap)
        self.assertGreater(p.head.action.opening, 0)
        self.assertIsNone(compile_prompt("studio portrait of a 16yo female"))
        self.assertIsNone(compile_prompt("studio portrait of a woman and two girls in glasses"))

    def test_seed_cannot_erase_explicit_hair(self):
        text = "studio portrait of an elderly man with silver hair and a white beard"
        for seed in (0, 2, 8, 12, 18, 26, 40):
            p = compile_prompt(text, seed)
            self.assertNotEqual(p.head.hair, "none")
            self.assertEqual(p.person.hair_color, "silver")
            self.assertEqual(p.head.hair, compile_prompt(text.replace("silver", "black"), seed).head.hair)
        self.assertEqual(compile_prompt(text.replace("silver hair", "a bald head"), 40).head.hair, "none")
        for style in ("ponytail", "bun"):
            p = compile_prompt(f"studio portrait of a woman with a curly {style}", 6)
            self.assertEqual(p.head.hair, style)
            self.assertTrue(p.head.curls)

    def test_tooth_gap_belongs_to_the_arch(self):
        from pydraw.figure.studio import lips

        text = "studio portrait of a 31 year old man, facing {} degrees left, {}"
        x = np.linspace(-0.065, 0.065, 101)
        origins = []
        for angle in (0, 18, 51):
            a = compile_prompt(text.format(angle, "grin"), 11).head.action
            b = compile_prompt(text.format(angle, "gap-toothed grin"), 11).head.action
            self.assertEqual(a.dental_midline, b.dental_midline)
            self.assertEqual(a.opening, b.opening)
            origins.append(b.dental_midline)
            depth = lips.dentition(a, x)[0] - lips.dentition(b, x)[0]
            self.assertGreater(depth.max(), 0.02)
            self.assertTrue(np.all(depth[np.abs(x - b.dental_midline) > 0.007] == 0))
        self.assertEqual(len(set(origins)), 1)

    def test_cheek_sits_below_orbit_in_three_quarter_views(self):
        for age in (27, 46, 64):
            for sex in ("woman", "man"):
                with self.subTest(age=age, sex=sex):
                    p = compile_prompt(f"studio portrait of a {age} year old {sex} with a broad grin", 11)
                    h = p.head
                    # The cheek pad is allowed to project a few millimetres.
                    x = h.E[1][0]
                    z = h.relief(np.array([x, x, x]), np.array([0.046, -0.044, -0.075]))
                    self.assertLess(max(z[1:]) - z[0], 0.022)

    def test_closed_eyes_on_the_surface(self):
        base = "studio portrait of a woman with a curly bob, facing 7 degrees left, "
        views = [
            compile_prompt(base + cue, 4) for cue in ("eyes wide open", "neutral", "squinting", "eyes closed")
        ]
        counts = [int((view.expose(106)["mat"] == 1).sum()) for view in views]
        self.assertTrue(all(a > b for a, b in zip(counts, counts[1:])), counts)
        self.assertEqual(counts[-1], 0)
        for view in views:
            np.testing.assert_array_equal(view.head.R, views[0].head.R)
            self.assertEqual(view.head.p, views[0].head.p)
        n = compile_prompt(base + "laughing with eyes open", 4).head.action
        self.assertEqual(n.closure, 0)
        self.assertEqual(n.emotion, "joy")

    def test_mouth_directions_keep_the_underlying_expression(self):
        text = "studio portrait of a woman with a slight smile, "
        plans = [
            compile_prompt(text + w, 12)
            for w in (
                "mouth closed",
                "lips slightly parted",
                "parted lips",
                "showing her teeth",
                "mouth open",
            )
        ]
        gaps = [p.head.action.opening for p in plans]
        self.assertEqual(gaps[0], 0)
        self.assertTrue(all(a < b for a, b in zip(gaps, gaps[1:])), gaps)
        for plan in plans:
            self.assertEqual(plan.head.action.emotion, "joy")
            self.assertEqual(plan.head.p, plans[0].head.p)
        waiting = compile_prompt(text + "lips parted, turned slightly left", 12)
        self.assertEqual(gaps[2], waiting.head.action.opening)
        self.assertTrue((plans[3].expose(135)["mat"] == 4).any())
        self.assertFalse((plans[0].expose(135)["mat"] == 4).any())
        self.assertEqual(compile_prompt(text + "grinning without showing teeth", 12).head.action.opening, 0)

    def test_camera_position_is_independent_of_pose(self):
        text = "studio portrait of a man with short hair, facing 18 degrees left"
        positions = []
        for suffix in (", on the left third", "", ", on the right third"):
            p = compile_prompt(text + suffix, 11)
            self.assertEqual(p.pose.yaw, -18)
            g = p.expose(82)
            positions.append(np.nonzero(g["mat"] == 1)[1].mean())
        self.assertTrue(all(b - a > 9 for a, b in zip(positions, positions[1:])), positions)

    def test_print_is_composed_of_real_source_glyphs(self):
        from pydraw.figure.studio import typeprint
        from PIL import Image

        text = "studio portrait of a man with glasses, drawn in Python source code"
        out = plot(text, seed=7, size=200)
        self.assertTrue(out.scene["studio"]["source_code"])
        plan = compile_prompt(text, 7)
        plate, labels, functions, offsets = typeprint.plate(plan, 96)
        np.testing.assert_array_equal(out.pixels, plate.resize((200, 200), Image.Resampling.LANCZOS))
        self.assertEqual(functions["Glasses"]["name"], "Frames.sdf")
        self.assertIn(list(functions).index("Glasses"), labels)
        self.assertNotIn(list(functions).index("Drop"), labels)
        self.assertEqual(offsets.shape, labels.shape)
        self.assertNotEqual(out.to_png(), plot(text.split(",")[0], seed=7, size=200).to_png())

    def test_three_angles_shoulders_gaze_and_light(self):
        text = (
            "studio close-up portrait of a 53 year old woman, facing 32 degrees to the left, "
            "chin down 5°, head tilted 3 degrees right, shoulders turned 20 degrees right, "
            "looking at the camera, softbox 42° from the left"
        )
        img = plot(text, size=82)
        m = img.scene["studio"]
        self.assertEqual((m["age"], m["yaw"], m["pitch"], m["roll"], m["torso_yaw"]), (53, -32, -5, 3, 20))
        self.assertEqual(m["light_angle"], -42)
        a = compile_prompt(text)
        b = compile_prompt(text.replace("looking at the camera", "eyes to the left"))
        self.assertGreater(a.head.gaze[0], b.head.gaze[0])
        np.testing.assert_array_equal(a.head.R, b.head.R)

    def test_sides_follow_the_subject(self):
        text = "studio portrait of a woman with a crooked smile, dimples, a cleft chin, "
        edit = "left eyebrow raised, beauty mark below her right eye"
        a = compile_prompt(text + edit, 4)
        b = compile_prompt(text + edit + ", facing left", 4)
        self.assertEqual(a.head.p["beauty_mark"], (-1, "eye"))
        self.assertTrue(a.head.p["dimples"] and a.head.p["cleft"])
        self.assertEqual(a.head.action.raised_brow, 1)
        self.assertNotEqual(a.head.action.crooked, 0)
        self.assertEqual(a.head.p, b.head.p)
        bare = compile_prompt("studio portrait of a woman with no dimples, no mole and no freckles", 4).head
        self.assertIsNone(bare.p["beauty_mark"])
        self.assertFalse(bare.p["dimples"])
        self.assertEqual(bare.p["freckles"], 0)
        np.testing.assert_array_equal(bare.iris, a.head.iris)
        np.testing.assert_array_equal(bare.skin, a.head.skin)

    def test_local_features_change_pixels_without_switching_identity(self):
        words = "studio headshot of a 28 year old man, dark hair, facing the camera, "
        reference = compile_prompt(words + "neutral", 8)
        base = plot(words + "neutral", seed=8, size=89).to_png()
        for edit in (
            "cleft chin",
            "right eyebrow raised",
            "crooked smile",
            "dimples",
            "beauty mark on the left cheek",
            "rounded nose",
            "flat nose",
        ):
            with self.subTest(edit=edit):
                other = compile_prompt(words + edit, 8)
                for attr in ("skin", "hair_col", "iris", "cloth", "R"):
                    np.testing.assert_array_equal(getattr(reference.head, attr), getattr(other.head, attr))
                self.assertEqual(other.head.hair, reference.head.hair)
                self.assertTrue(base != plot(words + edit, seed=8, size=89).to_png(), msg=edit)

    def test_nostrils_are_hollow_with_a_solid_septum(self):
        # Along a row inside the base of the nose, not just a pigment test.
        for kind in ("narrow", "broad", "button", "prominent", "upturned", "downturned"):
            with self.subTest(kind=kind):
                head = compile_prompt(f"studio portrait of a woman with a {kind} nose", 3).head
                base, tip, apex, wing = nose.dimensions(head.p)
                xs = np.array([-nose.NOSTRIL_X, 0, nose.NOSTRIL_X]) * head.p["nose_w"]
                ys = np.full_like(xs, base - 0.032 + 0.005 * head.p["nose_turn"])
                zs = np.full_like(xs, wing + 0.020)
                distance = head.skin_head(xs, ys, zs)
                self.assertGreater(min(distance[0], distance[2]), 0.002)
                self.assertLess(distance[1], -0.001)

    def test_wording_is_local_to_the_beard(self):
        for phrase in ("grey turtleneck", "blond hair", "blue eyes", "brown suit", "silver glasses"):
            with self.subTest(phrase=phrase):
                text = f"studio portrait of a man with {phrase}, stubble"
                person = compile_prompt(text, 3).person
                self.assertIsNone(person.beard_color)
                self.assertEqual(
                    compile_prompt(text.replace("stubble", "white stubble"), 3).person.beard_color, "white"
                )

    def test_ear_size_and_chin_length_are_local_traits(self):
        base = "studio portrait of a woman with dark curls, "
        a = compile_prompt(base + "large ears and a short chin", 5).head
        b = compile_prompt(base + "small ears and a long chin", 5).head
        self.assertGreater(a.p["ear_size"], b.p["ear_size"])
        self.assertLess(a.p["chin_length"], b.p["chin_length"])
        self.assertEqual(a.hair, b.hair)
        self.assertEqual(a.mouth(np.array([0.0]), 0.0)[1], b.mouth(np.array([0.0]), 0.0)[1])
        self.assertGreater(b.jaw_height(0, -0.45), a.jaw_height(0, -0.45))

    def test_rings_follow_the_lobes_without_recolouring_the_sitter(self):
        base = "studio close-up portrait of a woman with a bun, facing 25 degrees left, head tilted 11 degrees left"
        bare = compile_prompt(base, 23)
        for words, shape, metal, sides in [
            ("two large gold hoops", "hoop", "gold", 2),
            ("a pair of pearl studs", "stud", "pearl", 2),
            ("a silver teardrop earring in her left ear", "drop", "silver", 1),
        ]:
            with self.subTest(words=words):
                p = compile_prompt(base + ", " + words, 23)
                ornament = p.head.earrings
                self.assertEqual(
                    (ornament.shape, ornament.finish, len(ornament.anchors)), (shape, metal, sides)
                )
                self.assertEqual(p.head.p, bare.head.p)
                np.testing.assert_array_equal(p.head.hair_col, bare.head.hair_col)
                np.testing.assert_array_equal(p.head.R, bare.head.R)
                for anchor, _ in ornament.anchors:
                    x, y, z = p.head.to_local(*anchor)
                    self.assertLess(abs(p.head.skin_head(x, y, z)), 0.018)
                g = p.expose(119)
                self.assertGreater(np.count_nonzero(g["mat"] == 7), 2)
        self.assertIsNone(compile_prompt(base + ", no earrings", 23).head.earrings)
        self.assertEqual(
            compile_prompt(base + ", two gold hoops", 23).metadata(99, 1)["earrings"], "gold hoop"
        )
        self.assertIsNone(compile_prompt("studio portrait of two women in pearl earrings", 5))

    def test_packed_png_replays_and_respects_pixel_edits(self):
        from pydraw.canvas import Image, NPCANVAS

        image = plot("studio portrait of a woman", size=59, seed=8)
        first = image.to_png()
        if NPCANVAS:
            self.assertNotIn("pixels", vars(image))
        self.assertIsInstance(image.pixels[0][0], tuple)
        self.assertEqual(first, image.to_png())
        old = Image(image.pixels, {}, [])
        self.assertEqual(first, old.to_png())
        image.pixels[0][0] = (255, 17, 188)
        self.assertNotEqual(first, image.to_png())
        image.pixels = old.pixels
        self.assertEqual(first, image.to_png())

    def test_count_features_separately_from_people(self):
        for features, sides, color in (
            ("two copper braids", (-1, 1), "copper"),
            ("a pair of silver plaits", (-1, 1), "silver"),
            ("two braided pigtails", (-1, 1), None),
            ("a brown braid over her left shoulder", (1,), "brown"),
            ("a black plait over her right shoulder", (-1,), "black"),
            ("a pixie cut without braids", (), None),
        ):
            with self.subTest(features=features):
                plan = compile_prompt("studio portrait of a woman with " + features, 4)
                self.assertEqual(plan.head.p["plaits"], sides)
                self.assertEqual(plan.head.hair, "braids" if sides else "short")
                if color:
                    self.assertEqual(plan.head.hair_color, color)
                if sides:
                    self.assertEqual(len(plan.head.locks), len(sides) * 3)
        for group in (
            "two women with black braids",
            "a woman with braids and her daughter",
            "two men with glasses",
        ):
            self.assertIsNone(compile_prompt("studio portrait of " + group, 4))

    def test_braid_moves_across_shoulders_in_the_prompt(self):
        renders = []
        for side in ("right", "left"):
            text = "studio portrait of a woman, straight on, a single braid over her " + side + " shoulder"
            image = plot(text, seed=8, size=110)
            self.assertEqual(image.scene["studio"]["braids"], 1)
            renders.append(np.asarray(image.pixels))
        # A braid moves in front of the shirt, below the face.
        changes = np.any(renders[0][-21:] != renders[1][-21:], axis=-1)
        self.assertGreater(changes[:, :48].sum(), 50)
        self.assertGreater(changes[:, 62:].sum(), 50)

    def test_compact_ages_and_hyphenated_traits(self):
        for words, age in [
            ("a thirty-five-year-old man", 35),
            ("a man in his mid-40s", 45),
            ("a man in his late 60s", 68),
            ("a woman, 25, in a suit", 25),
            ("a 37yo doctor", 37),
            ("a model aged 48", 48),
        ]:
            with self.subTest(words=words):
                self.assertEqual(compile_prompt("studio portrait of " + words, 4).person.age, age)
        a = compile_prompt("studio head-shot of a curly-haired woman with blue eyes", 6)
        self.assertTrue(a.head.curls)
        self.assertEqual(a.head.eye_color, "blue")
        self.assertIsNone(compile_prompt("studio portrait of a twelve-year-old girl", 6))

    def test_cuffs_cover_the_lower_arm(self):
        for gesture in ("raising a hand", "cupped palm"):
            p = compile_prompt("studio portrait of a man, black turtleneck, " + gesture, 4)
            frame = p.expose(105)
            materials = frame["mat"][-6:][frame["hand"][-6:]]
            self.assertGreater(len(materials), 50)
            self.assertTrue(np.all(materials == 3))

    def test_lid_relief_reaches_the_outer_surface(self):
        from pydraw.figure.studio.model import Head

        head = Head()
        x = np.full(3, head.E[1][0])
        y = head.E[1][1] + np.array([-0.020, 0, 0.015])
        z = head.relief(x, y)
        np.testing.assert_allclose(head.skin_head(x, y, z), 0, atol=0.001)


if __name__ == "__main__":
    unittest.main()

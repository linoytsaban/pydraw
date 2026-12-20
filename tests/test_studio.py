"""Small end-to-end checks, no network or model dependencies."""

import os
import unittest
from unittest.mock import patch
import numpy as np
from pydraw import plot
from pydraw.figure.studio import subject
from pydraw.figure.layout import Person, Pose


class StudioTests(unittest.TestCase):
    def render(self, text, active=True):
        with patch.dict(os.environ, PYDRAW_EXP="studio=" + str(int(active))):
            return plot(text, size=65, seed=5)

    def test_fallback(self):
        for text in (
            "a fox in the snow",
            "portrait of a dog",
            "portrait of a man and a woman",
            "portrait of a child in glasses",
            "portrait of a child",
            "waist-up portrait of a woman",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.render(text).to_png(), self.render(text, False).to_png())

    def test_modes(self):
        for style, mode in [
            ("", "photo"),
            ("pen and ink", "ink"),
            ("anime", "cel"),
            ("oil painting", "paint"),
            ("pixel art", "pixel"),
            ("window blinds", "window"),
            ("rainy neon night", "neon"),
            ("dappled sunlight at golden hour", "golden"),
        ]:
            with self.subTest(mode=mode):
                img = self.render("portrait of a woman with long hair " + style)
                self.assertIn("studio: " + mode, img.trace[-1])
                self.assertEqual(np.shape(img.pixels), (65, 65, 3))
                self.assertGreater(np.ptp(img.pixels), 30)

    def test_quality_setting_and_metadata(self):
        text = "close-up portrait of a 38-year-old woman in a sunlit garden"
        image = plot(text, size=63, seed=41, style="studio-hq")
        self.assertEqual(np.shape(image.pixels), (63, 63, 3))
        meta = image.scene["studio"]
        self.assertEqual((meta["seed"], meta["age"], meta["samples"]), (41, 38, 4))
        self.assertEqual((meta["framing"], meta["mode"]), ("closeup", "golden"))
        self.assertIn("studio: 4 camera samples per pixel", image.trace)

    def test_one_exposure_many_media(self):
        from pydraw.figure.studio import capture, develop, camera_for
        from pydraw.figure.studio.model import Head

        h = Head(hair="bob", seed=27)
        g = capture(h, 71, *camera_for(h, "portrait"))
        photos = {k: v.copy() for k, v in g.items() if isinstance(v, np.ndarray)}
        results = set()
        for mode in ("photo", "neon", "ink", "golden", "cel", "window", "pixel", "paint", "editorial"):
            image = develop(g, mode, raining=True)
            self.assertEqual(image.size, (71, 71))
            self.assertEqual(image.mode, "RGB")
            results.add(image.tobytes())
        self.assertEqual(len(results), 9)
        for k, expected in photos.items():
            np.testing.assert_array_equal(g[k], expected, err_msg=k)
        with self.assertRaisesRegex(ValueError, "medium"):
            develop(g, "invalid")
        with self.assertRaisesRegex(ValueError, "samples"):
            capture(h, 71, *camera_for(h, "portrait"), samples=3)

    def test_repeatable(self):
        text = "portrait of a smiling man with short hair"
        img = self.render(text)
        self.assertIn("smile 1.0", img.trace[-1])
        self.assertEqual(img.to_png(), self.render(text).to_png())
        self.assertNotEqual(img.to_png(), self.render(text, False).to_png())

    def test_expression_moves_geometry(self):
        neutral, happy = [subject(Person(expression=e), Pose(), 7, "") for e in ("neutral", "smile")]
        self.assertLess(happy.mouth(0.10, -0.25)[1], neutral.mouth(0.10, -0.25)[1])
        self.assertGreater(happy.lids(0)[1], neutral.lids(0)[1])

    def test_waves_change_silhouette(self):
        from pydraw.figure.studio.model import Head, render

        def mask(wavy):
            head = Head(seed=4, hair="long", wavy=wavy)
            return render(head, 96, 96, gbuf=True)["mat"] == 2

        self.assertGreater(np.count_nonzero(mask(False) != mask(True)), 20)
        image = self.render("portrait of a woman with long wavy hair")
        self.assertIn("studio: wavy guide locks", image.trace)

    def test_bald_has_no_fibres(self):
        from pydraw.figure.studio import fibres, model

        head = model.Head(hair="none")
        g = model.render(head, 64, 64, gbuf=True)
        before = g["color"].copy()
        fibres.groom(g, head)
        self.assertNotIn("fringe", g)
        np.testing.assert_array_equal(g["color"], before)


class FacialAnatomyTests(unittest.TestCase):
    """Check geometric relationships rather than platform-specific PNG bytes."""

    def head(self, text, seed=10):
        p = Person.from_text(text, seed, stable=True)
        return subject(p, Pose.from_text(text, seed, stable=True), seed, text)

    def test_expression_words_keep_same_identity(self):
        t = "portrait of a woman with dark brown wavy hair, "
        a = self.head(t + "neutral")
        for word in ("smiling", "laughing", "sad", "angry", "surprised", "pen and ink"):
            with self.subTest(word=word):
                b = self.head(t + word)
                for key in ("skin", "hair_col", "iris", "cloth"):
                    np.testing.assert_array_equal(getattr(a, key), getattr(b, key))
                for key in ("age", "nose_w", "eye_sep", "chin", "face_len", "face_w", "jaw_w"):
                    self.assertEqual(a.p[key], b.p[key])
                self.assertEqual(a.yaw, b.yaw)
                self.assertEqual(a.hair, b.hair)
        self.assertNotEqual(self.head(t + "neutral", seed=21).p["nose_w"], a.p["nose_w"])

    def test_number_before_year_old_wins(self):
        self.assertEqual(Person.from_text("a 30-year-old man", stable=True).age, 30)
        self.assertEqual(Person.from_text("a 78 year old woman", stable=True).age, 78)
        with patch.dict(os.environ, PYDRAW_EXP="studio=1"):
            out = plot("portrait of a 12-year-old person", size=64)
            self.assertFalse(any(s.startswith("studio:") for s in out.trace))

    def test_adult_age_is_not_mistaken_for_a_crowd(self):
        from pydraw.figure.studio.grammar import framing_for
        from pydraw.understanding import parse

        for phrase in (
            "an 18-year-old man",
            "a 19 year old woman",
            "a 20 year old person",
            "a female founder",
        ):
            prompt = "portrait of " + phrase
            self.assertEqual(framing_for(prompt, parse(prompt, [])), ("portrait", False))
        for phrase in ("two 20 year old women", "Elizabeth Holmes and a friend", "a man with his colleague"):
            prompt = "portrait of " + phrase
            self.assertIsNone(framing_for(prompt, parse(prompt, []))[0])
        image = plot("portrait of a 20-year-old woman", style="studio", size=60)
        self.assertEqual(image.scene["studio"]["age"], 20.0)

    def test_gaze_and_vertical_pose(self):
        for word, sign in (("up", 1), ("down", -1)):
            h = self.head("portrait of a woman looking " + word)
            self.assertGreater(sign * h.R[1, 2], 0.0)
            self.assertGreater(sign * h.gaze[1], 0.0)
        for word, sign in (("left", -1), ("right", 1)):
            h = self.head("front portrait of a woman looking " + word)
            self.assertGreater(sign * h.gaze[0], 0.0)

    def test_expression_ladder(self):
        a, b, c, d = [self.head(t).action for t in ("not smiling", "slight smile", "grin", "laughing")]
        self.assertEqual(a.emotion, "neutral")
        self.assertLess(a.corner, b.corner)
        self.assertLess(b.corner, c.corner)
        self.assertEqual(b.opening, 0.0)
        self.assertGreater(c.opening, 0.0)
        self.assertGreater(d.drop, c.drop)
        self.assertEqual(c.teeth, "upper")
        self.assertGreater(d.closure, 0.0)

    def test_mouth_intersection_stops_at_corner(self):
        from pydraw.figure.studio import lips

        for word in ("laughing", "shouting", "surprised", "worried"):
            h = self.head(word)
            x = np.linspace(-0.32, 0.32, 241)
            # Evaluate the cut on the seam, including the cheeks on both sides.
            u, seam, _ = h.mouth(x, 0.0)
            y = -seam
            top, base = lips.borders(h.action, u, 0.0 * x)
            d = lips.carve(h.action, x, y, np.full_like(x, 0.415), np.zeros_like(x), top, base)
            self.assertGreater(d[120], 0)
            np.testing.assert_array_equal(d[u > 1.05], 0.0)

    def test_buffers_across_turns(self):
        from pydraw.figure.studio import model

        for yaw in (-31, 0, 31):
            with self.subTest(yaw=yaw):
                head = subject(Person(hair_style="bald"), Pose(yaw), 4, "laughing")
                g = model.render(head, 126, 126, gbuf=True, cam=(0.0, 0.0, 4.6), fov=0.118)
                for name in ("normal", "depth", "color", "albedo"):
                    self.assertTrue(np.isfinite(g[name]).all())
                x, y, z = g["local"].transpose(2, 0, 1)
                aperture = g["mat"] == 4
                self.assertGreater(aperture.sum(), 20)
                self.assertTrue((np.abs(x[aperture]) <= head.action.half_width).all())

    def test_diffusion_preserves_constant_light(self):
        from pydraw.figure.studio.skin import scatter

        yy, xx = np.indices((52, 66))
        idx = np.flatnonzero((yy - 26) ** 2 + (xx - 27) ** 2 < 430)
        light = np.full(idx.size, 0.67, np.float32)
        out = scatter(light, light + 4, idx, xx.shape, 355.0)
        np.testing.assert_allclose(out, 0.67, atol=1.0e-5)

    def test_cached_trace_close_to_direct(self):
        from pydraw.figure.studio import model

        head = self.head("portrait of a smiling woman with long wavy hair")
        args = dict(W=112, H=112, gbuf=True, cam=(0.0, -0.05, 4.6), fov=0.146)
        direct = model.render(head, accelerate=False, **args)
        cached = model.render(head, accelerate=True, **args)
        self.assertIsNone(head.grid)
        self.assertIsNone(head.relief_grid)
        self.assertLess(np.mean(direct["mat"] != cached["mat"]), 0.003)
        self.assertLess(np.mean(np.abs(direct["color"] - cached["color"])), 0.007)


class PortraitControls(unittest.TestCase):
    """The named studio style must be usable without process-wide switches."""

    def test_style_flag_and_fallback(self):
        text = "close-up portrait of a woman with short hair"
        with patch.dict(os.environ, PYDRAW_EXP="studio=0"):
            one = plot(text, size=82, seed=8, style="studio")
            unsupported = "portrait of two people"
            self.assertEqual(
                plot(unsupported, size=80, style="studio").to_png(), plot(unsupported, size=80).to_png()
            )
            self.assertEqual(os.environ["PYDRAW_EXP"], "studio=0")
        with patch.dict(os.environ, PYDRAW_EXP="studio=1"):
            self.assertEqual(one.to_png(), plot(text, size=82, seed=8).to_png())
        self.assertIn("studio: photo", one.trace[-1])

    def test_input_is_only_code(self):
        with (
            patch("PIL.Image.open", side_effect=AssertionError("image read")),
            patch("numpy.load", side_effect=AssertionError("array read")),
        ):
            im = plot(
                "portrait of a woman with curly hair in a rainy neon city", size=68, seed=7, style="studio"
            )
        self.assertIn("studio: neon", im.trace[-1])

    def test_modifiers_apply_to_their_nouns(self):
        base = "portrait of a woman, "
        first = Person.from_text(base, 4, stable=True)
        for term in ("thin lips", "short nose", "heavy brows", "long face", "large eyes", "plump lips"):
            with self.subTest(term=term):
                p = Person.from_text(base + term, 4, stable=True)
                self.assertEqual((p.build, p.hair_style, p.skin), (first.build, first.hair_style, first.skin))
        p = Person.from_text("man with short hair and a long beard", stable=True)
        self.assertEqual(p.hair_style, "short")
        img = plot("bust portrait of a man with a narrow face", size=62, style="studio")
        self.assertIn("photo, bust", img.trace[-1])

    def test_gaze_does_not_override_a_turn(self):
        s = "portrait of a woman facing left"
        p = Pose.from_text(s, 7, stable=True)
        q = Pose.from_text(s + " looking at the camera", 7, stable=True)
        self.assertLess(q.yaw, -20.0)
        self.assertEqual(p.yaw, q.yaw)
        actor = Person()
        glance = subject(actor, p, 7, s + " making eye contact")
        self.assertGreater(glance.gaze[0], subject(actor, p, 7, s).gaze[0])

    def test_hair_shapes_and_clothes(self):
        for words, hair, garment in [
            ("a bob and a white shirt", "bob", "crew"),
            ("a bun and a black turtleneck", "bun", "roll"),
            ("curly hair and a sweater", "curly", "knit"),
            ("a ponytail and a jacket", "ponytail", "jacket"),
            ("a buzz cut and a suit", "buzz", "jacket"),
        ]:
            with self.subTest(style=words):
                text = "portrait of a woman with " + words
                p = Person.from_text(text, 3, stable=True)
                head = subject(p, Pose(), 3, text)
                self.assertEqual((head.hair, head.garment), (hair, garment))
                if garment == "roll":
                    self.assertEqual(p.cloth_color, "black")

    def test_age_changes_anatomy_independent_of_color(self):
        def actor(age):
            return subject(Person(age=age, hair_style="bald"), Pose(), 2, "neutral")

        young, older = actor(23), actor(75)
        self.assertGreater(older.p["nose_len"], young.p["nose_len"])
        self.assertLess(older.lids(0.01)[0], young.lids(0.01)[0])
        self.assertGreater(older.jaw_height(0.18, -0.40), young.jaw_height(0.18, -0.40))
        self.assertEqual(young.p["eye_sep"], older.p["eye_sep"])


class SurfaceTests(unittest.TestCase):
    def test_face_proportions(self):
        from pydraw.figure.studio.model import Head

        h = Head(hair="none")
        eye_gap = 2 * (h.E[1][0] - h.er)
        self.assertAlmostEqual(eye_gap / (2 * h.er), 1, delta=0.10)
        self.assertAlmostEqual(2 * h.action.half_width, 0.22, delta=0.01)
        # The plane through the upper lip sits between the tip and chin.
        x = np.zeros(3)
        tip, lip, chin = h.relief(x, np.array([-0.133, -0.238, -0.369]))
        self.assertGreater(tip, lip)
        self.assertGreater(lip, chin)
        self.assertLess(lip, tip + (chin - tip) * (0.105 / 0.236))

    def test_sdf_points_and_rays_agree(self):
        from pydraw.figure.studio.model import Head

        h = Head(hair="short", yaw=0, pitch=0, roll=0)
        x = np.array([0.0, 0.31, 0.36, 0.4])
        direct = np.array([h.sdf(v, -0.02, -0.04) for v in x])
        np.testing.assert_allclose(direct, h.sdf(x, -0.02, -0.04), atol=1.0e-6)
        self.assertTrue(direct[0] < 0 < direct[-1])

    def test_sdf_accepts_a_grid_a_line_and_a_single_point(self):
        from pydraw.figure.studio.model import Head

        h = Head(hair="long", glasses="round glasses")
        x = np.array([0.0, 0.053, 0.121, 0.18])[:, None]
        y = np.array([-0.21, -0.021, 0.05, 0.18, 0.274])
        for field in (h.sdf, h.skin_head):
            scalar = [[field(a, b, 0.325) for b in y] for a in x[:, 0]]
            np.testing.assert_allclose(field(x, y, 0.325), scalar, atol=1.0e-6)
            np.testing.assert_allclose(field(x, y[0], 0.325)[:, 0], np.asarray(scalar)[:, 0], atol=1.0e-6)
        self.assertEqual(h.to_world(x, y, 0.325).shape, (4, 5, 3))

    def test_nose_wings_and_pinna(self):
        from pydraw.figure.studio.model import Head
        from pydraw.figure.studio.nose import landmarks

        h = Head(hair="none", yaw=0, roll=0, pitch=0)
        _, tip, _ = landmarks(h.p, 0.0)
        x = np.array([0, 0.035, 0.050, 0.073])
        widths = h.relief(x, np.full_like(x, tip - 0.023))
        self.assertGreater(widths[0], widths[1])
        self.assertGreater(widths[2], widths[3])
        # The edge of the pinna is visible past the skull on both sides.
        x = np.array([-0.36, 0.36])
        d = h.skin_head(x, np.full_like(x, 0.024), np.full_like(x, -0.09))
        self.assertTrue((d < 0).all())
        self.assertAlmostEqual(d[0], d[1], places=6)

    def test_pose_transform_roundtrip(self):
        from pydraw.figure.studio.strands import Camera

        for yaw in (-72.0, -30.0, 0.0, 44.0, 72.0):
            h = subject(Person(age=62), Pose(yaw, 6, -4), 4, "laughing")
            coords = np.array([[-0.228, 0.15, 0.25], [0.17, -0.127, 0.21], [0.08, -0.328, 0.30]], np.float32)
            pts = h.to_world(*coords.T)
            np.testing.assert_allclose(np.stack(h.to_local(*pts.T), axis=1), coords, atol=1.0e-6)
            camera = Camera((0.0, -0.1, 4.6), 0.171, 400, 520)
            x, y, depth = camera.project(h, coords).T
            rays = np.stack([x - 200.0, 260.0 - y, np.full_like(x, -camera.focal)], axis=1)
            reprojection = camera.origin + rays * depth[:, None] / np.linalg.norm(rays, axis=1, keepdims=True)
            np.testing.assert_allclose(reprojection, pts, atol=1.0e-6)
            for anchor in h.mastoids:
                self.assertLess(np.hypot(anchor[0], anchor[2]), 0.175)

    def test_head_supersampling_returns_requested_size(self):
        from pydraw.figure.studio.model import Head, render

        im = render(Head(hair="none"), 68, 74, ss=2, aperture=0.038)
        self.assertEqual(im.size, (68, 74))
        self.assertEqual(im.mode, "RGB")

    def test_eyewear_rests_in_front_of_eyes(self):
        from pydraw.figure.studio import model

        def glasses(text):
            h = subject(Person(glasses=True, hair_style="bald"), Pose(20), 14, text)
            return model.render(h, 144, 144, gbuf=True, cam=(0.0, 0.0, 4.6), fov=0.139)

        clear, dark = glasses("glasses"), glasses("sunglasses")
        frame = clear["mat"] == 5
        lens = clear["lens"]
        self.assertFalse((lens & frame).any())
        self.assertGreater(frame.sum(), 24)
        self.assertGreater((lens & (clear["mat"] == 1)).sum(), 20)
        np.testing.assert_array_equal(clear["mat"], dark["mat"])
        self.assertGreater(clear["color"][lens].mean(), dark["color"][lens].mean())

    def test_upper_lip_hair_survives_the_smile(self):
        from pydraw.figure.studio import beard

        text = "portrait of a grinning elderly man with a white beard"
        h = subject(Person.from_text(text, 7, stable=True), Pose(0), 7, text)
        # A long nose and smiling lips squeeze the philtrum. Check the
        # thickness of each half, including both ends of the moustache.
        h.p["nose_len"] = 1.105
        y, u = np.mgrid[-0.305:-0.13:0.001, -0.9:0.91:0.15]
        up, _ = beard.contours(h, u * h.action.half_width, y, np.full_like(y, 0.35))
        self.assertTrue(np.all((up < 0).sum(axis=0) >= 15))

    def test_beard_leaves_the_mouth_open(self):
        from pydraw.figure.studio import model

        p = Person(age=48, sex=1.0, hair_style="bald", beard="full")
        h = subject(p, Pose(-24), 12, "man with a beard, laughing")
        g = model.render(h, 137, 137, gbuf=True, cam=(0.0, 0.0, 4.6), fov=0.14)
        self.assertGreater(g["beard"].sum(), 60)
        self.assertGreater((g["mat"] == 4).sum(), 30)
        self.assertFalse(((g["mat"] == 4) & g["beard"]).any())

    def test_noise_has_no_overflow_warning_for_scalar_seed(self):
        from pydraw.figure.studio.field import vnoise

        x = np.linspace(-22, 32, 97)
        with np.errstate(over="raise"):
            a = vnoise(x, 142.0, 365)
            b = vnoise(x, np.full_like(x, 142.0), np.full_like(x, 365))
        np.testing.assert_array_equal(a, b)


class GestureTests(unittest.TestCase):
    def test_upraised_hand_really_has_four_separate_fingers_plus_thumb(self):
        from scipy.ndimage import label
        from pydraw.figure.studio import gesture, capture
        from pydraw.figure.studio.model import Head

        h = Head(yaw=0, hair="none")
        n = 156
        base = capture(h, n, -0.06, 0.181, cam_x=-0.241)
        for digits in (5, 7):
            with self.subTest(digits=digits):
                g = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in base.items()}
                gesture.raised(g, h, digits=digits)
                # All the long fingertips cross this row. The thumb does not.
                mask = g["hand"]
                self.assertEqual(label(mask[int(0.395 * n)])[1], digits - 1)
                self.assertTrue(mask[int(0.59 * n), int(0.452 * n)])
                self.assertEqual(label(mask)[1], 1)
                self.assertTrue(np.all(g["hit"][mask]))
                np.testing.assert_allclose(np.linalg.norm(g["normal"][mask], axis=1), 1.0, atol=0.001)
                np.testing.assert_array_equal(g["depth"][~mask], base["depth"][~mask])
                self.assertTrue(np.isfinite(g["color"][mask]).all())
        with self.assertRaises(ValueError):
            gesture.raised(base, h, digits=4)
        gesture.raised(base, h, lift=0)
        self.assertFalse(base["hand"].any())

    def test_hand_and_face_counts_are_independent(self):
        from pydraw import prepare
        from pydraw.figure.studio.grammar import framing_for, hand_pose

        for text, expected in (
            ("raising a hand", 5),
            ("hand raised", 5),
            ("holding up 5 fingers", 5),
            ("a seven-fingered hand", 7),
            ("high five", 5),
            ("holding up seven fingers", 7),
            ("no raised hand", 0),
            ("five o'clock shadow", 0),
        ):
            self.assertEqual(hand_pose(text), expected)
        for text in (
            "two women holding up five fingers",
            "Elizabeth Holmes and a man",
            "a man in black and a man in red",
            "two men waving",
            "a man with red hair and a man with blue hair",
        ):
            t = "portrait of " + text
            scene = prepare(t, 3, 1, [])[0]
            self.assertIsNone(framing_for(t, scene)[0], t)
        image = plot("portrait of a man holding up five fingers", style="studio", size=82)
        self.assertEqual(image.scene["studio"]["fingers"], 5)
        self.assertIn("studio: raised hand with 5 fingers", image.trace)

    def test_palm_up(self):
        from pydraw.figure.studio import capture, presenting
        from pydraw.figure.studio.model import Head
        from scipy.ndimage import label

        h = Head(hair="none", yaw=0)
        g = capture(h, 122, -0.093, 0.185, cam_x=-0.288)
        presenting.up(g, h)
        self.assertEqual(label(g["hand"])[1], 1)
        self.assertTrue(g["hand"][88, 30])
        self.assertFalse(g["hand"][:60].any())
        self.assertTrue(np.isfinite(g["normal"]).all())

    def test_local_color_and_negation(self):
        from pydraw.figure.studio.lips import COLORS

        def build(text):
            person = Person.from_text(text, 3, stable=True)
            return subject(person, Pose(), 3, text)

        first = build("portrait of a woman with red lipstick, blonde hair and blue eyes")
        second = build("portrait of a woman with blonde hair and blue eyes without glasses")
        np.testing.assert_array_equal(first.hair_col, second.hair_col)
        np.testing.assert_allclose(first.lipstick, np.asarray(COLORS["red"]) ** 2.2, rtol=1e-6)
        self.assertIsNone(second.lipstick)
        self.assertIsNone(second.frames)
        self.assertIsNone(build("portrait of a woman without red lipstick").lipstick)
        self.assertIsNone(build("portrait of a man without a beard").beard)
        self.assertIsNone(build("portrait of a man with no mustache").beard)
        self.assertEqual(build("portrait of a man with five o'clock shadow").beard, "stubble")

    def test_expression_timing_and_joint_lengths(self):
        from examples.pitch_motion import performance, cast
        from pydraw.figure.studio.gesture import skeleton

        intro, arm, eyes, shock, blink, outro = [performance(t) for t in (0, 1.3, 1.72, 2.85, 3.141, 4.7)]
        self.assertEqual(intro.lift, 0)
        self.assertGreater(arm.lift, 1)
        self.assertEqual(eyes.expression.grin, 1)
        self.assertEqual(eyes.expression.gaze, 1)
        self.assertGreater(cast(shock.expression).action.drop, cast(eyes.expression).action.drop)
        self.assertEqual(cast(blink.expression).action.closure, 1)
        self.assertEqual(outro.sweat, 1)
        self.assertEqual(outro.expression.gaze, 0)
        for (a, _), (b, _) in zip(skeleton(7), skeleton(7, 0.89)):

            def lengths(joints):
                return np.linalg.norm(np.diff(joints, axis=0), axis=1)

            np.testing.assert_allclose(lengths(a), lengths(b), atol=1e-6)


class EditorialTests(unittest.TestCase):
    def test_drop_and_still_preset_use_normal_plot(self):
        from examples.portrait_study import PORTRAIT, COVER

        with patch("PIL.Image.open", side_effect=AssertionError("asset read")):
            face = plot(PORTRAIT, size=85, style="studio", seed=3)
            cover = plot(COVER, size=85, style="studio", seed=3)
        self.assertEqual(cover.scene["studio"]["preset"], "Elizabeth Holmes")
        self.assertFalse(face.scene["studio"]["droplet"])
        self.assertTrue(cover.scene["studio"]["droplet"])
        self.assertTrue(cover.scene["studio"]["palm_up"])
        self.assertEqual(cover.scene["studio"]["mode"], "editorial")
        self.assertNotEqual(face.to_png(), cover.to_png())
        self.assertIn("studio: one drop of Python", cover.trace)

    def test_prop_and_person_independent(self):
        t = "pen and ink portrait of a smiling man with a red beard and curly hair, holding one drop of Python"
        m = plot(t, size=71, style="studio", seed=4).scene["studio"]
        self.assertEqual(m["mode"], "ink")
        self.assertTrue(m["palm_up"] and m["droplet"])
        self.assertIsNone(m["preset"])

    def test_drop_bounds(self):
        from pydraw.figure.studio import droplet

        y, x = np.mgrid[2.25:-1.25:137j, -1.23:1.23:96j].astype("float32")
        col, mask = droplet.draw(x, y)
        self.assertEqual(col.shape, (137, 96, 3))
        self.assertTrue(np.isfinite(col).all())
        self.assertTrue((col >= 0).all())
        self.assertFalse(mask[[0, -1]].any() or mask[:, [0, -1]].any())
        self.assertTrue(mask[86, 48])


class FinishTests(unittest.TestCase):
    def test_broad_diffusion_matches_reflected_gaussian(self):
        from scipy.ndimage import gaussian_filter
        from pydraw.figure.studio.optics import blur

        source = np.random.default_rng(32).random((17, 49, 3), dtype=np.float32)
        source[..., 1] = 0
        source[..., 2] = 1
        for radius in (2.3, 9.0, 13.2, 41.0):
            with self.subTest(radius=radius):
                expected = gaussian_filter(source, (radius, radius, 0))
                actual = blur(source, radius)
                self.assertEqual(actual.dtype, source.dtype)
                np.testing.assert_allclose(actual, expected, atol=1e-6)
                np.testing.assert_array_equal(actual[..., 1:], source[..., 1:])

    def test_sprite_keeps_sharp_blocks_with_supersampling(self):
        # At twice the design resolution, every tile is a solid 2 x 2.
        image = plot(
            "pixel art portrait of a surprised man with dark skin, curly hair and glasses",
            size=184,
            style="studio-hq",
            seed=14,
        )
        pixels = np.asarray(image.pixels)
        self.assertEqual(image.scene["studio"]["mode"], "pixel")
        tiles = pixels[::2, ::2]
        np.testing.assert_array_equal(pixels, tiles.repeat(2, 0).repeat(2, 1))
        count = len(np.unique(tiles.reshape(-1, 3), axis=0))
        self.assertGreater(count, 12)
        self.assertLessEqual(count, 64)


class FeatureTests(unittest.TestCase):
    def head(self, text):
        text = "portrait of a woman, " + text
        person = Person.from_text(text, 12, stable=True)
        return subject(person, Pose(), 12, text)

    def test_stacked_modifiers_stay_local(self):
        short = self.head("short hair, large almond shaped green eyes, long upturned nose, full red lips")
        self.assertEqual(short.hair, "short")
        self.assertLess(short.p["eye_shape"], 0)
        self.assertGreater(short.p["eye_size"], 1)
        self.assertGreater(short.p["nose_turn"], 0)
        self.assertGreater(short.p["nose_len"], 1)
        self.assertGreater(short.p["lip_full"], 1)
        self.assertIsNotNone(short.lipstick)
        np.testing.assert_array_equal(short.iris, self.head("green eyes").iris)
        long = self.head("long curls, short turned down nose, deep-set round blue eyes")
        self.assertTrue(long.curls)
        self.assertEqual(long.hair, "long")
        self.assertLess(long.p["nose_len"], 1)
        self.assertLess(long.p["nose_turn"], 0)
        self.assertLess(long.p["eye_depth"], 0)
        self.assertGreater(long.p["eye_shape"], 0)
        np.testing.assert_array_equal(long.iris, self.head("blue eyes").iris)

    def test_nose_turn_moves_the_tip_more_than_the_nostrils(self):
        from pydraw.figure.studio.nose import landmarks, NOSTRIL_X

        up = self.head("upturned nose")
        down = self.head("downturned nose")
        _, high, a = landmarks(up.p, NOSTRIL_X)
        _, low, b = landmarks(down.p, NOSTRIL_X)
        self.assertGreater(high - low, 0.018)
        self.assertLess(abs(a - b), 0.010)
        np.testing.assert_allclose(up.E, down.E)

    def test_brow_roots_lie_on_the_blended_forehead(self):
        from pydraw.figure.studio.strands import forehead
        from pydraw.figure.studio.eyes import brow_path

        for mood in ("grinning", "angry", "worried", "surprised"):
            with self.subTest(mood=mood):
                h = self.head(mood)
                x = np.linspace(0.052, 0.225, 42)
                y, radius, _ = brow_path(h, x)
                for offset in (0, radius, -radius):
                    z = forehead(h, x, y + offset)
                    np.testing.assert_allclose(h.skin_head(x, y + offset, z), 0.0, atol=0.00008)

    def test_hood_moves_the_crease_and_preserves_the_iris(self):
        from pydraw.figure.studio.eyes import fold

        a, b = self.head("blue eyes"), self.head("hooded blue eyes")
        self.assertLess(fold(b, 0.0), fold(a, 0.0))
        np.testing.assert_array_equal(a.iris, b.iris)
        np.testing.assert_array_equal(a.E, b.E)

    def test_open_smile_has_skin_teeth_and_interior(self):
        from pydraw.figure.studio import capture, camera_for

        h = self.head("facing the camera, laughing")
        g = capture(h, 176, *camera_for(h, "closeup"))
        oral = g["mat"] == 4
        self.assertGreater(oral.sum(), 25)
        self.assertTrue(np.isfinite(g["color"]).all())
        self.assertTrue((g["color"][oral, 1] > 0.19).any())
        self.assertTrue((g["color"][oral, 1] < 0.025).any())


class StoryTests(unittest.TestCase):
    def test_wink_controls_one_orbit_and_preserves_the_open_eye(self):
        from pydraw.figure.studio import capture, camera_for
        from pydraw.figure.studio.acting import wink_side

        person = Person(hair_style="short", age=35, sex=1.0, seed=13)
        neutral = subject(person, Pose(yaw=0), 13, "smiling")
        sides = np.array([-1.0, 1.0])
        for direction, side in (("left", 1), ("right", -1)):
            with self.subTest(side=side):
                words = "smiling, winking with his " + direction + " eye"
                head = subject(person, Pose(yaw=0), 13, words)
                self.assertEqual(head.action.wink, side)
                hi, lo = head.lids(np.zeros(2), sides)
                self.assertAlmostEqual(hi[sides == side][0], lo[sides == side][0])
                np.testing.assert_allclose(head.lids(0, -side), neutral.lids(0, -side))
                g = capture(head, 137, *camera_for(head, "closeup"))
                iris_x = g["local"][g["mat"] == 1, 0]
                self.assertGreater(iris_x.size, 7)
                self.assertTrue((side * iris_x < 0).all())
                head.action.closure = 1.0
                np.testing.assert_allclose(head.action.eye_closure(sides), 1.0)
        self.assertEqual(wink_side("winking at the camera", 31), -1.0)
        self.assertEqual(wink_side("winking at the camera", -31), 1.0)
        self.assertEqual(wink_side("twinkling eyes", 31), 0.0)
        image = plot("portrait of a winking man", seed=13, style="studio", size=71)
        self.assertEqual(abs(image.scene["studio"]["wink"]), 1.0)

    def test_founder_has_one_count_per_finger_before_the_punchline(self):
        from examples.forecast import CUES, SALES, illuminate, progress
        from examples.pitch_motion import performance, cast
        from pydraw.figure.studio import capture, gesture

        self.assertEqual(len(CUES), 7)
        self.assertLess(CUES[-1], SALES)
        for i, t in enumerate(CUES):
            self.assertEqual(sum(progress(t + 0.12)), i + 1)
        self.assertEqual(performance(2.65).projector[6], 0.0)
        self.assertEqual(performance(2.9).projector[6], 1.0)
        self.assertEqual(performance(3.7).projector[-1], 0.0)
        self.assertEqual(performance(5.25).expression.wink, 1.0)
        self.assertEqual(performance(6.0).expression.grin, 1.0)
        h = cast(performance(4.9).expression)
        g = capture(h, 130, -0.064, 0.177, cam_x=-0.208)
        gesture.raised(g, h, digits=7)
        rgb = g["color"].copy()
        illuminate(rgb, g, progress(0))
        np.testing.assert_array_equal(rgb, g["color"])
        illuminate(rgb, g, progress(3.0))
        changes = np.any(rgb != g["color"], axis=-1)
        self.assertTrue(changes.any())
        self.assertTrue(g["hand"][changes].all())
        rgb2 = g["color"].copy()
        illuminate(rgb2, g, progress(5.0))
        extra = np.any(rgb2 != rgb, axis=-1)
        self.assertTrue(extra.any())
        self.assertTrue((g["mat"][extra] == 3).all())
        self.assertTrue(np.isfinite(rgb2).all())

    def test_static_poster_needs_no_images_or_font_files(self):
        from examples.poster import render

        with (
            patch("PIL.Image.open", side_effect=AssertionError("asset read")),
            patch("PIL.ImageFont.truetype", side_effect=AssertionError("font read")),
        ):
            image = render(size=116)
        self.assertEqual(image.size, (116, 145))
        self.assertEqual(image.mode, "RGB")
        self.assertGreater(np.ptp(np.asarray(image)[120:]), 80)

    def test_demo_manifest_matches_the_local_fictional_performance(self):
        from pathlib import Path
        from examples.space_demo import manifest

        source = Path("frames")
        clip = Path("reaction.mp4")
        job = manifest(source, clip, likes=11)
        self.assertEqual(job["input_image"], str((source / "0000.png").resolve()))
        self.assertEqual(job["video"], str(clip.resolve()))
        self.assertEqual(job["space"]["id"], "HuggingFaceSwarms/pydraw")
        self.assertEqual(job["space"]["likes"], 11)
        self.assertIn("Local", job["meta"])
        self.assertEqual(job["template"], "i2v")
        self.assertLess(len(job["prompt"]), 160)
        self.assertNotIn("Holmes", str(job))

    def test_lab_has_one_frame_per_look_and_no_external_resources(self):
        import base64
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from examples import studio_lab as lab
        from PIL import features

        self.assertEqual(len(lab.AGES) * len(lab.TURNS) * len(lab.EXPRESSIONS) * len(lab.LOOKS), 1080)
        if not features.check("webp"):
            self.skipTest("The optional offline lab needs a Pillow build with WebP")
        with (
            TemporaryDirectory() as tmp,
            patch.multiple(lab, AGES=(24,), TURNS=(-22,), EXPRESSIONS=("slight smile",)),
        ):
            folder = Path(tmp)
            output = folder / "lab.html"
            pose = (24, -22, "slight smile")
            lab.write_pose(folder, *pose, 77, 1)
            lab.package(folder, output, 77, 1)
            html = output.read_text(encoding="utf-8")
            content = html.split('<script type="application/json" id="data">', 1)[-1].split("</script>", 1)[0]
            data = json.loads(content)
            self.assertEqual(data["looks"], list(lab.LOOKS))
            self.assertEqual(len(set(data["frames"])), 9)
            for look, entry in zip(lab.LOOKS, data["frames"]):
                self.assertEqual(base64.b64decode(entry), (folder / lab.frame_name(*pose, look)).read_bytes())
            self.assertIn('id="pin"', html)
            self.assertIn('id="save-base"', html)
            self.assertNotIn("__MANIFEST__", html)
            self.assertNotRegex(html, r'(?:src|href)="https?://')


class CheckpointTests(unittest.TestCase):
    def test_reuse_render_and_repair_only_damaged_output(self):
        from tempfile import TemporaryDirectory
        from examples import frame_cache, pitch_motion
        from PIL import Image

        with TemporaryDirectory() as tmp:
            with pitch_motion.workspace(tmp, 128) as path, patch.object(pitch_motion, "camera") as create:
                shoot = create.return_value
                shoot.return_value = Image.new("RGB", (128, 128))
                pitch_motion.frames(path, 128, end=4, resume=True)
                self.assertEqual(shoot.call_count, 1)
                files = sorted(path.glob("*.png"))
                self.assertEqual(len(files), 4)
                self.assertTrue(all(frame_cache.complete(p) for p in files))
                pitch_motion.frames(path, 128, end=4, resume=True)
                self.assertEqual(shoot.call_count, 1)
                files[2].write_bytes(b"bad frame")
                self.assertFalse(frame_cache.complete(files[2]))
                pitch_motion.frames(path, 128, end=4, resume=True)
                self.assertEqual(shoot.call_count, 2)
                self.assertEqual(files[2].read_bytes(), files[1].read_bytes())
            with pitch_motion.workspace(tmp, 128, 4) as hq:
                self.assertNotEqual(hq, path)
            with pitch_motion.workspace(tmp, 128) as same:
                self.assertEqual(same, path)
        self.assertFalse(path.exists())

    def test_viewer_skips_finished_looks_and_does_one_exposure(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from examples import studio_lab as lab
        from PIL import features

        if not features.check("webp"):
            self.skipTest("Optional WebP support is unavailable")
        with TemporaryDirectory() as tmp, patch.object(lab, "expose", wraps=lab.expose) as expose:
            args = (Path(tmp), 24, -22, "slight smile", 78, 1)
            lab.write_pose(*args, resume=True)
            self.assertEqual(expose.call_count, 1)
            lab.write_pose(*args, resume=True)
            self.assertEqual(expose.call_count, 1)
            broken = Path(tmp) / lab.frame_name(24, -22, "slight smile", "paint")
            expected = broken.read_bytes()
            broken.write_bytes(b"")
            with patch.object(lab, "develop", wraps=lab.develop) as develop:
                lab.write_pose(*args, resume=True)
                self.assertEqual(develop.call_count, 1)
                self.assertEqual(develop.call_args[0][1], "paint")
            self.assertEqual(broken.read_bytes(), expected)


class RelightingTests(unittest.TestCase):
    def test_lamp_reuses_geometry_and_produces_four_distinct_passes(self):
        from examples.relight import PROBES, study

        light = study(85, 1)
        fixed = {key: light.g[key].copy() for key in ("depth", "normal", "albedo", "color")}
        left = light.expose(-78)
        right = light.expose(78)
        self.assertEqual(left.size, (85, 85))
        self.assertNotEqual(left.tobytes(), right.tobytes())
        self.assertEqual(left.tobytes(), light.expose(-78).tobytes())
        self.assertEqual(len({light.probe(pass_name).tobytes() for pass_name in PROBES}), 4)
        with self.assertRaises(ValueError):
            light.probe("unknown")
        for key, original in fixed.items():
            np.testing.assert_array_equal(original, light.g[key])

    def test_shadow_falls_away_from_the_lamp(self):
        from examples.relight import shadow

        depth = np.full((80, 100), 4, np.float32)
        depth[:, 48:52] = 3.6
        right = shadow(depth, 1, (1, 0, 0.35))
        left = shadow(depth, 1, (-1, 0, 0.35))
        self.assertLess(right[40, 42], 0.1)
        self.assertGreater(right[40, 57], 0.99)
        np.testing.assert_allclose(right, left[:, ::-1])
        np.testing.assert_allclose(shadow(depth, 1, (0, 0, 1)), 1)


class SourcePrintTests(unittest.TestCase):
    def test_every_printed_character_has_a_source(self):
        from examples import source_print as press

        proof, parts = press.portrait(132)
        result, labels, functions, offsets = press.typeset(proof, parts, 120)
        self.assertEqual(result.size, (1440, 1440))
        self.assertEqual(set(np.unique(labels)), set(range(len(press.PARTS))))
        grid, _ = press.compositor(labels, functions)
        data = press.metadata(labels, functions, offsets, proof)
        for k, (part, info) in enumerate(data["parts"].items()):
            with self.subTest(part=part):
                u, v = info["at"]
                self.assertEqual(labels[v, u], k)
                text = press.source_stream(info["lines"])
                codes = np.frombuffer(text.encode("ascii"), np.uint8)
                mask = labels == k
                np.testing.assert_array_equal(codes[offsets[mask]], grid[mask])
                path = press.Path(press.inspect.getfile(press.PARTS[part]))
                first = info["start"] - 1
                original = path.read_text(encoding="utf-8").splitlines()
                rows = original[first : first + len(info["lines"])]
                self.assertEqual([s.strip() for s in rows], [s.strip() for s in info["lines"]])

    def test_paper_stays_uniform_when_no_stroke_is_printed(self):
        from examples import source_print as press
        from PIL import Image

        proof = Image.new("RGB", (120, 120), "white")
        parts = Image.new("L", (120, 120), 0)
        with patch.object(press, "stencil", return_value=np.zeros(press.CELL[::-1], np.float32)):
            print_image, *_ = press.typeset(proof, parts, 36)
        self.assertTrue((np.asarray(print_image) == press.PAPER).all())


class ScoreTests(unittest.TestCase):
    def test_seven_beats_follow_the_projector(self):
        from examples.score import CUES, RATE, SALES, SECONDS, soundtrack

        signal = soundtrack(SECONDS, 0)
        self.assertEqual(signal.shape, (round(SECONDS * RATE), 2))
        self.assertLess(np.abs(signal).max(), 0.78)
        self.assertTrue(np.isfinite(signal).all())
        np.testing.assert_array_equal(signal, soundtrack(SECONDS, 0))

        def peak(time, span=0.046):
            return np.max(np.abs(signal[round(time * RATE) : round((time + span) * RATE)]))

        self.assertEqual(len(CUES), 7)
        for beat in (*CUES, SALES):
            self.assertGreater(peak(beat + 0.048), 0.1)
        self.assertLess(peak(3.94), 0.003)
        self.assertGreater(peak(5.17), 0.1)
        self.assertEqual(peak(0), 0.0)
        self.assertGreater(np.max(np.abs(soundtrack(11.8, 4.9)[:RATE])), 0.08)

    def test_preserve_the_silent_cut(self):
        from pathlib import Path
        from examples.score import score

        with self.assertRaises(ValueError):
            score(Path("clip.mp4"), Path("./clip.mp4"))

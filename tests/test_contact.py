"""wave 20 contact lane: support tree (phys-001), held props (phys-019/020/023), verbs -> contacts (phys-003/009/024/
028/029/030), seat facing (phys-015), true person/animal ratios (persp-033), groups (comp-007). Layout-only: fast."""
import math
import os
import unittest
from contextlib import contextmanager


@contextmanager
def exp(s):
    old = os.environ.get("PYDRAW_EXP")
    os.environ["PYDRAW_EXP"] = s
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("PYDRAW_EXP", None)
        else:
            os.environ["PYDRAW_EXP"] = old


def lay(text, seed=0, R=256):
    import pydraw
    from pydraw.layout import layout
    tr = []
    scene, rng, _ = pydraw.prepare(text, seed, 1.0, tr)
    insts, y0 = layout(scene, R, R, rng, tr)
    return insts, tr, scene


def one(insts, concept):
    return next(o for o in insts if o.concept == concept)


class SupportTree(unittest.TestCase):
    def test_knight_stays_on_the_horse(self):
        with exp("fig2d=1"):
            insts, tr, _ = lay("a knight on a horse in front of a castle, comic illustration")
        p, h = one(insts, "person"), one(insts, "horse")
        self.assertIs(p.bound, h)
        self.assertLess(abs(p.x - h.x), 3.0, "\n".join(tr))

    def test_perched_keep_size_and_seat(self):
        # critic13 regression (master 8a65ef7): the re-seat scaled a perched owl / sparrow with its perch limb (x0.25)
        for t in ("an owl perched on a branch at night", "pencil drawing of a small sparrow perched on a twig"):
            for e in ("fig2d=1", "fig2d=1,c2d=1"):
                with exp(e):
                    insts, tr, _ = lay(t)
                with exp(e + ",cx_follow=0"):
                    ref, _, _ = lay(t)
                a = next(o for o in insts if o.bound is not None and o.rel == "on")
                b = next(o for o in ref if o.bound is not None and o.rel == "on")
                self.assertAlmostEqual(a.h, b.h, places=3, msg=t)
                self.assertAlmostEqual(a.x, b.x, places=3, msg=t)
                self.assertAlmostEqual(a.y, b.y, places=3, msg=t)

    def test_knob_off_reproduces_the_bug(self):
        with exp("fig2d=1,cx_follow=0"):
            insts, tr, _ = lay("a knight on a horse in front of a castle, comic illustration")
        p, h = one(insts, "person"), one(insts, "horse")
        self.assertGreater(abs(p.x - h.x), 20)

    def test_move_subtree(self):
        from pydraw.layout import move_subtree

        class O:
            def __init__(self, x, bound=None, rel=None):
                self.x, self.y, self.bound, self.rel = x, 0.0, bound, rel
        a = O(10)
        b = O(10, a, "on")
        c = O(10, b, "on")
        d = O(50, a, "next_to")
        self.assertEqual(move_subtree(a, [a, b, c, d], 5, 1), 2)
        self.assertEqual((b.x, c.x, d.x, c.y), (15, 15, 50, 1))


class Held(unittest.TestCase):
    def test_true_size_cup(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a woman holding a cup of coffee")
        p = one(insts, "person")
        c = next(o for o in insts if getattr(o, "held_by", None) is not None)
        from pydraw.contact import stature
        self.assertLess(c.h / stature(p), .09)   # phys-023: cup 0.05-0.06 stature (x1.3 allowed for small figures)
        self.assertGreater(c.h / stature(p), .04)

    def test_wagon_is_not_lifted(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a boy pulling a wagon")
        p, w = one(insts, "person"), one(insts, "wagon")
        self.assertIsNone(getattr(w, "held_by", None))
        self.assertLess(abs(w.y - p.y), 3)       # phys-003: on the same ground line
        f = -1 if p.facing == "left" else 1
        self.assertLess((w.x - p.x) * f, 0)      # trails behind the puller
        with exp("fig2d=1"):
            insts, tr, _ = lay("a boy pulling a wagon")
        self.assertIsNotNone(getattr(one(insts, "wagon"), "held_by", None))   # knob off = master behaviour

    def test_rotcanvas(self):
        from pydraw.contact import RotCanvas
        from pydraw.canvas import Canvas
        cv = Canvas(40, 40, ss=1)
        rc = RotCanvas(cv, 20, 20, math.pi / 2)
        rc.cur_id = 7
        rc.capsule(20, 20, 20, 10, 1.0, (255, 0, 0))   # straight up from the pivot -> rotated 90 deg clockwise = right
        self.assertEqual(cv.ids[20][28], 7)
        self.assertEqual(cv.ids[12][20], 0)
        self.assertEqual(cv.cur_id, 7)


class Verbs(unittest.TestCase):
    def test_lead_rope(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a farmer leading a cow down a country road")
        p, c = one(insts, "person"), one(insts, "cow")
        self.assertEqual(p.facing, c.facing)
        self.assertEqual(p.cx_line["kind"], "lead")
        f = 1 if c.facing == "right" else -1
        self.assertGreater((p.x - c.x) * f, 0)    # at the head end

    def test_feed(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a child feeding a horse an apple")
        p, h, a = one(insts, "person"), one(insts, "horse"), one(insts, "apple")
        self.assertEqual(a.held_by, p.ent)
        self.assertNotEqual(p.facing, h.facing)   # they face each other
        self.assertTrue(getattr(h, "head_drop", 0) > 0)

    def test_lap(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a girl petting a cat on her lap")
        p, c = one(insts, "person"), one(insts, "cat")
        self.assertEqual(p.pose, "sitting")
        self.assertIs(c.bound, p)
        self.assertLess(abs(c.y - p.y), p.h * .2)

    def test_tug(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("two children playing tug of war with a rope")
        ps = sorted([o for o in insts if o.concept == "person"], key=lambda o: o.x)
        self.assertEqual(len(ps), 2)
        self.assertFalse(any(o.concept == "rope" for o in insts))
        self.assertEqual((ps[0].facing, ps[1].facing), ("right", "left"))
        self.assertLess(abs(ps[0].h - ps[1].h), 1)

    def test_drink(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a woman drinking from a cup at a table")
        p = one(insts, "person")
        self.assertEqual(p.pose, "sitting")
        self.assertTrue(p.stool)

    def test_ratio(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a woman walking her dog on a beach at sunset")
        p, d = one(insts, "person"), one(insts, "dog")
        self.assertLess(d.h / p.h, .5)            # persp-033: dog .62 m vs 1.75 m (master compresses it to ~.64)

    def test_family_one_depth(self):
        with exp("fig2d=1,cx=1"):
            insts, tr, _ = lay("a family walking together in a park")
        ps = [o for o in insts if o.concept == "person"]
        self.assertLess(max(o.y for o in ps) - min(o.y for o in ps), 1.0)


if __name__ == "__main__":
    unittest.main()

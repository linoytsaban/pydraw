"""Every registered concept renders alone, in colour, as a group and at night without errors."""
import unittest
from pydraw import plot, CONCEPTS


class Render(unittest.TestCase):
    def test_all_concepts(self):
        failures = []
        for name in sorted(CONCEPTS):
            for p in ("a %s" % name, "a red %s" % name, "three %s" % name, "a %s at night" % name):
                try:
                    img = plot(p, size=128)
                    assert img.width == 128
                except Exception as e:
                    failures.append("%s: %r" % (p, e))
        self.assertEqual(failures, [])

    def test_styles(self):
        for p in ("a watercolor fox", "a pencil sketch of a horse", "a neon street", "a pop art cat", "a black and white dog"):
            plot(p, size=128)


if __name__ == "__main__":
    unittest.main()

import unittest
from pydraw import plot


class Night(unittest.TestCase):
    def test_replay(self):
        for text in [
            "a green iris",
            "a tilted golden planet with two moons and aurora",
        ]:
            img = plot(text, size=197, seed=83, style="night")
            self.assertEqual(
                img.to_png(), plot(**img.scene["night"]["recipe"]).to_png()
            )
            self.assertEqual(img.to_pil().size, (197, 197))
            self.assertNotEqual(
                img.to_png(), plot(text, size=197, seed=84, style="night").to_png()
            )

    def test_controls(self):
        def png(t):
            return plot("night study of " + t, size=147).to_png()

        for a, b in [
            ("planet", "planet without rings"),
            ("planet", "planet with two moons"),
            ("iris", "iris with a small pupil"),
            ("iris", "green iris"),
            ("planet", "planet at sunset"),
        ]:
            self.assertNotEqual(png(a), png(b))

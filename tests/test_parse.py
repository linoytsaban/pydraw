"""Parser regression tests: python -m unittest discover -s tests"""
import unittest
from pydraw import plot
from pydraw.understanding import parse


def ents(text):
    s = parse(text, [])
    return [(e["concept"], e["count"], e["color"]) for e in s["entities"]], s


class Parse(unittest.TestCase):
    def check(self, text, want, **scene_kv):
        got, s = ents(text)
        self.assertEqual(got, want, text)
        for k, v in scene_kv.items():
            self.assertEqual(s.get(k), v, "%s: %s" % (text, k))

    def test_basic(self):
        self.check("a dog", [("dog", 1, None)])
        self.check("two red dogs", [("dog", 2, "red")])
        self.check("a photo of four computer keyboards", [("computer keyboard", 4, None)])

    def test_colour_noun(self):
        self.check("an orange car", [("car", 1, "orange")])
        self.check("two oranges and a blue cup", [("orange", 2, None), ("cup", 1, "blue")])

    def test_settings(self):
        self.check("a cat on the beach at night", [("cat", 1, None)], place="beach", time="night")
        self.check("an astronaut on the moon", [("astronaut", 1, None)], place="moon")

    def test_relations(self):
        _, s = ents("a dog left of a cat")
        self.assertEqual(s["relations"], [(0, "left_of", 1)])
        _, s = ents("a castle on a hill with a dragon flying above it")
        self.assertIn((1, "above", 0), s["relations"])

    def test_verbs_not_nouns(self):
        self.check("a cat watches a bird", [("cat", 1, None), ("bird", 1, None)])

    def test_modifiers(self):
        self.check("a chocolate ice cream", [("ice cream", 1, "brown")])
        self.check("planet jupiter", [("planet", 1, None)])

    def test_quantities(self):
        self.check("a herd of cows", [("cow", 4, None)])
        self.check("a family at the beach", [("person", 3, None)])

    def test_hair_vs_hair_drier(self):
        self.check("a photo of a purple hair drier", [("hair drier", 1, "purple")])
        _, s = ents("a man with long blonde hair")
        self.assertEqual(s["entities"][0].get("hair"), "blonde")

    def test_negation(self):
        self.check("a street with no cars", [], place="street")

    def test_lexicon(self):
        self.check("a godzilla", [("dinosaur", 1, "gray")])

    def test_styles(self):
        _, s = ents("a watercolor painting of a fox")
        self.assertEqual(s["style"], "watercolor")
        _, s = ents("a van gogh style painting of a house")
        self.assertEqual([e["concept"] for e in s["entities"]], ["house"])


if __name__ == "__main__":
    unittest.main()

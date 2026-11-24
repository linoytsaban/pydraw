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

    # ---- wave 9: attributes and actions
    def attrs(self, text, k=0):
        return parse(text, [])["entities"][k].get("attrs", {})

    def test_garment_absorbed_by_person(self):
        got, s = ents("a woman in a long white dress")
        self.assertEqual(got, [("person", 1, "white")])
        self.assertEqual(s["entities"][0]["attrs"]["outfit"][0]["kind"], "gown")
        got, s = ents("a man with long blonde hair, brown eyes and blue jeans")
        self.assertEqual(got, [("person", 1, None)])
        a = s["entities"][0]["attrs"]
        self.assertEqual((s["entities"][0]["hair"], a["hair_len"], a["eyes"], a["outfit"][0]["kind"]), ("blonde", "long", "brown", "jeans"))

    def test_garment_on_animal_is_worn_shirt(self):
        got, s = ents("a frog in a studded leather jacket")
        self.assertEqual(got, [("frog", 1, None), ("t shirt", 1, "black")])
        self.assertIn((0, "wearing", 1), s["relations"])

    def test_costume_role(self):
        self.assertEqual(self.attrs("a man in a clown costume")["role"], "clown")
        self.assertEqual(self.attrs("a woman dressed as a pirate")["role"], "pirate")
        self.check("a man dressed as a pirate", [("person", 1, None)])

    def test_body_parts_are_attributes(self):
        got, s = ents("a white cat with black ears next to a chair")
        self.assertEqual(got, [("cat", 1, "white"), ("chair", 1, None)])   # "black" must not leak onto the chair
        self.assertEqual(s["entities"][0]["attrs"]["parts"]["ears"], "black")
        self.assertEqual(self.attrs("a pig with an eye patch")["face"], "eyepatch")
        self.assertEqual(self.attrs("a woman with dark skin")["skin"], "dark")

    def test_coreference(self):
        got, s = ents("A raccoon wearing a tophat. The raccoon is holding a garbage bag.")
        self.assertEqual([e[0] for e in got], ["raccoon", "hat", "garbage bag"])
        self.assertIn((0, "holding", 2), s["relations"])

    def test_shape_of(self):
        got, s = ents("a cloud in the shape of a teacup")
        self.assertEqual([e[0] for e in got], ["cup"])
        self.assertEqual(s["entities"][0]["material"], "cloudstuff")
        got, s = ents("a green clock in the shape of a pentagon")
        self.assertEqual(got, [("clock", 1, "green")])
        self.assertEqual(s["entities"][0]["attrs"]["shape"], "pentagon")

    def test_made_of_compound(self):
        got, s = ents("a tuba made of flower petals")
        self.assertEqual([e[0] for e in got], ["tuba"])

    def test_full_of(self):
        _, s = ents("a bowl full of cherries")
        self.assertIn((1, "on", 0), s["relations"])
        self.assertGreaterEqual(s["entities"][1]["count"], 4)

    def test_action_verbs(self):
        _, s = ents("a white dog driving a red pickup truck")
        self.assertIn((0, "in_a", 1), s["relations"])
        self.assertEqual(s["actions"][0]["verb"], "drive")
        _, s = ents("A bird gives an apple to a squirrel")
        self.assertIn((0, "holding", 1), s["relations"])
        self.assertIn((0, "toward", 2), s["relations"])
        _, s = ents("a man banging on a door")
        self.assertEqual(s["relations"], [(0, "toward", 1)])
        _, s = ents("two chameleons fighting")
        self.assertEqual(s.get("arrange"), "facing")

    def test_holder_keeps_subject(self):
        _, s = ents("a frog shouting into a microphone while standing on a stump")
        self.assertIn((0, "holding", 1), s["relations"])
        self.assertEqual(s["relations"][0], (0, "on", 2))   # support relation first (layout binds the first)
        _, s = ents("a raccoon wearing a tophat and holding a cane")
        self.assertIn((0, "holding", 2), s["relations"])

    def test_implied_props(self):
        got, _ = ents("a robot cooking in the kitchen")
        self.assertIn("frying pan", [e[0] for e in got])
        got, _ = ents("a donkey giving a lecture")
        self.assertIn("podium", [e[0] for e in got])

    def test_relation_after_object(self):
        _, s = ents("a dog chasing a cat under a tree")
        self.assertIn((1, "under", 2), s["relations"])
        _, s = ents("a truck with a horse on its left and two dogs on its right")
        self.assertIn((1, "left_of", 0), s["relations"])
        self.assertIn((2, "right_of", 0), s["relations"])

    def test_object_parts_and_with(self):
        got, s = ents("a ceiling fan with five brown blades")
        self.assertEqual(got, [("fan", 1, None)])
        self.assertEqual(s["entities"][0]["attrs"]["part_counts"]["blades"], 5)
        self.check("a man next to a door", [("person", 1, None), ("door", 1, None)])
        _, s = ents("a man with a puppet")
        self.assertEqual(s["relations"], [(0, "holding", 1)])
        _, s = ents("a woman with sunglasses and red hair")
        self.assertEqual(s["relations"], [(0, "wearing", 1)])
        _, s = ents("a cat jumping in the air to catch a bird")
        self.assertEqual(s["relations"], [(0, "toward", 1)])

    def test_lone_emotion_close_up(self):
        _, s = ents("an angry man")
        self.assertEqual(s.get("framing"), "close")

    def test_sentence_boundary(self):
        _, s = ents("A sloth in a go kart on a race track. The sloth is holding a banana.")
        self.assertNotIn((1, "on", 0), s["relations"])


if __name__ == "__main__":
    unittest.main()

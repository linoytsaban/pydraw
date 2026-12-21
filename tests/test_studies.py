"""Gallery prompts must work with the public prompt-only interface."""
import ast
import unittest

from app import run
from pydraw import plot, studies


class Studies(unittest.TestCase):
    def test_demos(self):
        for text, seed, _ in studies.EXAMPLES:
            with self.subTest(prompt=text):
                image, summary, trace = run(text, seed, 'pixel', 128)
                self.assertIn('study**', summary)
                self.assertEqual(image.size, (128, 128))
                ast.parse(trace.splitlines()[2])

    def test_surface_prompt(self):
        text = 'a copper teapot beside a wet red apple'
        a = plot('surface study of ' + text, size=128, seed=18)
        b = plot(text, size=128, seed=18, style='surface')
        self.assertEqual(a.to_png(), b.to_png())
        self.assertEqual(a.to_png(), plot(**a.scene['surface']['recipe']).to_png())

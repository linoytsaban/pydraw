"""Smoke test: the 3D renderer renders a few scene types without errors (fast mode)."""
import os


def test_render_3d_smoke():
    os.environ["PYDRAW3D_EXP"] = "res=96,aa=none,soft=0"
    from pydraw3d import plot3d
    for p in ["a red car on a street", "a boat on a lake", "two apples on a table", "a tv in a room", "a dog in a park at sunset",
              "a cat on the beach", "a sphere"]:
        im = plot3d(p, seed=0, size=96)
        assert im.size == (96, 96)
    os.environ.pop("PYDRAW3D_EXP")

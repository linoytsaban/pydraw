"""Render prompts with the 3D renderer for quick looks.
    python -m pydraw3d.preview out.png "a red car" "two dogs" ... [--fast] [--seeds 2]
--fast renders at 256 without AA (~2-4 s) for iteration; drop it for the real look (~15-20 s)."""
import sys, os
from PIL import Image


def main():
    args = sys.argv[1:]
    fast = "--fast" in args
    seeds = int(args[args.index("--seeds") + 1]) if "--seeds" in args else 1
    args = [a for i, a in enumerate(args) if not a.startswith("--") and not (i > 0 and args[i - 1] == "--seeds")]
    out, prompts = args[0], args[1:]
    if fast:
        os.environ["PYDRAW3D_EXP"] = "res=256,aa=none,soft=0" + ("," + os.environ["PYDRAW3D_EXP"] if os.environ.get("PYDRAW3D_EXP") else "")
    from pydraw3d import plot3d
    T = 256
    sheet = Image.new("RGB", (T * len(prompts), T * seeds), "white")
    for i, p in enumerate(prompts):
        for s in range(seeds):
            sheet.paste(plot3d(p, seed=s).resize((T, T)), (i * T, s * T))
    sheet.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()

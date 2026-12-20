"""Draw a new prompt or reproduce a frame from PyDraw's offline prompt book.

When distributed as render.py, this file uses the adjacent pydraw-studio.zip
directly. The only external requirements are Python, NumPy, SciPy and Pillow.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys


def locate():
    """Locate the checkout or bundled Python code without installing anything."""
    folder = Path(__file__).resolve().parent
    if (folder / "pydraw-studio.zip").is_file():
        sys.path.insert(0, str(folder / "pydraw-studio.zip" / "pydraw-studio"))
    elif (folder.parent / "pydraw/__init__.py").is_file():
        sys.path.insert(0, str(folder.parent))
    return folder


def choose(args, index, parser):
    expected = None
    if args.item:
        if args.item not in index:
            parser.error("Unknown image. Pass --list to see the available names.")
        entry = index[args.item]
        recipe = entry["recipe"].copy()
        expected = entry["sha256_rgb"]
    elif args.prompt:
        # A pasted General prompt must take exactly the default plot(text)
        # path. A renderer is selected by the words or an explicit switch.
        recipe = dict(text=args.prompt, seed=0, size=384)
    else:
        parser.error("Write a prompt or use --item NAME.")
    for source, target in args.replace:
        if source not in recipe["text"]:
            parser.error(f"Could not find {source!r} in the prompt.")
        recipe["text"] = recipe["text"].replace(source, target)
    for field in ("seed", "size", "style"):
        value = getattr(args, field)
        if value is not None:
            recipe[field] = value
    # Pasted gallery prompts can already request four samples in words.
    # Respect that request and let an explicit --fast remove just the HQ cue.
    from pydraw.figure import studio_cue
    from pydraw.studio_scenes import CUE

    cue = CUE.match(recipe["text"]) or studio_cue(recipe["text"])
    if not args.item and cue and not CUE.match(recipe["text"]):
        # Preserve the explicit style used by the portrait book's recipes.
        recipe.setdefault("style", "studio")
    if cue and cue["hq"]:
        if args.style == "studio":
            start, end = cue.span("hq")
            recipe["text"] = recipe["text"][:start] + recipe["text"][end:]
        else:
            recipe["style"] = "studio-hq"
    if args.item and recipe != entry["recipe"]:
        expected = None
    return recipe, expected


def main():
    folder = locate()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?", help="A new text prompt")
    parser.add_argument("--book", type=Path, default=folder, help="Folder containing recipes.json")
    parser.add_argument("--list", action="store_true", help="List the names in the book")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Check every plain prompt against the saved RGB hashes, or its Python call at --size",
    )
    parser.add_argument("--item", help="Name from --list, such as beacon or arch")
    parser.add_argument(
        "--replace",
        nargs=2,
        action="append",
        default=[],
        metavar=("FROM", "TO"),
        help="Change a phrase. Can be repeated.",
    )
    parser.add_argument("--size", type=int, help="Square output width, in pixels")
    parser.add_argument("--seed", type=int, help="Choose the seed")
    quality = parser.add_mutually_exclusive_group()
    quality.add_argument(
        "--fast", dest="style", action="store_const", const="studio", help="One camera sample"
    )
    quality.add_argument(
        "--hq", dest="style", action="store_const", const="studio-hq", help="Four camera samples"
    )
    parser.add_argument("-o", "--output", type=Path, help="Output PNG path")
    args = parser.parse_args()
    if args.size is not None and args.size < 16:
        parser.error("Choose a size of 16 pixels or more.")
    if args.item and args.prompt:
        parser.error("Choose a prompt or an item. To edit an item use --replace.")
    if args.verify:
        if args.prompt or args.item or args.list or args.replace or args.style or args.seed is not None:
            parser.error("Use --verify with --book and optionally --size.")
        if not (args.book / "recipes.json").is_file():
            parser.error("Supply the folder containing recipes.json with --book.")
        if (args.book / "scenes.json").is_file():
            from examples.scene_book import verify
        else:
            from examples.prompt_book import verify

        reference = "the saved RGB hashes" if args.size is None else f"the Python calls at {args.size} px"
        count = verify(args.book, size=args.size)
        print(f"{count} plain prompts matched {reference}.")
        return
    index = {}
    if args.list or args.item:
        file = args.book / "recipes.json"
        if not file.is_file():
            parser.error("Supply the folder containing recipes.json with --book.")
        index = {entry["id"]: entry for entry in json.loads(file.read_text(encoding="utf-8"))}
    if args.list:
        for key, entry in index.items():
            print(f"{key:<31} {entry['title']}  /  seed {entry['recipe']['seed']}")
        return
    recipe, expected = choose(args, index, parser)
    from pydraw import plot
    from pydraw.figure.studio import recipe_code

    if args.output is None:
        args.output = Path("scene.png" if (args.book / "scenes.json").is_file() else "portrait.png")
    if "style" not in recipe:
        from pydraw.studio_scenes import recipe_code
    code = recipe_code(recipe).rsplit("\n", 1)[0]
    print(f"{code}\nimage.save({str(args.output)!r})", flush=True)
    result = plot(**recipe)
    if "studio_scene" in result.scene:
        print("Studio scene", result.scene["studio_scene"]["kind"])
    elif "studio" not in result.scene:
        print("PyDraw used the general scene renderer for this prompt.")
    result.save(str(args.output))
    print("Saved", args.output.resolve())
    if expected:
        from PIL import Image

        # Reading only this newly generated file also checks the PNG encoder.
        with Image.open(args.output) as rendered:
            actual = hashlib.sha256(rendered.convert("RGB").tobytes()).hexdigest()
        if actual != expected:
            raise SystemExit("The RGB pixels differ from the book. Check the code and library versions.")
        print("RGB pixels match the book.")


if __name__ == "__main__":
    main()

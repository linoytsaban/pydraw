"""Two still editorial portraits made through PyDraw's public text interface."""

from pathlib import Path

from pydraw import plot

PORTRAIT = "studio portrait of Elizabeth Holmes"
COVER = PORTRAIT + " holding one drop of Python"


def render(directory, size=768, samples=4):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    style = {1: "studio", 4: "studio-hq"}[samples]
    for prompt, name in [(PORTRAIT, "elizabeth-holmes"), (COVER, "one-drop-of-python")]:
        img = plot(prompt, seed=3, size=size, style=style)
        print(img.trace[-1], flush=True)
        img.save(str(directory / (name + ".png")))


if __name__ == "__main__":
    render("studies")

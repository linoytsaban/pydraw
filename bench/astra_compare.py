"""Render the fixed Wave 21 panel with the currently checked out PyDraw."""
import argparse
import json
import time
from hashlib import sha256
from pathlib import Path
from PIL import Image
from pydraw import plot


def render(out, size, seed, panel, warmup):
    prompts = Path(__file__).with_name(panel + '.txt').read_text().splitlines()
    out.mkdir(parents=True, exist_ok=True)
    columns = 4 if len(prompts) == 16 else 6
    rows = (len(prompts) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * 256, rows * 256))
    records = []
    if warmup:
        plot("a tree", seed=seed, size=128)
    for i, text in enumerate(prompts):
        start = time.perf_counter()
        img = plot(text, seed=seed, size=size)
        seconds = time.perf_counter() - start
        path = out / f'{i:02d}.png'
        img.save(str(path))
        with Image.open(path) as rgb:
            sheet.paste(rgb.resize((256, 256)), (i % columns * 256, i // columns * 256))
            digest = sha256(rgb.tobytes()).hexdigest()
        record = dict(text=text, size=size, seed=seed, seconds=seconds, sha256=digest,
                      route=img.scene.get("astra", img.scene.get("studio_scene", {})).get("kind"),
                      entities=[(o['concept'], o['count'], o['color']) for o in img.scene['entities']])
        print(i, record, flush=True)
        records.append(record)
    sheet.save(out / 'sheet.png')
    (out / 'results.json').write_text(json.dumps(records, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--size', type=int, default=512)
    parser.add_argument('--seed', type=int, default=4)
    parser.add_argument('--panel', choices=['astra16', 'quality48'], default='astra16')
    parser.add_argument('--cold', action='store_true', help='skip the warmup render')
    args = parser.parse_args()
    render(args.output, args.size, args.seed, args.panel, not args.cold)

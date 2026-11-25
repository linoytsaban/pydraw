"""Sheet: hand-made 3D model (top) vs generator-family model (bottom) for hand-made animal concepts.
    python bench/fam_vs_hand.py out.png dog horse cat ..."""
import sys
from multiprocessing import Pool
from PIL import Image, ImageDraw


def _one(a):
    w, fam, res = a
    from pydraw3d import plot3d
    from pydraw3d.models import MODELS, load_all
    load_all()
    if fam:
        from pydraw.open_vocab import family_model
        fm = family_model(w)
        if fm:
            MODELS[w] = fm
    return plot3d("a photo of a %s" % w, seed=0, res=res).resize((res, res)).tobytes()


if __name__ == "__main__":
    out, words = sys.argv[1], sys.argv[2:]
    res = 192
    with Pool(24) as p:
        ims = p.map(_one, [(w, f, res) for f in (0, 1) for w in words], chunksize=1)
    sh = Image.new("RGB", (res * len(words), res * 2 + 14), "white")
    for i, b in enumerate(ims):
        sh.paste(Image.frombytes("RGB", (res, res), b), ((i % len(words)) * res, (i // len(words)) * res))
    d = ImageDraw.Draw(sh)
    for i, w in enumerate(words):
        d.text((i * res + 3, res * 2 + 1), w, fill=(0, 0, 0))
    sh.save(out)

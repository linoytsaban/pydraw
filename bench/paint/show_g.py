import sys, pickle, numpy as np
from PIL import Image
rows = []
for f in sys.argv[2:]:
    p, G = pickle.load(open(f, "rb"))
    t = 192
    def im(a):
        return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((t, t)))
    rng = np.random.default_rng(1)
    pal = rng.integers(40, 255, (4096, 3))
    pal[0] = 0
    L = np.nan_to_num(G["light"], nan=-.2)
    cells = [im(G["rgb"]), im(pal[G["obj"] % 4096]), im(np.repeat((G["focal"] * 255)[..., None], 3, 2)),
             im(np.repeat(((L + .2) / 1.2 * 255)[..., None], 3, 2)), im((G["normal"] * .5 + .5) * 255),
             im(np.repeat((G["depth"] * 255)[..., None], 3, 2))]
    rows.append(np.concatenate(cells, 1))
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[1])

"""Dev helper (not part of pydraw): tile PNGs into a contact sheet. Uses PIL for inspection only."""
import sys
from PIL import Image
out, files = sys.argv[1], sys.argv[2:]
cols = 4 if len(files) > 4 else len(files)
ims = [Image.open(f).convert("RGB").resize((320, 320), Image.NEAREST) for f in files]
rows = (len(ims) + cols - 1) // cols
s = Image.new("RGB", (320 * cols, 320 * rows), (255, 255, 255))
for i, im in enumerate(ims):
    s.paste(im, ((i % cols) * 320, (i // cols) * 320))
s.save(out)

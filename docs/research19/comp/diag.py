import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, '.')
from critic import load, notan, three_value
R = {r['file']: r for r in json.load(open('w16.json'))}
ids = [int(x) for x in sys.argv[2].split(',')]
T = 256
sheet = Image.new('RGB', (3 * T, len(ids) * (T + 4)), 'white')
for k, i in enumerate(ids):
    p = f'/home/ubuntu/pydraw/out/waves_page/img/w16_{i}.png'
    a, L, lab = load(p)
    r = R[f'w16_{i}.png']
    _, dark = notan(L)
    _, cls = three_value(L)
    im = Image.fromarray((a * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    fx, fy = r['fx'] * T, r['fy'] * T
    d.ellipse([fx - 12, fy - 12, fx + 12, fy + 12], outline=(255, 0, 255), width=2)
    if r['hy']: d.line([0, r['hy'] * T, T, r['hy'] * T], fill=(0, 255, 255), width=1)
    for t in (T / 3, 2 * T / 3):
        d.line([t, 0, t, T], fill=(255, 255, 255)); d.line([0, t, T, t], fill=(255, 255, 255))
    d.text((4, 4), str(i), fill=(255, 0, 0))
    n2 = Image.fromarray(np.where(dark, 30, 225).astype(np.uint8)).convert('RGB')
    n3 = Image.fromarray(np.array([30, 128, 225], np.uint8)[cls]).convert('RGB')
    y = k * (T + 4)
    sheet.paste(im, (0, y)); sheet.paste(n2, (T, y)); sheet.paste(n3, (2 * T, y))
sheet.save(sys.argv[1])

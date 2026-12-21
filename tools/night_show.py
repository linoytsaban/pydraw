"""Run from checkout root with PYTHONPATH=. out/venv/bin/python tools/night_show.py"""
from pathlib import Path
import hashlib, json, zipfile
from pydraw import plot

dest=Path.home()/'Downloads/PyDraw-Night'
dest.mkdir(exist_ok=True,parents=True)
# Title, text, seed, style, artist's note
pieces=[
('Occultation','a ringed planet above a mountain lake with two moons and aurora',18,'night','A tilted disk disappears behind a sphere. A second sky breaks up in the ripples below.'),
('Afterglow','a purple ringed planet above a mountain lake at sunset',18,'night','The same sky at the same seed. Warm air scatters the light over four mountain ridges.'),
('Fibre optics','macro of a green iris',18,'night','Radial fibres bend around a broken amber collar. A divided window catches the light.'),
('Aperture','macro of a blue iris with a dilated pupil, matte',18,'night','The pupil opens. The window disappears. The fibre field keeps its seed.'),
('Satellite','a small tilted golden planet on the left over a mountain lake with a moon',42,'night','A smaller world exposes more sky. The same ring geometry now leans the other way.'),
('Vesper','a violet iris with a small pupil',67,'night','A new seed changes the furrows and the branching fibres.'),
]
records=[]
for i,(title,text,seed,style,note) in enumerate(pieces):
    recipe=dict(text=text,seed=seed,size=1024,style=style)
    im=plot(**recipe).to_pil()
    name=f'print-{i:02}.png'
    im.save(dest/name)
    records.append(dict(title=title,note=note,recipe=recipe,file=name,rgb=hashlib.sha256(im.tobytes()).hexdigest(),
                        code='from pydraw import plot\nplot('+repr(text)+f', seed={seed}, size=1024, style={style!r}).save("print.png")'))
    print(title,flush=True)
(dest/'prints.json').write_text(json.dumps(records,indent=2))
with zipfile.ZipFile(dest/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(Path('pydraw').rglob('*.py')):z.write(f)
    z.write('tools/night_show.py')
    z.write('tests/test_night.py')
    z.writestr('replay.py',"""from pydraw import plot
import json,hashlib
for p in json.loads(open('prints.json').read()):
    im=plot(**p['recipe']).to_pil()
    assert hashlib.sha256(im.tobytes()).hexdigest()==p['rgb'],p['title']
    print(p['title'],'verified')
    im.save(p['file'])
""")
    z.write(dest/'prints.json','prints.json')
(dest/'index.html').write_text('''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Night Studies · PyDraw</title><style>
*{box-sizing:border-box}body{margin:auto;max-width:1650px;background:#0b0d10;color:#eeeae1;font:16px/1.55 system-ui;padding:0 4vw}
header,footer,nav{display:flex;gap:1.4em;align-items:center;justify-content:space-between}header,footer{padding:21px 0;border-bottom:1px solid #393940;font:13px monospace;letter-spacing:.08em}b{color:#bfe3cc}main{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:5vw;align-items:center;margin:4vh auto}
img{width:100%;display:block}#art{max-width:76vh;margin:auto;display:block}h1{font:normal clamp(46px,5.6vw,110px)/.99 Georgia;letter-spacing:-.05em;margin:.35em 0}p{color:#a7acb5;max-width:37em}q{font:italic 24px/1.27 Georgia;display:block;margin:1.25em 0}
a,button{color:inherit;text-underline-offset:5px}button{cursor:pointer;background:none;border:1px solid #54575d;font:inherit;padding:.45em 1em;border-radius:100px}button:hover,button:focus{color:#bfe3cc;border-color:currentColor}nav{margin:25px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#bfe3cc}summary{cursor:pointer}section{display:flex;gap:10px;overflow-x:auto;padding:8px 2px}section button{padding:0;border-radius:0;min-width:75px;width:8vw;max-width:120px;opacity:.57}section button[aria-current=true]{outline:2px solid #bfe3cc;opacity:1}
@media(max-width:780px){main{display:block}article{margin:24px 0}footer{flex-wrap:wrap}header{font-size:11px}}
</style><header><b>PYDRAW / NIGHT STUDIES</b><span>PYTHON · CPU</span></header>
<main><a id="art"><img id="hero"></a><article><b id="counter"></b><h1></h1><q></q><p></p><details><summary>Reveal the Python</summary><pre></pre><a href="source.zip">Download the source and replay script</a></details><nav><button id="prev">←</button><a id="print">Open full print</a><button id="next">→</button></nav></article></main>
<section></section><footer><span>Procedural studies · 1024 × 1024</span><a href="prints.json">Prompts &amp; RGB hashes</a></footer>
<script>const items='''+json.dumps(records).replace('</','<\\/')+''';
let i=0;const el=s=>document.querySelector(s);
items.forEach((p,k)=>{const b=document.createElement('button');b.innerHTML='<img src="'+p.file+'" alt="'+p.title+'">';b.onclick=()=>show(k);el('section').append(b)});
function show(n){i=(n+items.length)%items.length;const p=items[i];el('#hero').src=el('#art').href=el('#print').href=p.file;el('#hero').alt=p.recipe.text;el('h1').textContent=p.title;el('q').textContent=p.recipe.text;el('p').textContent=p.note;el('pre').textContent=p.code;el('#counter').textContent=(i+1)+' / '+items.length+'   ·   SEED '+p.recipe.seed;document.querySelectorAll('section button').forEach((b,k)=>b.setAttribute('aria-current',i===k))}
el('#next').onclick=()=>show(i+1);el('#prev').onclick=()=>show(i-1);onkeydown=e=>{if(e.key==='ArrowLeft')show(i-1);if(e.key==='ArrowRight')show(i+1)};show(0)</script></html>''')

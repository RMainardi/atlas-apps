#!/usr/bin/env python3
"""Gera ícones de lançador por produto (cor do app + inicial). Executado uma vez; os PNG ficam no repositório."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parent.parent
cfg=json.loads((ROOT/'atlas.config.json').read_text(encoding='utf-8'))
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SIZES={'xxxhdpi':192}
def icon(color,letter,size,round_):
    S=size*4;im=Image.new('RGBA',(S,S),(0,0,0,0));d=ImageDraw.Draw(im)
    box=(int(S*.04),)*2+(int(S*.96),)*2
    (d.ellipse if round_ else lambda b,fill:d.rounded_rectangle(b,radius=int(S*.22),fill=fill))(box,fill=color)
    d.arc((int(S*.2),int(S*.2),int(S*.8),int(S*.8)),200,340,fill=(255,255,255,90),width=max(2,S//40))
    f=ImageFont.truetype(FONT,int(S*.5));t=letter
    w,h=d.textbbox((0,0),t,font=f)[2:];bb=d.textbbox((0,0),t,font=f)
    d.text(((S-(bb[2]-bb[0]))/2-bb[0],(S-(bb[3]-bb[1]))/2-bb[1]),t,font=f,fill='white')
    return im.resize((size,size),Image.LANCZOS)
for p in cfg['products']:
    for dens,sz in SIZES.items():
        for name,r in (('ic_launcher',False),('ic_launcher_round',True)):
            if p['id'] == 'saude':
                continue  # ícone próprio (pista MR): tools/gen_icon_saude.py
            if p['id'] == 'hub':
                # O Hub tem ícones MR próprios, versionados em app/src/hub.
                # O recurso compartilhado permanece com a identidade ATLAS.
                target = ROOT / f"app/src/main/res/mipmap-{dens}"
                color, letter = '#24323f', 'A'
            else:
                target = ROOT / f"app/src/{p['id']}/res/mipmap-{dens}"
                color, letter = p['color'], p['letter']
            target.mkdir(parents=True, exist_ok=True)
            icon(color, letter, sz, r).save(target / f'{name}.png', optimize=True)
icon('#24323f','A',512,False).save(ROOT/'docs/icone-512.png')
print('ícones gerados')

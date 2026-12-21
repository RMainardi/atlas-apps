#!/usr/bin/env python3
"""Ícone do saúde.ia: pista de atletismo com o sinal do MR. Os PNG gerados ficam no repositório."""
import io
from pathlib import Path
import cairosvg
ROOT = Path(__file__).resolve().parent.parent
def svg(r):
    shape = '<circle cx="96" cy="96" r="92" fill="url(#g)"/>' if r else '<rect x="6" y="6" width="180" height="180" rx="42" fill="url(#g)"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#284a81"/><stop offset="1" stop-color="#0c172c"/></linearGradient></defs>{shape}
<g fill="none" transform="rotate(-24 96 96)"><path d="M96 132H110A36 36 0 0 0 110 60H82A36 36 0 0 0 82 132Z" stroke="#1a2c50" stroke-width="30"/>
<path d="M96 147H110A51 51 0 0 0 110 45H82A51 51 0 0 0 82 147Z M96 117H110A21 21 0 0 0 110 75H82A21 21 0 0 0 82 117Z" stroke="#7fa3e0" stroke-width="2.4"/>
<path d="M96 132H110A36 36 0 0 0 110 60H82A36 36 0 0 0 55 72" stroke="#7cf3e3" stroke-width="13" stroke-linecap="round"/><circle cx="55" cy="72" r="11" fill="#fff"/></g></svg>'''
d = ROOT / 'app/src/saude/res/mipmap-xxxhdpi'
for name, r in (('ic_launcher', False), ('ic_launcher_round', True)):
    cairosvg.svg2png(svg(r).encode(), write_to=str(d / f'{name}.png'), output_width=192, output_height=192)
cairosvg.svg2png(svg(False).encode(), write_to=str(ROOT / 'docs/icone-saude-512.png'), output_width=512, output_height=512)
print('ícone do saúde.ia gerado')

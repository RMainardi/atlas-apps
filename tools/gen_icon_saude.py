#!/usr/bin/env python3
"""Ícone do RUN by MR: R em forma de pista, com o ponto rosa. Os PNG gerados ficam no repositório."""
import io
from pathlib import Path
import cairosvg
ROOT = Path(__file__).resolve().parent.parent
R = '<g fill="none" stroke-linejoin="round" transform="translate(58 0) skewX(-12)"><path stroke="#d7ff3f" stroke-width="100" d="M168 404V108h112c118 0 118 164 0 164H168m118 0l92 132"/><path stroke="#3d0f8f" stroke-width="26" d="M168 404V108h112c118 0 118 164 0 164H168m118 0l92 132"/></g><circle cx="404" cy="404" r="40" fill="#ff4fa3"/>'
def svg(r):
    if r:
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><circle cx="256" cy="256" r="246" fill="#3d0f8f"/><g transform="translate(61 61) scale(.76)">{R}</g></svg>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect x="16" y="16" width="480" height="480" rx="112" fill="#3d0f8f"/><g transform="translate(26 26) scale(.9)">{R}</g></svg>'
d = ROOT / 'app/src/saude/res/mipmap-xxxhdpi'
for name, r in (('ic_launcher', False), ('ic_launcher_round', True)):
    cairosvg.svg2png(svg(r).encode(), write_to=str(d / f'{name}.png'), output_width=192, output_height=192)
cairosvg.svg2png(svg(False).encode(), write_to=str(ROOT / 'docs/icone-saude-512.png'), output_width=512, output_height=512)
print('ícone do RUN by MR gerado')

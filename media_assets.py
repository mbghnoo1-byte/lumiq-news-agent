"""Deterministic SVG plates with no external dependencies or network calls."""
from pathlib import Path
from xml.sax.saxutils import escape

PALETTES={'sports':('#E11D48','#30111e'),'science':('#00E5D1','#102c33'),'ai':('#00E5D1','#10232c')}

def prepare(domain='science',count=6):
    out=Path('public/plates');out.mkdir(parents=True,exist_ok=True)
    accent,shadow=PALETTES.get(domain,PALETTES['science'])
    files=[]
    for i in range(count):
        path=out/f'{domain}_{i}.svg'
        if not path.exists():
            circles=''.join(f'<circle cx="{250+(j*163+i*47)%780}" cy="{200+(j*277)%1480}" r="{90+j*55}" fill="none" stroke="{accent}" stroke-opacity="{.08+j*.025}" stroke-width="{2+j}"/>' for j in range(8))
            bars=''.join(f'<path d="M{j*120-100} 1920 L{j*120+500} 0" stroke="{accent}" stroke-opacity=".09" stroke-width="3"/>' for j in range(12))
            svg=f'<svg xmlns="http://<scrubbed-url-domain>/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><defs><radialGradient id="g"><stop stop-color="{shadow}"/><stop offset="1" stop-color="#06070A"/></radialGradient></defs><rect width="1080" height="1920" fill="url(#g)"/>{bars}{circles}<path d="M80 1470 Q540 {650+i*65} 1000 490" stroke="{accent}" stroke-width="8" stroke-opacity=".35" fill="none"/></svg>'
            path.write_text(svg,encoding='utf8')
        files.append(f'plates/{path.name}')
    return files

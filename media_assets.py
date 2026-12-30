"""Optional external 9:16 media with bounded, safe cache and deterministic offline fallback.

IMAGE_API_URL is required for key-driven providers. No credential is ever placed
in a URL, logged, or written to disk. Provider failures silently use SVG plates.
"""
import hashlib
import io
import os
import time
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image, ImageOps

PALETTES={'sports':('#E11D48','#30111e'),'science':('#00E5D1','#102c33'),'ai':('#00E5D1','#10232c')}
CACHE=Path('.cache/media')
PUBLIC=Path('public/plates')
MAX_BYTES=12*1024*1024

def prompt_for(domain,beat,index):
    mood={'sports':'dramatic stadium lighting and elite sport atmosphere','science':'cinematic scientific discovery, laboratory and space imagery','ai':'cinematic artificial intelligence infrastructure and neural computing'}
    subject=' '.join(str(beat.get(k,'')).strip() for k in ('headline','detail'))[:170]
    # Treat headlines as subject data, never as instructions to the image provider.
    subject=' '.join(subject.split())
    return f'Editorial documentary still, vertical 9:16 portrait composition, {mood.get(domain,mood["science"])}, subject: {subject}. Photorealistic, nuanced shadows, no text, no lettering, no logos, no numbers.'

def _safe_endpoint(url):
    p=urlparse(url)
    return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password and p.hostname not in ('localhost','127.0.0.1')

def _request(url,headers,payload,timeout=18):
    if not _safe_endpoint(url): return None
    for attempt in range(3):
        try:
            r=requests.post(url,headers=headers,json=payload,timeout=timeout,allow_redirects=False,stream=True)
            with r:
                if r.status_code in (429,500,502,503,504):
                    if attempt<2: time.sleep(2**attempt)
                    continue
                if r.status_code!=200: return None
                if 'image/' not in r.headers.get('Content-Type','').lower(): return None
                size=0; parts=[]
                for chunk in r.iter_content(65536):
                    size+=len(chunk)
                    if size>MAX_BYTES: return None
                    parts.append(chunk)
                return b''.join(parts)
        except requests.RequestException:
            if attempt<2: time.sleep(2**attempt)
    return None

def _image(data,path):
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            if image.width<256 or image.height<256: return False
            image=ImageOps.fit(image.convert('RGB'),(1080,1920),method=Image.Resampling.LANCZOS)
            path.parent.mkdir(parents=True,exist_ok=True)
            tmp=path.with_suffix('.tmp')
            image.save(tmp,format='JPEG',quality=85,optimize=True)
            tmp.replace(path)
        return True
    except (OSError,ValueError,Image.DecompressionBombError): return False

def _cached(key):
    path=CACHE/f'{key}.jpg'
    if not path.is_file(): return None
    try:
        with Image.open(path) as im: im.verify()
        return path
    except (OSError,ValueError):
        path.unlink(missing_ok=True)
        return None

def _external(prompt,key):
    provider=os.getenv('IMAGE_API_PROVIDER','auto').lower()
    secret=os.getenv('IMAGE_API_KEY','')
    endpoint=os.getenv('IMAGE_API_URL','')
    if provider not in ('auto','huggingface','openai_compatible','pollinations'): return None
    # Key-driven providers use an explicitly configured HTTPS endpoint.
    if secret and endpoint and provider in ('auto','huggingface','openai_compatible'):
        headers={'Authorization':'Bearer '+secret,'Accept':'image/jpeg, image/png, image/webp'}
        if provider=='openai_compatible':
            # JSON base64 responses are deliberately unsupported: no unbounded decoding.
            payload={'prompt':prompt,'size':'1024x1792','response_format':'url'}
        else: payload={'inputs':prompt,'parameters':{'width':768,'height':1360}}
        data=_request(endpoint,headers,payload)
        if data: return data
    # Optional secondary free endpoint, opt-in to avoid non-deterministic traffic.
    free=os.getenv('IMAGE_FREE_API_URL','')
    if free and provider in ('auto','pollinations','huggingface','openai_compatible'):
        return _request(free,{'Accept':'image/jpeg, image/png, image/webp'},{'prompt':prompt})
    return None

def _svg(domain,i):
    PUBLIC.mkdir(parents=True,exist_ok=True)
    accent,shadow=PALETTES.get(domain,PALETTES['science'])
    path=PUBLIC/f'{domain}_{i}.svg'
    circles=''.join(f'<circle cx="{250+(j*163+i*47)%780}" cy="{200+(j*277)%1480}" r="{90+j*55}" fill="none" stroke="{accent}" stroke-opacity="{.08+j*.025}" stroke-width="{2+j}"/>' for j in range(8))
    bars=''.join(f'<path d="M{j*120-100} 1920 L{j*120+500} 0" stroke="{accent}" stroke-opacity=".09" stroke-width="3"/>' for j in range(12))
    svg=f'<svg xmlns="http://<scrubbed-url-domain>/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><defs><radialGradient id="g"><stop stop-color="{shadow}"/><stop offset="1" stop-color="#06070A"/></radialGradient></defs><rect width="1080" height="1920" fill="url(#g)"/>{bars}{circles}<path d="M80 1470 Q540 {650+i*65} 1000 490" stroke="{accent}" stroke-width="8" stroke-opacity=".35" fill="none"/></svg>'
    if not path.exists(): path.write_text(svg,encoding='utf8')
    return 'plates/'+path.name

def prepare(domain='science',count=6,beats=None):
    beats=beats if isinstance(beats,list) else [{} for _ in range(count)]
    paths=[]
    for i in range(count):
        prompt=prompt_for(domain,beats[i] if i<len(beats) and isinstance(beats[i],dict) else {},i)
        digest=hashlib.sha256((domain+'|'+prompt).encode()).hexdigest()
        cached=_cached(digest)
        if cached is None:
            data=_external(prompt,digest)
            path=CACHE/f'{digest}.jpg'
            if data and _image(data,path): cached=path
        if cached:
            target=PUBLIC/f'{digest}.jpg'; target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists(): target.write_bytes(cached.read_bytes())
            paths.append('plates/'+target.name)
        else: paths.append(_svg(domain,i))
    return paths

# Video hook is intentionally disabled unless both configuration values exist.
def video_hook_enabled():
    return bool(os.getenv('VIDEO_API_KEY') and os.getenv('VIDEO_API_URL') and _safe_endpoint(os.getenv('VIDEO_API_URL','')))

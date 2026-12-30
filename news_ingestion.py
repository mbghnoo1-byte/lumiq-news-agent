"""High-signal, source-attributed sports/science/AI RSS intake."""
import hashlib
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import feedparser
import requests

FEEDS = {
    'sports': ['https://<scrubbed-url-domain>/espn/rss/news', 'https://<scrubbed-url-domain>/sport/rss'],
    'science': ['https://<scrubbed-url-domain>/feed/', 'https://<scrubbed-url-domain>/rss/top/science.xml'],
    'ai': ['https://<scrubbed-url-domain>/technology/ai/rss/', 'https://<scrubbed-url-domain>/blog/feed.xml'],
}
KEYWORDS = {
    'sports': ('final','championship','world cup','olympic','transfer','record','tournament','fifa','uefa','league'),
    'science': ('discovery','study','research','mission','launch','trial','peer-reviewed','breakthrough','climate'),
    'ai': ('model','benchmark','safety','release','open source','open-weight','inference','training','regulation'),
}
NEGATIVE = ('rumor','rumour','unconfirmed','opinion','quiz','shopping','predicted','may sign','reportedly')
TTL = 60 * 60 * 24 * 45

def normalize_url(url):
    p = urlsplit(url)
    q = urlencode(sorted((k,v) for k,v in parse_qsl(p.query) if not k.lower().startswith(('utm_','fbclid','gclid'))))
    return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path.rstrip('/'),q,''))

def fingerprint(text):
    tokens = re.findall(r'\w+', text.lower())
    if not tokens: return 0
    weights = [0]*64
    for token in set(tokens):
        value = int.from_bytes(hashlib.sha256(token.encode()).digest()[:8],'big')
        for bit in range(64): weights[bit] += 1 if value & (1<<bit) else -1
    return sum(1<<bit for bit,weight in enumerate(weights) if weight>0)

def similar(a,b): return (a^b).bit_count() <= 7

def score(item):
    text = (item['title']+' '+item.get('summary','')).lower()
    matches = sum(term in text for term in KEYWORDS[item['domain']])
    if any(term in text for term in NEGATIVE): return 0
    return min(100, 25 + 15*min(matches,3) + (10 if len(item.get('summary',''))>140 else 0) + (10 if item.get('source') else 0))

def load_seen(path='seen.json'):
    try: raw=json.loads(Path(path).read_text(encoding='utf8'))
    except (OSError,ValueError): return []
    if not isinstance(raw,list): return []
    now=time.time()
    return [x for x in raw if isinstance(x,dict) and now-float(x.get('timestamp',now))<TTL]

def collect(seen_path='seen.json', threshold=65):
    seen=load_seen(seen_path); candidates=[]
    for domain,urls in FEEDS.items():
        for url in urls:
            try:
                response=requests.get(url,timeout=7,headers={'User-Agent':'LUMIQ/4.0'})
                response.raise_for_status()
                feed=feedparser.parse(response.content)
            except (requests.RequestException,ValueError): continue
            for entry in feed.entries[:12]:
                link=normalize_url(entry.get('link',''))
                title=re.sub('<[^>]+>',' ',entry.get('title','')).strip()
                if not link.startswith('https://') or not title: continue
                item=dict(id=link,link=link,title=title,description=re.sub('<[^>]+>',' ',entry.get('summary',''))[:650],source=feed.feed.get('title',urlsplit(url).netloc),domain=domain)
                item['summary']=item['description']; item['fingerprint']=fingerprint(title)
                item['score']=score(item)
                if item['score']<threshold: continue
                if any(x.get('url')==link or similar(int(x.get('fingerprint',-1)),item['fingerprint']) for x in seen+candidates): continue
                item['url']=link; candidates.append(item)
    return sorted(candidates,key=lambda x:x['score'],reverse=True)

def mark_seen(item,path='seen.json'):
    seen=load_seen(path)
    seen.append(dict(url=item['link'],fingerprint=fingerprint(item['title']),timestamp=time.time()))
    Path(path).write_text(json.dumps(seen[-300:],ensure_ascii=False,indent=2)+'\n',encoding='utf8')

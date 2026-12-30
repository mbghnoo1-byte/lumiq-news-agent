import os
import math
import subprocess
from pathlib import Path
from urllib.parse import urlunsplit
import requests

def main():
    token=os.getenv('TELEGRAM_BOT_TOKEN','').strip()
    chat=os.getenv('TELEGRAM_CHAT_ID','').strip()
    if not token or not chat: raise SystemExit('Telegram credentials missing')
    url=urlunsplit(('https','api.telegram.org','/bot'+token+'/sendVideo','',''))
    duration=math.ceil(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1','out/video.mp4'],text=True)))
    try:
        with open('out/video.mp4','rb') as video, open('out/thumb.jpg','rb') as thumb:
            r=requests.post(url,data=dict(chat_id=chat,caption=Path('out/caption.txt').read_text(encoding='utf8'),width=1080,height=1920,duration=duration,supports_streaming='true'),files=dict(video=('video.mp4',video,'video/mp4'),thumbnail=('thumb.jpg',thumb,'image/jpeg')),timeout=120)
        if not r.ok or r.json().get('ok') is not True: raise SystemExit(f'Telegram HTTP {r.status_code}')
    except (requests.RequestException,ValueError): raise SystemExit('Telegram transport or response failure') from None
    from mark_delivered import p
    print('Telegram delivered')

if __name__=='__main__': main()

import asyncio
import html
import json
import math
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import edge_tts
import numpy as np
import requests

FPS = 30
PUBLIC = Path('public')
OUT = Path('out')
RSS = 'https://<scrubbed-url-domain>/rss/search?q=%D8%B9%D9%84%D9%88%D9%85+%D8%AA%D9%82%D9%86%D9%8A%D8%A9&hl=ar&gl=EG&ceid=EG:ar'
LAYOUTS = ('hook', 'stat', 'timeline', 'comparison', 'highlight', 'outro')
ICONS = ('spark', 'brain', 'globe', 'atom', 'radar', 'bolt', 'shield', 'chart', 'clock')


def output(key, value):
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf8') as f:
            f.write(f'{key}={value}\n')
    else:
        print(f'{key}={value}')


def clean(text):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', ' ', html.unescape(str(text or '')))).strip()


def words(text, limit):
    return ' '.join(clean(text).split()[:limit])


def probe(path):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(path)], text=True).strip())


def run(args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)


def news_item():
    if os.getenv('TEST_MODE', '').lower() == 'true':
        return {'id': 'test-v3', 'title': 'تجربة توضيحية عن رحلة الضوء', 'description': 'مثال تعليمي غير خبري: الضوء يقطع نحو 300000 كيلومتر في الثانية في الفراغ. تستغرق الإشارة الضوئية من الأرض إلى القمر نحو 1.3 ثانية في اتجاه واحد، وتستغرق من الشمس إلى الأرض نحو 8 دقائق و20 ثانية. هذه أرقام تقريبية تستخدم لاختبار الرسوم.', 'source': 'LUMIQ اختبار تعليمي', 'link': ''}
    seen = json.loads(Path('seen.json').read_text(encoding='utf8')) if Path('seen.json').exists() else []
    r = requests.get(os.getenv('RSS_URL', RSS), timeout=25)
    r.raise_for_status()
    for item in ET.fromstring(r.content).findall('.//item'):
        link = (item.findtext('link') or '').strip()
        if not link or link in seen:
            continue
        title = clean(item.findtext('title'))
        desc = clean(item.findtext('description'))
        source = clean(item.findtext('source')) or 'أخبار العلوم'
        if len(desc) < 100 or desc.lower() in title.lower() or title.lower() in desc.lower():
            try:
                article = requests.get(link, timeout=6, headers={'User-Agent': 'Mozilla/5.0'}, allow_redirects=True)
                article.raise_for_status()
                body = re.sub(r'(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>', ' ', article.text[:250000])
                text = clean(body)
                if len(text) > 160:
                    desc = text[:900]
                else:
                    desc = ''
            except requests.RequestException:
                desc = ''
        return {'id': link, 'title': title, 'description': desc[:900], 'source': source, 'link': link}
    return None


def gemini_text(data):
    if data.get('status') in ('failed', 'cancelled', 'error'):
        raise ValueError('Gemini interaction did not complete')
    found = []
    def visit(x):
        if isinstance(x, dict):
            if x.get('type') == 'thought':
                return
            if isinstance(x.get('text'), str):
                found.append(x['text'])
            for v in x.values():
                if isinstance(v, (list, dict)):
                    visit(v)
        elif isinstance(x, list):
            for v in x:
                visit(v)
    visit(data.get('steps', data.get('outputs', [])))
    for text in reversed(found):
        if '"beats"' in text:
            return re.sub(r'^```(?:json)?\s*|\s*```$', '', text.strip())
    raise ValueError(f'Gemini response missing beats; keys={list(data)}')


def ask_gemini(news):
    key = os.getenv('GEMINI_API_KEY', '').strip()
    if not key:
        raise RuntimeError('GEMINI_API_KEY is required unless REUSE_PROPS=true')
    models = [os.getenv('GEMINI_MODEL', 'gemini-4-hydrogen')] + [s.strip() for s in os.getenv('GEMINI_FALLBACK_MODELS', '').split(',') if s.strip()]
    prompt = f'''أنت محرر وثائقي عربي. أرجع JSON فقط بمفتاح beats: مصفوفة 5 إلى 6 لقطات، مجموع ttsText بين 50 و70 كلمة. أول لقطة hook بخطاف خلال ثانيتين وآخر لقطة outro. بلا حقائق أو أرقام غير موثقة في المادة. إن كان الوصف فارغاً التزم بالعنوان والمصدر فقط. لا تستخدم stat دون رقم مثبت حرفياً في المادة. كل لقطة: layout من {LAYOUTS}، icon من {ICONS}، kicker من 1-2 كلمة، headline من 3-6 كلمات، detail حتى 9 كلمات، ttsText كلام طبيعي بأرقام مكتوبة لفظياً وتشكيل خفيف وفواصل، displayText مطابق بالمعنى بلا تشكيل وبأرقام 0-9، metric لstat بالشكل numericValue/prefix/suffix/displayText/label، items لtimeline من 2-3 عناصر marker/text ولcomparison عنصران label/value/score من 0 إلى 100. لا تكرر layout متتالياً. لا رموز تعبيرية.
العنوان: {news['title']}
المصدر: {news['source']}
المادة: {news['description']}'''
    for model in models:
        for attempt in range(4):
            try:
                response = requests.post('https://<scrubbed-url-domain>/v1beta/interactions', headers={'x-goog-api-key': key, 'Content-Type': 'application/json'}, json={'model': model, 'input': prompt}, timeout=180)
                print(f'Gemini HTTP {response.status_code}')
                if response.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(2 ** attempt * 5)
                    continue
                if not response.ok:
                    break
                data = response.json()
                print(f'Gemini response keys: {list(data)}')
                return json.loads(gemini_text(data))
            except requests.exceptions.ReadTimeout:
                if attempt < 3:
                    time.sleep(2 ** attempt * 5)
                    continue
            except (ValueError, KeyError) as exc:
                print(f'Gemini parsing error: {type(exc).__name__}')
                break
    raise RuntimeError('Gemini generation failed for configured models')


def sanitize(data, news):
    raw = data.get('beats')
    if not isinstance(raw, list) or len(raw) not in (5, 6):
        raise ValueError('Expected 5-6 beats')
    beats = []
    verified = news['title'] + ' ' + news['description']
    for i, beat in enumerate(raw):
        if not isinstance(beat, dict):
            raise ValueError('Invalid beat')
        layout = beat.get('layout') if beat.get('layout') in LAYOUTS else 'highlight'
        if i == 0:
            layout = 'hook'
        if i == len(raw) - 1:
            layout = 'outro'
        metric = beat.get('metric') if isinstance(beat.get('metric'), dict) else {}
        if layout == 'stat':
            display = str(metric.get('displayText', ''))
            digits = re.findall(r'\d+(?:[.,]\d+)?', display)
            if not digits or not any(d in verified for d in digits):
                layout = 'highlight'
                metric = {}
            else:
                try:
                    numeric = metric.get('numericValue')
                    metric['numericValue'] = float(numeric) if numeric is not None and math.isfinite(float(numeric)) else None
                except (ValueError, TypeError):
                    metric['numericValue'] = None
        if beats and layout == beats[-1]['layout']:
            layout = 'highlight' if layout != 'highlight' else 'timeline'
        items = beat.get('items') if isinstance(beat.get('items'), list) else []
        if layout == 'comparison':
            if len(items) != 2:
                layout = 'highlight'
            else:
                items = [{'label': words(x.get('label', ''), 3), 'value': words(x.get('value', ''), 4), 'score': max(0, min(100, float(x.get('score', 0) or 0)))} for x in items if isinstance(x, dict)]
                if len(items) != 2:
                    layout = 'highlight'
        if layout == 'timeline':
            items = [{'marker': words(x.get('marker', ''), 3), 'text': words(x.get('text', ''), 7)} for x in items[:3] if isinstance(x, dict)]
            if len(items) < 2:
                layout = 'highlight'
        tts = words(beat.get('ttsText', ''), 20)
        if not tts:
            raise ValueError('Empty narration beat')
        beats.append({'layout': layout, 'icon': beat.get('icon') if beat.get('icon') in ICONS else 'spark', 'kicker': words(beat.get('kicker', ''), 2), 'headline': words(beat.get('headline', ''), 6), 'detail': words(beat.get('detail', ''), 9), 'ttsText': tts, 'displayText': words(beat.get('displayText') or tts, 20), 'metric': metric, 'items': items})
    return beats


async def synthesize(beats, voice):
    for i, beat in enumerate(beats):
        path = PUBLIC / f'beat_{i}.mp3'
        boundaries = []
        with path.open('wb') as stream:
            async for chunk in edge_tts.Communicate(beat['ttsText'], voice=voice, rate='+0%').stream():
                if chunk['type'] == 'audio':
                    stream.write(chunk['data'])
                elif chunk['type'] == 'WordBoundary':
                    boundaries.append({'text': chunk.get('text', ''), 'offset': chunk.get('offset', 0) / 10000000, 'duration': chunk.get('duration', 0) / 10000000})
        beat['wordTimings'] = boundaries


def make_audio(beats):
    voice = os.getenv('EDGE_VOICE', 'ar-SA-HamedNeural').strip() or 'ar-SA-HamedNeural'
    provider = os.getenv('TTS_PROVIDER', 'auto').lower()
    if provider not in ('auto', 'gemini', 'edge'):
        raise ValueError('Invalid TTS_PROVIDER')
    # Edge is the verified zero-cost fallback. Never guess a Gemini TTS model.
    if provider == 'gemini':
        print('No verified Gemini TTS model configured; falling back to Edge')
    asyncio.run(synthesize(beats, voice))
    start = 0
    concat = []
    for i, beat in enumerate(beats):
        path = PUBLIC / f'beat_{i}.mp3'
        duration = probe(path)
        beat['startFrame'] = round(start * FPS)
        beat['durationInFrames'] = max(1, round((duration + (0.21 if i < len(beats)-1 else 0.9)) * FPS))
        beat['wordTimings'] = [{'text': x['text'], 'startFrame': beat['startFrame'] + round(x['offset'] * FPS), 'durationInFrames': max(1, round(x['duration'] * FPS))} for x in beat['wordTimings']]
        wav = PUBLIC / f'beat_{i}.wav'
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(path), '-af', 'aresample=48000,apad=pad_dur=0.21', '-ar', '48000', '-ac', '2', str(wav)])
        concat.append(f"file '{wav.resolve()}'")
        start += duration + 0.21
    listing = OUT / 'concat.txt'
    listing.write_text('\n'.join(concat), encoding='utf8')
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-af', 'highpass=f=85,equalizer=f=200:t=q:w=1:g=2,equalizer=f=3200:t=q:w=1:g=2,acompressor=threshold=-18dB:ratio=2:attack=10:release=120', '-ar', '48000', '-ac', '2', str(PUBLIC / 'voice.wav')])
    duration = probe(PUBLIC / 'voice.wav') + 0.9
    sample_rate = 48000
    count = int(duration * sample_rate)
    t = np.arange(count, dtype=np.float32) / sample_rate
    bed = (np.sin(2*np.pi*55*t) + 0.4*np.sin(2*np.pi*82.41*t)) * 0.012 * (0.8 + 0.2*np.sin(2*np.pi*0.07*t))
    envelope = np.minimum(1, t/1.2) * np.minimum(1, (duration-t)/1.2)
    bed *= np.clip(envelope, 0, 1)
    for j, beat in enumerate(beats):
        at = int(beat['startFrame']/FPS*sample_rate)
        n = min(int(.26*sample_rate), count-at)
        if n > 0:
            x = np.arange(n, dtype=np.float32)/sample_rate
            rng = np.random.default_rng(j)
            noise = rng.standard_normal(n).astype(np.float32)
            smooth = np.convolve(noise, np.ones(25, dtype=np.float32)/25, mode='same')
            bed[at:at+n] += smooth * np.sin(np.pi*x/.26) * .014
        if j in (0, len(beats)-1):
            n = min(int(.45*sample_rate), count-at)
            x = np.arange(n, dtype=np.float32)/sample_rate
            bed[at:at+n] += np.sin(2*np.pi*(115*x - 79*x*x/(2*.45))) * np.exp(-9*x) * .07
    import wave
    with wave.open(str(PUBLIC / 'bed.wav'), 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(sample_rate)
        stereo = np.repeat(np.clip(bed, -.99, .99)[:, None], 2, axis=1)
        f.writeframes((stereo*32767).astype('<i2').tobytes())
    mixed = PUBLIC / 'pre_mix.wav'
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(PUBLIC/'bed.wav'), '-i', str(PUBLIC/'voice.wav'), '-filter_complex', '[0:a][1:a]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=250[duck];[duck][1:a]amix=inputs=2:duration=longest:normalize=0[m]', '-map', '[m]', '-ar', '48000', '-ac', '2', str(mixed)])
    first = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(mixed), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
    match = re.search(r'\{\s*"input_i".*?\}', first.stderr, re.S)
    filters = 'loudnorm=I=-14:TP=-1.5:LRA=7'
    if match:
        measurements = json.loads(match.group())
        filters += ':measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true'.format(**measurements)
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(mixed), '-af', filters, '-ar', '48000', '-ac', '2', '-codec:a', 'libmp3lame', '-b:a', '192k', str(PUBLIC/'audio_mix.mp3')])
    return round((probe(PUBLIC/'audio_mix.mp3') + .9)*FPS)


def main():
    PUBLIC.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    if os.getenv('REUSE_PROPS', '').lower() == 'true':
        if not (PUBLIC/'props.json').exists() or not (PUBLIC/'audio_mix.mp3').exists():
            raise RuntimeError('REUSE_PROPS requires existing props.json and audio_mix.mp3')
        output('has_news', 'true')
        return
    news = news_item()
    if not news:
        output('has_news', 'false')
        return
    beats = sanitize(ask_gemini(news), news)
    duration = make_audio(beats)
    props = {'channelName': 'LUMIQ', 'source': news['source'], 'fps': FPS, 'durationInFrames': duration, 'beats': beats}
    (PUBLIC/'props.json').write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding='utf8')
    (OUT/'caption.txt').write_text((news['title'] + '\nالمصدر: ' + news['source'] + '\n' + news['link'])[:980], encoding='utf8')
    if os.getenv('TEST_MODE', '').lower() != 'true':
        path = Path('seen.json')
        seen = json.loads(path.read_text(encoding='utf8')) if path.exists() else []
        path.write_text(json.dumps((seen + [news['id']])[-300:], ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    output('has_news', 'true')
    print(f'Prepared {len(beats)} beats, {duration} frames')


if __name__ == '__main__':
    main()

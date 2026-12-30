import asyncio
import html
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import edge_tts
import requests

DEFAULT_RSS_URL = (
    "https://news.google.com/rss/search?q="
    "%D8%B9%D9%84%D9%88%D9%85+%D8%A3%D9%88+%D8%B0%D9%83%D8%A7%D8%A1+%D8%A7%D8%B5%D8%B7%D9%86%D8%A7%D8%B9%D9%8A"
    "&hl=ar&gl=EG&ceid=EG:ar"
)
SEEN_FILE = Path("seen.json")
PUBLIC_DIR = Path("public")
OUT_DIR = Path("out")
FPS = 30


def set_github_output(key: str, value: str) -> None:
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if gh_output:
        with open(gh_output, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")
    else:
        print(f"[OUTPUT] {key}={value}")


def clean_html(raw_text: str) -> str:
    if not raw_text:
        return ""
    unescaped = html.unescape(raw_text)
    stripped = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", stripped).strip()


def load_seen() -> list[str]:
    if not SEEN_FILE.exists():
        return []
    try:
        data = json.loads(SEEN_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_seen(seen_ids: list[str]) -> None:
    trimmed = seen_ids[-300:]
    SEEN_FILE.write_text(
        json.dumps(trimmed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def fetch_latest_unseen_news(rss_url: str, seen_ids: list[str]) -> dict | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(rss_url, headers=headers, timeout=25)
    resp.raise_for_status()

    root = ET.fromstring(resp.content)
    seen_set = set(seen_ids)

    for item in root.findall(".//item"):
        title = clean_html(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        guid = (item.findtext("guid") or "").strip()
        description = clean_html(item.findtext("description") or "")
        source_el = item.find("source")
        source = clean_html(source_el.text if source_el is not None and source_el.text else "")

        item_id = link or guid
        if not item_id or item_id in seen_set:
            continue

        if not source and " - " in title:
            parts = title.rsplit(" - ", 1)
            title = parts[0].strip()
            source = parts[1].strip()

        return {
            "id": item_id,
            "title": title,
            "description": description,
            "link": link or guid,
            "source": source or "أخبار العلوم والتقنية",
        }

    return None


def get_test_news() -> dict:
    return {
        "id": "test-mode-item",
        "title": "ابتكار نموذج ذكاء اصطناعي جديد يسرّع اكتشاف الأدوية الحيوية",
        "description": (
            "أعلن باحثون في مجال الذكاء الاصطناعي عن تطوير نموذج حاسوبي متقدم "
            "يساعد في تحليل البروتينات المعقدة بدقة عالية، مما يختصر سنوات من "
            "الأبحاث المخبرية في تطوير العلاجات الطبية الحديثة."
        ),
        "link": "https://news.google.com",
        "source": "أخبار العلوم",
    }


def extract_gemini_text(data: dict) -> str:
    def _collect_from_outputs(outputs_list: list) -> list[str]:
        found = []
        for out in outputs_list:
            if isinstance(out, dict):
                if isinstance(out.get("text"), str):
                    found.append(out["text"])
                elif isinstance(out.get("content"), str):
                    found.append(out["content"])
                elif isinstance(out.get("content"), dict):
                    parts = out["content"].get("parts", [])
                    for p in parts:
                        if isinstance(p, dict) and isinstance(p.get("text"), str):
                            found.append(p["text"])
        return found

    # v1beta/interactions response format: top-level 'outputs'
    outputs = data.get("outputs")
    if isinstance(outputs, list):
        texts = _collect_from_outputs(outputs)
        if texts:
            return "\n".join(texts).strip()

    # v1beta/interactions response format: 'steps' list
    steps = data.get("steps")
    if isinstance(steps, list):
        texts = []
        for step in steps:
            if isinstance(step, dict):
                if isinstance(step.get("outputs"), list):
                    texts.extend(_collect_from_outputs(step["outputs"]))
                elif isinstance(step.get("text"), str):
                    texts.append(step["text"])
                elif isinstance(step.get("content"), str):
                    texts.append(step["content"])
        if texts:
            return texts[-1].strip() if len(texts) > 1 else texts[0].strip()

    # Fallback if text is at top-level
    if isinstance(data.get("text"), str):
        return data["text"].strip()

    raise ValueError(f"Unexpected Gemini response structure: keys={list(data.keys())}")


def strip_markdown_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```\s*$", "", cleaned)
    return cleaned.strip()


def call_gemini(news: dict, api_key: str, model: str) -> dict:
    prompt = f"""أنت محرر أخبار علمية وتقنية محترف لصناعة فيديوهات قصيرة (Reels/TikTok).
حوّل الخبر التالي إلى سكريبت فيديو عربي دقيق وجذاب.

القواعد الصارمة:
1. أرجع JSON صالحاً فقط بدون أي نص خارجه وبدون علامات markdown.
2. استخدم الأرقام الإنكليزية (0-9) دائماً في كل الحقول.
3. لا تخترع أي حقائق أو أرقام أو تواريخ غير موجودة في الخبر.
4. الحقول المطلوبة:
   - "badge": وسم قصير من كلمتين فقط (مثل: "علوم وتقنية").
   - "hook": خطاف قوي وجذاب من 5 إلى 8 كلمات فقط.
   - "narration": تعليق صوتي عربي واضح ومشوق من 45 إلى 65 كلمة بدون إيموجي أو رموز أو تنسيق.
   - "scenes": مصفوفة من 3 عناصر بالضبط، كل عنصر يحتوي:
     * "tag": "01" ثم "02" ثم "03"
     * "title": عنوان قصير جداً (2-4 كلمات)
     * "body": جملة واضحة لا تتجاوز 14 كلمة
   - "caption": وصف قصير لتيك توك مع 4 هاشتاغات عربية.

الخبر:
العنوان: {news['title']}
التفاصيل: {news['description']}
المصدر: {news['source']}
"""

    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "input": prompt,
    }

    resp = None
    for attempt in range(1, 3):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=180)
            break
        except requests.exceptions.ReadTimeout:
            if attempt == 2:
                raise
            print(f"Gemini API read timeout on attempt {attempt}, retrying...")
    if not resp.ok:
        raise RuntimeError(
            f"Gemini API request failed with status {resp.status_code}: {resp.text[:500]}"
        )

    raw_text = extract_gemini_text(resp.json())
    json_text = strip_markdown_fences(raw_text)
    parsed = json.loads(json_text)

    required_keys = ["badge", "hook", "narration", "scenes", "caption"]
    for k in required_keys:
        if k not in parsed or not parsed[k]:
            raise ValueError(f"Missing or empty key in Gemini JSON: {k}")

    if not isinstance(parsed["scenes"], list) or len(parsed["scenes"]) != 3:
        raise ValueError("Gemini JSON 'scenes' must be a list of exactly 3 items")

    return parsed


async def _synthesize_edge_tts(text: str, voice: str, output_path: Path) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+6%")
    await communicate.save(str(output_path))


def generate_voiceover(text: str, voice: str, output_path: Path) -> None:
    last_err = None
    for attempt in range(1, 4):
        try:
            asyncio.run(_synthesize_edge_tts(text, voice, output_path))
            if output_path.exists() and output_path.stat().st_size > 0:
                return
        except Exception as exc:
            last_err = exc
            print(f"edge-tts attempt {attempt} failed: {exc}")
            if attempt < 3:
                time.sleep(2)
    raise RuntimeError(f"edge-tts failed after 3 attempts: {last_err}")


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def main() -> None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is required.", file=sys.stderr)
        sys.exit(1)

    gemini_model = os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen").strip() or "gemini-4-hydrogen"
    rss_url = os.environ.get("RSS_URL", DEFAULT_RSS_URL).strip() or DEFAULT_RSS_URL
    channel_name = os.environ.get("CHANNEL_NAME", "LUMIQ").strip() or "LUMIQ"
    edge_voice = os.environ.get("EDGE_VOICE", "ar-SA-HamedNeural").strip() or "ar-SA-HamedNeural"
    test_mode = os.environ.get("TEST_MODE", "false").strip().lower() == "true"

    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    seen_ids = load_seen()

    if test_mode:
        print("Running in TEST_MODE=true")
        news = get_test_news()
    else:
        news = fetch_latest_unseen_news(rss_url, seen_ids)
        if not news:
            print("No new unseen news found.")
            set_github_output("has_news", "false")
            sys.exit(0)

    print(f"Processing news: {news['title']}")
    script_data = call_gemini(news, api_key, gemini_model)

    voice_path = PUBLIC_DIR / "voice.mp3"
    generate_voiceover(script_data["narration"], edge_voice, voice_path)

    audio_duration = get_audio_duration(voice_path)
    total_frames = max(int(round((audio_duration + 1.2) * FPS)), 180)

    hook_frames = max(75, min(115, int(round(total_frames * 0.22))))
    remaining_frames = total_frames - hook_frames
    scene_base = remaining_frames // 3
    scene_durations = [
        scene_base,
        scene_base,
        remaining_frames - (scene_base * 2),
    ]

    props = {
        "channelName": channel_name,
        "badge": script_data["badge"],
        "hook": script_data["hook"],
        "scenes": script_data["scenes"],
        "source": news["source"],
        "fps": FPS,
        "durationInFrames": total_frames,
        "hookFrames": hook_frames,
        "sceneDurations": scene_durations,
    }

    (PUBLIC_DIR / "props.json").write_text(
        json.dumps(props, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    caption_full = (
        f"{script_data['caption']}\n\n"
        f"المصدر: {news['source']}\n"
        f"{news['link']}"
    )
    if len(caption_full) > 980:
        caption_full = caption_full[:977] + "..."
    (OUT_DIR / "caption.txt").write_text(caption_full, encoding="utf-8")

    if not test_mode:
        seen_ids.append(news["id"])
        save_seen(seen_ids)

    set_github_output("has_news", "true")
    print(f"Prepared props.json (durationInFrames={total_frames}, audio={audio_duration:.2f}s)")


if __name__ == "__main__":
    main()

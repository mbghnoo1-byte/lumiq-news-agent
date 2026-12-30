"""Update dedup history only after successful Telegram sendVideo."""
import json
from pathlib import Path
from news_ingestion import mark_seen
p=Path('out/story.json')
if p.exists():
    story=json.loads(p.read_text(encoding='utf8'))
    mark_seen(story)

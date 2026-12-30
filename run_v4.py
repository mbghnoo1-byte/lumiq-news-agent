"""v4 entrypoint: curate high-signal news before beat-first production."""
import json
import os
import sys
from pathlib import Path
import fetch_and_prepare as pipeline
from news_ingestion import collect

def main():
    if os.getenv('TEST_MODE','').lower()=='true' or os.getenv('REUSE_PROPS','').lower()=='true':
        pipeline.main(); return
    items=collect(threshold=int(os.getenv('NEWS_SCORE_THRESHOLD','65')))
    if not items:
        pipeline.output('has_news','false')
        print('No high-signal story available')
        return
    story=items[0]
    pipeline.news_item=lambda:story
    # The base pipeline only writes seen.json when TEST_MODE is false.
    # Restore its pre-run state until Telegram delivery succeeds.
    seen=Path('seen.json')
    before=seen.read_bytes() if seen.exists() else None
    try:
        pipeline.main()
    finally:
        if before is None: seen.unlink(missing_ok=True)
        else: seen.write_bytes(before)
    Path('out/story.json').write_text(json.dumps({'id':story['id'],'title':story['title'],'link':story['link']},ensure_ascii=False),encoding='utf8')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('v4 preparation failed:',type(exc).__name__,file=sys.stderr); sys.exit(1)

"""One-story editorial runner with deterministic media fallback."""
import json
import os
import sys
from pathlib import Path
import fetch_and_prepare as pipeline
from news_ingestion import collect
from media_assets import prepare

def main():
    test=os.getenv('TEST_MODE','').lower()=='true'
    reuse=os.getenv('REUSE_PROPS','').lower()=='true'
    if reuse:
        pipeline.main(); return
    story=None
    if not test:
        items=collect(threshold=int(os.getenv('NEWS_SCORE_THRESHOLD','65')))
        if not items:
            pipeline.output('has_news','false'); return
        story=items[0]
        pipeline.news_item=lambda:story
    seen=Path('seen.json'); before=seen.read_bytes() if seen.exists() else None
    try: pipeline.main()
    finally:
        if not test:
            if before is None: seen.unlink(missing_ok=True)
            else: seen.write_bytes(before)
    props_path=Path('public/props.json')
    if not props_path.exists(): return
    props=json.loads(props_path.read_text(encoding='utf8'))
    domain=story['domain'] if story else 'science'
    props['domain']=domain
    props['plates']=prepare(domain,len(props.get('beats',[])),props.get('beats',[]))
    props_path.write_text(json.dumps(props,ensure_ascii=False,allow_nan=False),encoding='utf8')
    if story: Path('out/story.json').write_text(json.dumps({'id':story['id'],'title':story['title'],'link':story['link']},ensure_ascii=False),encoding='utf8')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('Media preparation failed:',type(exc).__name__,file=sys.stderr);sys.exit(1)

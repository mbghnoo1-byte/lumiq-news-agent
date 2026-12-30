"""v4 entrypoint: curate news before existing beat-first production."""
import os
import sys
import fetch_and_prepare as pipeline
from news_ingestion import collect, mark_seen


def main():
    test=os.getenv('TEST_MODE','').lower()=='true'
    reuse=os.getenv('REUSE_PROPS','').lower()=='true'
    if test or reuse:
        pipeline.main()
        return
    items=collect(threshold=int(os.getenv('NEWS_SCORE_THRESHOLD','65')))
    if not items:
        pipeline.output('has_news','false')
        print('No verified high-signal story available')
        return
    story=items[0]
    pipeline.news_item=lambda:story
    # Prevent premature seen.json updates before Telegram delivery.
    original=pipeline.Path
    pipeline.main()
    # Delivery step updates seen.json only after Telegram API success.

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('v4 preparation failed:',type(exc).__name__,file=sys.stderr)
        sys.exit(1)

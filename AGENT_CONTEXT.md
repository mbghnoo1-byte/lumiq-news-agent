# AGENT_CONTEXT.md

## Project Overview
`lumiq-news-agent`: Zero-cost automated pipeline converting Arabic RSS news into 1080x1920 (9:16) Remotion motion-graphics videos sent to Telegram via GitHub Actions.

## File Structure
- `.github/workflows/pipeline.yml`: Runs every 6h or manually (`test_mode`), installs deps, runs Python prep, renders Remotion video, posts to Telegram, commits `seen.json`.
- `fetch_and_prepare.py`: Fetches RSS (or uses test item), deduplicates via `seen.json`, calls Gemini `v1beta/interactions`, generates `public/voice.mp3` via `edge-tts`, measures duration with `ffprobe`, writes `public/props.json` & `out/caption.txt`.
- `src/index.ts`: Remotion entry point (`registerRoot`).
- `src/Root.tsx`: Registers `NewsVideo` composition (1080x1920, 30fps, dynamic `calculateMetadata`).
- `src/NewsVideo.tsx`: RTL Arabic motion-graphics template with glassmorphism cards, TikTok safe zones, spring animations, and `<Audio>`.
- `seen.json`: Stores up to 300 seen item IDs (`link` or `guid`).

## Environment Variables / Secrets
- `GEMINI_API_KEY` (required), `GEMINI_MODEL` (default `gemini-4-hydrogen`)
- `RSS_URL`, `CHANNEL_NAME` (default `LUMIQ`), `EDGE_VOICE` (default `ar-SA-HamedNeural`), `TEST_MODE` (`true`/`false`)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (used in workflow)

## Pipeline Flow
`fetch_and_prepare.py` -> `public/voice.mp3` + `public/props.json` + `out/caption.txt` -> `npm run render` (`out/video.mp4`) -> Telegram `sendVideo` -> commit `seen.json` (if not `test_mode`).

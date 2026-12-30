# LUMIQ News Agent (MVP)

Automated, 100% free pipeline that fetches the latest unseen Arabic Science/AI news from RSS, summarizes it via Gemini (`v1beta/interactions`), generates Arabic voiceover via `edge-tts`, renders a 9:16 (1080x1920) Remotion motion graphics video, and sends it to Telegram via GitHub Actions.

## Required GitHub Secrets
Add these 4 secrets in **Settings → Secrets and variables → Actions**:
1. `GEMINI_API_KEY`: Google AI Studio API key.
2. `GEMINI_MODEL`: Model name (e.g. `gemini-4-hydrogen`).
3. `TELEGRAM_BOT_TOKEN`: Telegram bot token from `@BotFather`.
4. `TELEGRAM_CHAT_ID`: Target Telegram chat or channel ID.

## Enable Workflow Permissions
Go to **Settings → Actions → General → Workflow permissions**, select **Read and write permissions**, and save (required so the workflow can commit `seen.json`).

## Manual Run (Test Mode)
Go to **Actions → LUMIQ News Pipeline → Run workflow**, set `test_mode` to `true`, and run to test the full pipeline without modifying `seen.json`.

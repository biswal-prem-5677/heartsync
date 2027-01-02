# HeartSync

Proof of concept. Question to answer: does one AI companion stay consistent and remember you across text and voice?

## Status
- [x] Project setup and database schema
- [x] Text chat with saved history
- [x] Memory extraction, viewing and deletion
- [x] Voice calls (transcripts are saved to the chat history)
- [ ] Recall, latency and cost tests

## Setup
1. Create a free Supabase project and run `database/001_init.sql` in its SQL Editor, then `database/002_users.sql` and `database/003_usage.sql` and `database/004_refund.sql` and `database/005_memory_engine.sql` and `database/006_chats.sql` and `database/007_bonds.sql` and `database/008_reports.sql`.
2. Copy `.env.example` to `.env` and fill it in. Never commit `.env`.
3. `pip install -r backend/requirements.txt`
4. `uvicorn backend.main:app --reload`, then open http://127.0.0.1:8000

## Limits
- To host it, create a Render Blueprint from this repo (`render.yaml`). Only emails in `ALLOWED_EMAILS` can use a hosted copy.
- Gemini's free tier may use prompts to improve Google's products. Send test data only.

## Benchmark
`python -m benchmark.run` scores memory recall, fact updates, honesty, languages, character, brevity and crisis handling
against the real model, using only `GEMINI_API_KEY`. It never touches the database. Checks are keyword and script
rules, so read the saved replies before trusting a single pass or fail.

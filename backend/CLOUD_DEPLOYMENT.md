# DocuMind AI cloud deployment notes

This backend supports two modes:

- Local development: SQLite + Ollama + local document files (defaults).
- Hosted mode: Supabase PostgreSQL + Groq chat completions + private Supabase Storage.

## Render environment variables

Set these in the Render Web Service environment page. Do not put secret values in GitHub or the frontend.

| Key | Value |
|---|---|
| `APP_ENV` | `production` |
| `SECRET_KEY` | A newly generated random value of at least 32 bytes |
| `CORS_ORIGINS` | `https://documind-ai-alpha-lake.vercel.app` |
| `DATABASE_URL` | Supabase Session Pooler connection URI, with the real database password |
| `LLM_PROVIDER` | `groq` |
| `GROQ_API_KEY` | The Groq API key created for DocuMind AI |
| `GROQ_MODEL` | `openai/gpt-oss-20b` |
| `SUPABASE_URL` | `https://qzxfhemhzjhbpazwbosq.supabase.co` |
| `SUPABASE_SECRET_KEY` | Supabase secret key (`sb_secret_...`) |
| `SUPABASE_STORAGE_BUCKET` | `documents` |

Render supplies `PORT` automatically. Keep the start command as:

`uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## Important operational notes

- The Supabase `documents` bucket must remain private. Backend ownership checks run before storage access.
- The Supabase secret key and database password must stay in Render's environment settings only.
- The hosted PostgreSQL schema is created at application startup. It does not import the user's local SQLite records.
- Render's free instance has limited memory and may sleep when idle. FastEmbed's ONNX model download/load may exceed the free instance's 512 MB memory limit; this must be verified on the actual service before promising reliable document processing. If it repeatedly restarts for memory, use a larger instance or move embeddings to a hosted embedding provider.
- Groq developer/free usage has rate limits. Model availability and quotas can change; check the Groq console if requests return model/rate-limit errors.
- This is a deployment candidate, not yet production-verified: run the full test suite and verify PostgreSQL and Supabase Storage against the actual project before directing public users to it.

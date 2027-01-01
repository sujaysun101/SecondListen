# SecondListen

Transcript indexing, semantic search, and PII-redaction workspace built with a Python backend, Next.js frontend, and standalone PostgreSQL/Valkey architecture.

## Architecture

| Layer | Technology | Location |
|---|---|---|
| **Web Frontend** | Next.js, TypeScript, Tailwind CSS | `src/`, `public/` |
| **Backend & Utilities** | Python (`backend/`, `tools/`) | `backend/`, `tools/` |
| **CI/CD** | GitHub Actions (Python syntax check) | `.github/workflows/ci.yml` |
| **Tests** | Test suite | `tests/` |

## Local Development

```bash
npm ci
npm run dev
```

## Verification

```bash
python -m compileall -q .
```

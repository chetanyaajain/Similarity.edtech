<div align="center">

<img src="docs/assets/banner.svg" alt="SimilarityIQ: lexical and semantic plagiarism review for teachers" width="100%">

<p>
  <a href="https://github.com/chetanyaajain/Similarity.edtech/actions/workflows/ci.yml"><img src="https://github.com/chetanyaajain/Similarity.edtech/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Next.js-14-000000?style=flat-square&logo=nextdotjs&logoColor=white" alt="Next.js 14">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Sentence--BERT-all--MiniLM--L6--v2-FFD21E?style=flat-square&logo=huggingface&logoColor=black" alt="Sentence-BERT">
  <img src="https://img.shields.io/badge/scikit--learn-TF--IDF-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker Compose">
</p>

<p>
  <a href="#how-the-score-works">How the score works</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#api">API</a> ·
  <a href="docs/USER_GUIDE.md">User guide</a>
</p>

</div>

---

A teacher uploads a batch of assignments. SimilarityIQ compares every pair, catching **copied text and paraphrased text**, shows the matching sentences side by side, and turns the batch into a report the teacher can act on.

## Why it exists

Keyword-overlap checkers miss a student who rewrites a classmate's answer in their own words. Embedding-only checkers flag two essays as similar just because they cover the same topic. SimilarityIQ scores both signals separately, combines them, and **tells the teacher which signal fired**: "direct lexical overlap" or "strong paraphrasing signals". A score is only useful if you can explain it.

## What it does

| For the teacher | Under the hood |
|---|---|
| Organise work into **batches** by year, subject and section | JWT auth; every batch query is scoped to its owner |
| Upload **PDF, DOCX or TXT** | Text extraction, OCR fallback for scanned PDFs, a version history per student |
| See a **similarity score for every pair**, with matched sentences | Hybrid TF-IDF + Sentence-BERT engine in its own ML service |
| Watch **live progress** while a batch is processed | WebSocket channel per batch (`/ws/batches/{id}`) |
| **Originality score**, summary and keywords per submission | Extractive summary, KeyBERT keywords (frequency fallback) |
| Generate and download a **PDF report**; ask questions about it | Report built from stored edges, plus a `/chat` endpoint over the report |
| Dashboard: heatmap, similarity network, leaderboard | Next.js 14 App Router, Tailwind, Framer Motion |

## How the score works

For every pair of submissions in a batch, the ML service ([`hybrid_similarity.py`](ml/app/engines/hybrid_similarity.py)) computes:

```text
lexical   = cosine( TF-IDF(1–2 grams) )            # same words, same phrases
semantic  = cosine( all-MiniLM-L6-v2 embeddings )  # same meaning, different words
combined  = min(1, 0.45 · lexical + 0.55 · semantic)
originality(doc) = 100 − max combined score involving that doc
```

Then it aligns sentences between the two documents and keeps pairs with TF-IDF cosine ≥ 0.18. A match below 0.55 is labelled `semantic`, and one at 0.55 or above is labelled `direct`. The explanation names the dominant signal. If `semantic` beats `lexical` by more than 0.15, the pair is flagged as **paraphrasing**.

<details>
<summary><b>Degrades gracefully without the ML models</b></summary>

If `sentence-transformers` or the MiniLM weights can't load, the semantic matrix falls back to TF-IDF cosine and keywords fall back to word frequency. The service still returns valid scores, just without the paraphrase signal.

</details>

## Architecture

```mermaid
flowchart LR
  subgraph Client["client · Next.js 14"]
    UI["Dashboard · upload · results"]
  end
  subgraph API["server · FastAPI"]
    R["REST /api/*"]
    WS["WebSocket /ws/batches/{id}"]
    X["text_extractor<br/>PDF · DOCX · TXT · OCR"]
    REP["reports + PDF"]
  end
  subgraph ML["ml · FastAPI"]
    E["HybridSimilarityEngine<br/>TF-IDF + MiniLM"]
  end
  DB[("PostgreSQL<br/>SQLite in dev")]

  UI -- "JWT" --> R
  WS -. "progress" .-> UI
  R --> X
  R -- "POST /analyze (whole batch)" --> E
  R --> DB
  REP --> DB
```

<details>
<summary><b>What happens on upload</b> (sequence)</summary>

```mermaid
sequenceDiagram
  participant T as Teacher (client)
  participant S as server
  participant M as ml service
  participant D as database
  T->>S: POST /api/submissions/upload (files)
  S->>S: validate extension, extract text (OCR fallback)
  S->>D: save submission + version history
  S-->>T: ws progress 10%
  S-->>T: ws progress 45%
  S->>M: POST /analyze (every submission in the batch)
  M-->>S: pairwise edges + per-document insights
  S->>D: replace batch edges, store originality / summary / keywords
  S-->>T: ws progress 100%
  T->>S: POST /api/reports/batch/{id}
  S->>D: read stored edges
  S-->>T: report JSON + downloadable PDF
```

</details>

Data model (`users`, `batches`, `submissions`, `similarity_edges`, `reports`): see [docs/SCHEMA.md](docs/SCHEMA.md). Design notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

### With Docker (all four services)

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Web app | http://localhost:3000 |
| API docs (Swagger) | http://localhost:8000/docs |
| ML service docs | http://localhost:8001/docs |

Create an account on the sign-up page, make a batch, and upload the three files in [`sample-data/`](sample-data). `assignment_a` and `assignment_b` paraphrase each other, so they show the semantic signal at work.

<details>
<summary><b>Run each service by hand</b></summary>

```bash
# ML service
cd ml && python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8001

# API (new terminal)
cd server && python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then point DATABASE_URL / ML_SERVICE_URL at localhost
uvicorn app.main:app --port 8000

# Web app (new terminal)
cd client && npm install && cp .env.example .env.local
npm run dev
```

</details>

<details>
<summary><b>Configuration</b></summary>

| Variable | Used by | Notes |
|---|---|---|
| `SECRET_KEY` | server | Signs JWTs. **Outside `APP_ENV=development`/`test` it must be unique and at least 32 characters, or the API refuses to start.** Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `DATABASE_URL` | server | PostgreSQL in Docker/production; SQLite works for local dev |
| `ML_SERVICE_URL` | server | Where the ML service listens |
| `SMTP_*` | server | Optional; email notifications are skipped when unset |
| `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_WS_URL` | client | API and WebSocket base URLs |

Deploying publicly (Vercel + Render): [docs/DEPLOY_PUBLIC.md](docs/DEPLOY_PUBLIC.md).

</details>

## API

<details>
<summary><b>REST and WebSocket endpoints</b> (all under <code>/api</code> except the socket)</summary>

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/signup`, `/auth/login` | Create an account / get a JWT |
| `GET` | `/auth/me` | Current user |
| `GET` `POST` | `/batches` | List / create batches |
| `GET` `DELETE` | `/batches/{id}` | Read / delete a batch |
| `POST` | `/submissions/upload` | Upload files into a batch (runs analysis) |
| `GET` | `/submissions/batch/{id}` | Submissions with originality, summary and keywords |
| `GET` | `/submissions/batch/{id}/edges` | Pairwise similarity edges |
| `GET` | `/submissions/{id}/history` | Earlier versions of a student's submission |
| `POST` | `/reports/batch/{id}` | Generate a report (JSON + PDF) |
| `GET` | `/reports/batch/{id}/latest`, `/reports/{id}` | Fetch a report |
| `GET` | `/reports/{id}/download` | Download the PDF |
| `POST` | `/reports/{id}/chat` | Ask a question about a report |
| `GET` | `/analytics/dashboard` | Dashboard metrics |
| `WS` | `/ws/batches/{id}` | Live processing progress |

</details>

## Project structure

```text
client/        Next.js 14 app: (app)/batches, dashboard, results, upload; charts and UI components
server/        FastAPI: api/routes, core (config, security, rate limit), models, schemas, services
ml/            FastAPI ML service: engines/hybrid_similarity.py
docker/        Dockerfiles for client, server, ml, plus deployment notes
docs/          Architecture, schema, user guide, public deployment
sample-data/   Three sample assignments to try the flow
```

## Testing

```bash
cd server && pytest   # 9 tests: config guard incl. weak-secret rejection
cd ml && pytest       # engine preprocessing test
cd client && npm run lint
```

CI runs all three jobs on every push and pull request ([`ci.yml`](.github/workflows/ci.yml)).

## Limitations, honestly

- **OCR fallback is macOS-only.** It uses `sips` and Homebrew's `tesseract` at fixed paths. On Linux or in Docker, scanned PDFs return no text.
- Scores are most reliable on clean digital text. A high score is a reason to look, not proof of plagiarism.
- Email sending is stubbed unless SMTP is configured, and the PDF report is functional but plain.
- Test coverage is thin: the ML engine has one unit test and the API has config tests. Upload and analysis flows are not yet covered end to end.

## Roadmap

- [ ] Cross-platform OCR (Tesseract via `pytesseract` + `pdf2image`) so Docker handles scanned PDFs
- [ ] Integration tests for upload → analysis → report against the ML service
- [ ] Calibrate the 0.45 / 0.55 weights and the 0.18 / 0.55 thresholds on a labelled paraphrase set
- [ ] Run batch analysis as a background job instead of inside the upload request

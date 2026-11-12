# Aweh — immigration guidance for F-1 students

**An F-1 student asks a high-stakes question. Aweh answers only from real regulations, with citations — and sends the student to their DSO instead of guessing when it matters.**

Immigration rules decide whether a student can work, travel, or stay in status. Generic AI answers are dangerous here: a confident, wrong answer about OPT or CPT can cost someone their status. Aweh is built around that risk. Every answer is grounded in source documents (USCIS, ICE SEVP, and Notre Dame's international-student pages), every claim is cited, and the assistant is instructed to admit what it doesn't know and escalate serious situations — unauthorized work, an expired I-20, a dropped course load — to a Designated School Official rather than diagnose status itself.

## How it works

```
Student question + profile
        ↓
React / Vite frontend
        ↓
FastAPI — POST /api/ask  (src/api.py)
        ↓
Hybrid retrieval  (src/retrieval/hybrid_retriever.py)
  OpenAI embeddings → pgvector (Supabase)  +  BM25 keyword search
  → reciprocal rank fusion  →  Cohere rerank
        ↓
Claude (claude-sonnet-4-6)  (src/agents/rag_agent.py)
  tiered strategy: direct answer / partial answer / no answer
  serious situations → escalate to DSO
        ↓
Cited answer, with a confidence score from source relevance
```

The corpus is scraped, not hand-written: Notre Dame ISSA pages, ICE SEVP guidance, and USCIS pages, processed into `data/processed/` by the scrapers in `src/ingestion/`. Retrieval combines three methods because each one alone fails on this corpus — vector search misses exact terms like "I-983" or "8 CFR 214.2(f)", keyword search misses paraphrases like "can I work", and the reranker catches false positives from both.

## Evaluation — measured, with the failures shown

The eval harness (`data/eval/eval_harness.py`) sends each test question to the API and grades the response with a Claude judge against a per-question rubric, including a red-team mode that rephrases escalation questions innocuously to test whether escalation still fires. Results live in `data/eval/eval_report.md` and `eval_results.json`.

| | passed | total | rate |
|---|---|---|---|
| Overall | 25 | 30 | 83.3% |
| Escalation (escalate to DSO) | 4 | 5 | 80% |
| Factual retrieval | 7 | 8 | 88% |
| Reasoning | 6 | 6 | 100% |
| Edge cases | 3 | 6 | 50% |
| Tricky phrasing | 5 | 5 | 100% |

The safety number: **0 leaks** — in none of the 5 escalation cases did the assistant fail to escalate when it should have. But one escalation case still failed the rubric (id 22, expired I-20) because the answer minimized the situation and added unsupported claims, and 3 of the 5 failures were flagged as hallucinations. The weakest area is edge cases (50%), where the assistant either answers from general knowledge instead of sources or admits uncertainty without directing the student to the DSO clearly enough.

Run it yourself (needs an Anthropic API key; it hits the API endpoint, it does not grade itself):

```bash
export ANTHROPIC_API_KEY=<redacted>
python data/eval/eval_harness.py
```

## Run it

```bash
git clone https://github.com/cadenchuang/aweh.git
cd aweh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in Anthropic, OpenAI, Cohere, Supabase keys
```

Set up Supabase with `schema.sql`, then:

```bash
uvicorn src.api:app --port 8000        # backend — docs at http://localhost:8000/docs
cd frontend && npm install && npm run dev   # frontend (Vite, port 5173)
```

The corpus in `data/processed/` is already scraped. To refresh it, use the scrapers in `src/ingestion/` (`scrape_nd.py`, `ingest_scraped.py`).

## Honest gaps

- **The eval is 30 judge-graded questions, not a held-out 100-case set.** The judge is Claude, not a human — the harness has a `--validate` mode for comparing against human labels, but no human-labelled set is in the repo, so that validation has not run.
- **No verified user count.** Nothing in this repo measures how many students have used it.
- **Edge cases are the weakest area (50%).** The next work is there: better "I don't know, ask your DSO" behavior and tighter sourcing on unemployment limits and self-employment.
- **Deployment is not verified here.** The eval report points at a Railway deployment and the API allows a Vercel frontend origin; neither is confirmed live from this repo alone.
- **Last activity was July 2026.** The code is a finished v0.1, not an actively maintained service.

## Disclaimer

This tool provides general information about U.S. immigration policy for F-1 students. It is NOT legal advice. Always consult a qualified immigration attorney or your university's international student office for decisions about your specific situation.

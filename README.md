# F1 Visa Assistant

AI-powered immigration guidance for F-1 students. Hybrid RAG with personalized answers based on user profiles.

## Architecture

```
User question + profile
        ↓
FastAPI backend
        ↓
Hybrid retrieval (vector + keyword + reranking)
        ↓
LangChain agent (reasoning + escalation)
        ↓
Claude API (grounded answer with citations)
```

**Tech stack:** Python, Supabase (pgvector), OpenAI embeddings, Cohere rerank, Claude (Anthropic), LangChain, Streamlit, FastAPI.

---

## Setup Checklist

### Prerequisites
- [ ] Python 3.11+ installed
- [ ] A Supabase account (free tier: supabase.com)
- [ ] API keys: Anthropic, OpenAI, Cohere (all have free tiers)

### Step 1: Environment
```bash
cd f1-visa-assistant
python -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your actual API keys
```

### Step 2: Database
1. Create a new Supabase project
2. Go to SQL Editor → New Query
3. Paste the contents of `schema.sql` and run it
4. Copy your project URL and service key into `.env`

### Step 3: Download Documents
Download these PDFs into `data/raw/`:
- [ ] `uscis_policy_manual_f1.pdf` — from uscis.gov/policy-manual/volume-2
- [ ] `8cfr_214_2f.pdf` — from ecfr.gov (8 CFR 214.2(f))
- [ ] `sevp_opt_guidance.pdf` — from ice.gov/sevis/schools/resource
- [ ] `sevp_cpt_guidance.pdf` — from ice.gov/sevis/schools/resource
- [ ] `opt_fact_sheet.pdf` — from uscis.gov OPT page
- [ ] `stem_opt_fact_sheet.pdf` — from uscis.gov STEM OPT page
- [ ] `i20_instructions.pdf` — from uscis.gov/i-20

### Step 4: Ingest Documents
```bash
python -m src.ingestion.ingest_documents
```

### Step 5: Test Retrieval
```bash
python -m src.retrieval.hybrid_retriever "Can I work on my startup while on OPT?"
```
Check that the retrieved chunks are actually relevant. If they're not, your retrieval is broken and nothing downstream will work.

### Step 6: Build Agent (Week 2)
TODO: Agent with profile-aware query rewriting, escalation, and memory.

### Step 7: Build Frontend (Week 2)
TODO: Streamlit chat interface with onboarding flow.

### Step 8: Run Evaluation
TODO: EVAL harness with 50 test questions.

---

## Build Log

### Day 1
- [ ] Set up project, install dependencies, configure Supabase
- [ ] Download Tier 1 documents
- [ ] Run ingestion pipeline
- [ ] Test retrieval with 5 manual queries

### Day 2
- [ ] Fix any chunking or retrieval issues from Day 1 testing
- [ ] Write 20 eval questions with verified answers
- [ ] Build basic RAG query pipeline (retrieval → Claude → cited answer)

### Day 3-4
- [ ] Add user profile schema and onboarding flow
- [ ] Implement profile-aware query rewriting
- [ ] Build conversation memory

### Day 5
- [ ] Build Streamlit frontend
- [ ] End-to-end test: onboard → ask question → get personalized cited answer

### Day 6-7
- [ ] Upgrade to LangChain agent with escalation logic
- [ ] Build EVAL harness, run full benchmark
- [ ] Fix worst failures

### Day 8-10
- [ ] Add Tier 2 documents
- [ ] Deploy on Railway/Render
- [ ] Get first 5 ND international students to test it

---

## Disclaimer

This tool provides general information about U.S. immigration policies for F-1 students. It is NOT legal advice. Always consult a qualified immigration attorney for decisions about your specific situation.

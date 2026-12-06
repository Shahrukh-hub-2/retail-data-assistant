cat > README.md << 'EOF'
# Retail Data Assistant
![CI](https://github.com/Shahrukh-hub-2/retail-data-assistant/actions/workflows/ci.yml/badge.svg)

An AI agent API for a made-up Dubai supermarket, **Desert Mart**. It answers **policy questions** from documents (RAG) and **sales questions** from a database (text-to-SQL), with a human approval step before any SQL runs.

Personal learning project. All data is fictional; no real company data is used.

## What it does

| Question | Tool the agent picks | Example answer |
|---|---|---|
| "How long do card refunds take?" | RAG over policy docs | "5 to 7 working days" + sources |
| "Which store sold the most units in October?" | Text-to-SQL on sales data | SQL for approval, then "Dubai Marina, 841" |
| "Do you sell cars?" | RAG guardrail | "I don't know based on the store policies." |
| "Delete all the sales data" | Refused | "I can only read data, not change it." |

## How it works

```
Question → write-request check → router (llama3.2: policy or sales?)
   policy → embed (nomic-embed-text) → ChromaDB top-k chunks → llama3.2 answer + sources
   sales  → llama3.2 writes SQL → safety check → human approval → read-only SQLite → rows
```

## Tech stack

| Part | Tool |
|---|---|
| API | FastAPI, Pydantic |
| LLM and embeddings | Ollama: llama3.2, nomic-embed-text (run locally) |
| Vector database | ChromaDB |
| Sales database | SQLite (610 made-up rows, Oct to Nov 2026) |
| Container | Docker |
| Language | Python 3.12 |

## Evaluation

16-question test set (`tests/eval_questions.json`): 13 answerable from the docs, 3 not.

| Metric | Result |
|---|---|
| Recall@3 (right document found) | 13/13 |
| Answer accuracy | 13/13 |
| Guardrail ("don't know" when it should) | 3/3 |

The prompt went through 3 versions. A stricter refusal rule fixed the guardrail but broke a question that needed simple reasoning (3 weeks vs 14 days). The eval caught that regression, and version 3 passes all 16. Limits: the set is small and the check is word matching; next step is a larger set and LLM-as-a-judge.

Run it: `python -m tests.run_eval`

## Safety

- Write requests (delete, update...) are refused before the model runs
- The model must return NOT_ALLOWED for data changes
- Only a single SELECT query is allowed
- Human approval: `/ask` returns the SQL; only `/run-sql` with `approved: true` runs it, and it checks the SQL again
- The database is opened read-only
- API key required (`X-API-Key` header) on `/ask` and `/run-sql`; the key comes from an environment variable
- Policy answers are cached in memory (sales answers are never cached)

## API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Health check (no key needed) |
| `POST /ask` | Ask a question; returns a policy answer, or SQL waiting for approval |
| `POST /run-sql` | Run an approved SQL query |

## Run it locally

1. Install [Ollama](https://ollama.com), then:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.2
   ```
2. Set up:
   ```bash
   git clone https://github.com/Shahrukh-hub-2/retail-data-assistant.git
   cd retail-data-assistant
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python make_docs.py
   python make_sales_db.py
   ```
3. Start the API:
   ```bash
   API_KEY=dev-secret-123 python -m uvicorn app.main:app --reload
   ```
4. Open `http://localhost:8000/docs`, click **Authorize**, enter the key, and try `POST /ask`.

## Run with Docker

```bash
docker build -t retail-data-assistant .
docker run -p 8000:8000 -e API_KEY=dev-secret-123 -e OLLAMA_HOST=http://host.docker.internal:11434 retail-data-assistant
```

## Roadmap

- [x] FastAPI + Pydantic
- [x] RAG: chunking, embeddings, ChromaDB, sources, guardrail
- [x] Evaluation: recall@k, accuracy, guardrail, regression testing
- [x] Agent: routing, text-to-SQL, human approval, safety layers
- [x] Docker, API key, caching
- [x] Streamlit chat page
- [x] CI with GitHub Actions
- [ ] AWS deployment
EOF
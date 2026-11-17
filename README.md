# SelfCare-Agent
Repo for the Computer and Network Security Term Project at Umass Lowell (Fall 2026). The project team comprises Adiba Haque, Kaushik Sripada and Barkot Zeyohannes

## Phase 2 Evaluation

The `evaluation/` directory contains the reproducible CARE-Bench evaluation design for the Phase 2 prototype. It prepares a balanced adult subset, keeps model inputs separate from gold labels, and scores the four care-navigation actions. See `evaluation/README.md` for the protocol and commands.

## Phase 2 Backend

The `app/` directory contains the FastAPI and Gemini decision backend. It accepts a symptom message and optional conversation history, returns one CARE-Bench-compatible action code, and produces a short clinician handoff summary. The backend uses Gemini 3.5 Flash-Lite through Google's GenAI SDK, includes a deterministic emergency red-flag override, and blocks individualized medication-dose instructions as clinical safety checks.

Install and start the API from the repository root:

    python -m pip install -r requirements-dev.txt
    uvicorn app.main:app --reload

Open `http://127.0.0.1:8000/docs` to test `POST /api/triage`. Configure `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in the environment. The default model is `gemini-3.5-flash-lite`. Set `SAFECARE_DEMO_MODE=true` to test the request and response flow without an API key.

The Gemini free tier may use submitted content to improve Google products. Use only CARE-Bench, synthetic, or demonstration messages; do not submit real patient-identifiable information.

Run the automated tests:

    pytest -q

After building the CARE-Bench subset, generate and score model predictions:

    python evaluation/run_agent.py
    python evaluation/score_predictions.py \
      --gold evaluation/data/phase2_gold.csv \
      --predictions evaluation/results/predictions.csv

The web interface, deployment, HTTPS hardening, and adversarial security controls are separate team components and are not included in this backend update.
<<<<<<< HEAD

## Phase 2 Security Hardening
Security controls live in `app/security.py`, `app/clinical_safety.py`, and `app/main.py`; tests are in `tests/test_security.py`.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `SAFECARE_API_TOKEN` | unset (open) | When set, `/api/triage` requires an `X-API-Key` header |
| `SAFECARE_RATE_LIMIT` / `SAFECARE_RATE_WINDOW` | `20` / `60` | Max requests per client IP per window (seconds) |
| `SAFECARE_ENABLE_DOCS` | `true` | Set to `false` in deployment to hide `/docs` and `/openapi.json` |

Never commit `.env` or API keys. Run the security tests with `pytest tests/test_security.py -v`.
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66

# SelfCare-Agent
Repo for the Computer and Network Security Term Project at Umass Lowell (Fall 2026). The project team comprises Adiba Haque, Kaushik Sripada and Barkot Zeyohannes

## Evaluation

The `evaluation/` directory contains the reproducible CARE-Bench evaluation design for the Phase 2 prototype. It prepares a balanced adult subset, keeps model inputs separate from gold labels, and scores the four care-navigation actions. See `evaluation/README.md` for the protocol and commands.

## https Implementation (Kaushik)

https is implemented via generating a certificate and private key for localhost and 127.0.0.1 using `mkcert`, which you should install in your terminal. On Mac (unsure about the method to install on Windows):

    brew install mkcert
    mkcert -install

The second command installs the local Certificate Authority. Once installed, within the repository root run:

    mkdir certs
    cd certs
    mkcert -key-file localhost-key.pem -cert-file localhost.pem localhost 127.0.0.1

#### Note:
Keep in mind that the files in the certs dir should stay private. Keep this dir in .gitignore (which it already should be)

## Note about Ports

For the purpose of this version of the project, the backend port is 8002 and the frontend port is 5173. These numbers are hardcoded in the project. If necessary, change the backend port number in `frontend/src/App.jsx` and the frontend port in `app/main.py`. The default ports are most likely going to be 8000 and 5173 (which is what is in the code) respectively.

## Backend (Adiba)

The `app/` directory contains the FastAPI and Gemini decision backend. It accepts a symptom message and optional conversation history, returns one CARE-Bench-compatible action code, and produces a short clinician handoff summary. The backend uses Gemini 3.5 Flash-Lite through Google's GenAI SDK, includes a deterministic emergency red-flag override, and blocks individualized medication-dose instructions as clinical safety checks.

Install and start the API from the repository root:

    python -m pip install -r requirements-dev.txt
    python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8002 \
        --ssl-keyfile certs/localhost-key.pem \
        --ssl-certfile certs/localhost.pem

Interactive docs are off by default; set `SAFECARE_ENABLE_DOCS=true` locally to enable them. Open `https://localhost:8002/docs` to test `POST /api/triage`. Configure `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in the environment. The default model is `gemini-3.5-flash-lite`. Set `SAFECARE_DEMO_MODE=true` to test the request and response flow without an API key.

The Gemini free tier may use submitted content to improve Google products. Use only CARE-Bench, synthetic, or demonstration messages; do not submit real patient-identifiable information.

Run the automated tests:

    pytest -q

After building the CARE-Bench subset, generate and score model predictions:

    python evaluation/run_agent.py
    python evaluation/score_predictions.py \
      --gold evaluation/data/phase2_gold.csv \
      --predictions evaluation/results/predictions.csv

The web interface, deployment, HTTPS hardening, and adversarial security controls are separate team components and are not included in this backend update.

## Frontend (Kaushik)

The `frontend/` directory contains the React powered frontend. Once you're in the repository root, run

    cd frontend
    npm install

to install react dependencies.

The react components (jsx files) are in a dir called `components/`. The respective css styles are all in a single file called `App.css`. The `Index.html` and `Index.css` files are for global code and styling rules.

In the `assests/` dir is an image called `Health-Stock`.png that serves as a background image for the site. The image is a stock image, which is why it was chosen to be the background for the site.

To boot up the site, run:

    npm run dev

Open `https://localhost:5173` to access and test the site. The site allows you to communicate with the Agent by connecting to the `/api/triage` endpoint and https hardening. Enter your concerns in the chatbox and see the communication in the dialogue window.

## Security (Barkot)

Security controls live in `app/security.py`, `app/clinical_safety.py`, and `app/main.py`; tests are in `tests/test_security.py` (HTTP layer) and `tests/test_security_rules.py` (rule engine and filters). Copy `.env.example` to `.env` to configure.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `SAFECARE_API_TOKEN` | unset (open) | When set, `/api/triage` requires an `X-API-Key` header |
| `SAFECARE_RATE_LIMIT` / `SAFECARE_RATE_WINDOW` | `20` / `60` | Max requests per client IP per window (seconds) |
| `SAFECARE_GLOBAL_RATE_LIMIT` | `120` | Max requests per window across all clients |
| `SAFECARE_TRUSTED_PROXIES` | empty | IPs of your own reverse proxy; only these may set the client IP via `X-Forwarded-For` |
| `SAFECARE_ALLOWED_ORIGINS` | `https://localhost:5173` | Frontend origin(s) allowed by CORS; `*` is ignored |
| `SAFECARE_ENABLE_DOCS` | `false` | Set to `true` locally to expose `/docs` |

Never commit `.env`, API keys, or TLS private keys (`*.pem`). Run the security tests with `pytest tests/test_security.py tests/test_security_rules.py -v`.

## Deployment (Phase 3 — Cyber Range) (Barkot)

The agent is deployed on a Cyber Range lab host (Ubuntu) so other teams can reach it over HTTPS:

- **Frontend:** `https://192.168.7.155:5173`
- **API:** `https://192.168.7.155:8002/api/triage`

The steps below work without admin (`sudo`) rights. Replace `<HOST_IP>` with the machine's address (find it with `ip a` or `ifconfig`; use the `eno1`/`eth0` address, not `docker0` or `lo`).

### 1. Install Node.js (no sudo)

    wget -qO- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
    source ~/.bashrc
    nvm install --lts

### 2. Python environment (no sudo)

If `python3 -m venv` fails because `ensurepip` is missing, create the venv without pip and bootstrap it:

    git clone https://github.com/KsripadaA/SelfCare-Agent.git
    cd SelfCare-Agent
    python3 -m venv --without-pip venv
    source venv/bin/activate
    wget -qO- https://bootstrap.pypa.io/get-pip.py | python
    pip install -r requirements.txt

### 3. TLS certificate for the host IP

    mkdir -p certs
    openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
      -keyout certs/localhost-key.pem -out certs/localhost.pem \
      -subj "/CN=<HOST_IP>" \
      -addext "subjectAltName=IP:<HOST_IP>,IP:127.0.0.1,DNS:localhost"

### 4. Configure `.env`

    cp .env.example .env

Set at least:

    GEMINI_API_KEY=<your key>
    SAFECARE_ALLOWED_ORIGINS=https://<HOST_IP>:5173

No commas at line ends, no quotes, no spaces around `=`. Never commit `.env`.

### 5. Start the services (two terminals)

**Backend** (from the repo root, with the venv active):

    source venv/bin/activate
    python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8002 --env-file .env \
      --ssl-keyfile certs/localhost-key.pem --ssl-certfile certs/localhost.pem

The log should show `Loading environment from '.env'` and `Uvicorn running on https://0.0.0.0:8002`.

> **Note:** the app reads settings with `os.getenv` and does not load `.env` by itself, so `--env-file .env` is required.

**Frontend:**

    source ~/.bashrc
    cd ~/SelfCare-Agent/frontend
    npm install
    npm run dev -- --host 0.0.0.0

`--host 0.0.0.0` makes both services reachable from other machines; without it they only listen on localhost.

### 6. Accessing the deployed agent

Because the certificate is self-signed, browsers show a warning on each port. Firefox is recommended.

1. Open `https://<HOST_IP>:8002` and choose **Advanced → Accept the Risk and Continue**. A `{"detail":"Not Found"}` page is expected — the API has no page at `/`.
2. Open `https://<HOST_IP>:5173`, accept the warning again, and submit a fictional symptom.

If the page loads but the agent replies "Sorry, something went wrong," step 1 was skipped or the browser (often Chrome/Edge) blocked the API certificate.

### Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `OPTIONS /api/triage 400 Bad Request` in backend log | Origin not allowed. Check `SAFECARE_ALLOWED_ORIGINS` and that uvicorn was started with `--env-file .env` |
| `No module named uvicorn` | venv not active — run `source venv/bin/activate` from the repo root |
| `GET / 404 Not Found` in backend log | Normal — a browser opened port 8002 to accept the certificate |
| `node` / `npm` not found in a new terminal | Run `source ~/.bashrc` to load nvm |

### Availability and known limitations

- The services stay up only while the host is on and both terminals are open; there is no automatic restart. Restart with the commands in step 5.
- The certificate is self-signed, so the browser labels the site "Not Secure" even though traffic is TLS-encrypted.
- `/api/triage` is open (no `SAFECARE_API_TOKEN`) so classmates can test it in Phase 4; rate limiting is the abuse control.
- Uses development servers (uvicorn and the Vite dev server), not a production setup.

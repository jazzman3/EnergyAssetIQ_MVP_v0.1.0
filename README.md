# EnergyAssetIQ v0.1.0 — End-to-end demonstration MVP

A local, advisory predictive-maintenance and asset-intelligence application for energy businesses. Four fictional assets (turbine, pump, compressor, transformer) have seeded hourly synthetic readings. The dashboard connects to FastAPI and SQLite; data, work orders, document references and agent runs persist between restarts.

**Not production software.** No live equipment integration, no certified failure probability, no physically validated digital twin, no autonomous equipment control, no authentication, and no external LLM. The software is designed for local demos and pilot discovery, not maintenance or safety decisions. Reviewer names are self-entered demo labels, not verified identities.

## Quick start (Windows / VS Code)

1. Extract the ZIP and open the EnergyAssetIQ directory in VS Code.
2. Open a terminal in the project root. Install Python 3.12 or compatible modern Python.
3. Run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

4. Open http://127.0.0.1:8000 in a browser.
5. Optional API exploration: http://127.0.0.1:8000/docs.
6. Press Ctrl+C to stop the server.

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Docker
With Docker and Compose installed: `docker compose up --build`. Open the same URL.
The named volume preserves the database. `docker compose down` stops it; **down -v deletes demo data**.

### Tests
Install development dependencies into your venv: `python -m pip install -r requirements-dev.txt` then run `python -m unittest discover -s tests -v`.
Tests use temporary databases and do not reset your dashboard data.

## Five-minute demonstration
1. Select GT-101. Inspect the seeded trend, condition, heuristic risk index and time-to-stress threshold.
2. Click **Analyze asset**. Seven staged agent roles assess conditions, diagnose hypotheses, prepare prioritized recommendations, check stock, flag safety review and summarize.
3. Open **Work orders**. Approve the pending simulated task with a demo reviewer and rationale. Stock decreases by one atomically. Alternatively reject without decreasing stock.
4. Open **Inventory** to see available parts and reorder flags. Complete an approved order in the Work orders tab.
5. Add a new reading for P-204, then analyze it. View scenario comparisons in **Overview**.
6. In **Knowledge base**, search "turbine vibration bearing". Review cited excerpts. Paste your own reference text to test retrieval.
7. Open **Audit trail** for recorded actions or select **Run all agents** to analyze the fleet.

## Project structure
```
EnergyAssetIQ/
  app/main.py                FastAPI, SQLite, assessment and agent workflows
  app/static/index.html      Responsive browser dashboard
  tests/test_mvp.py          End-to-end API integration tests
  docs/                      Requirements traceability and pilot roadmap
  requirements*.txt          Runtime and test dependencies
  Dockerfile / compose.yaml  Local container deployment
```

## Data and model notes
- Temperature in °C, vibration in mm/s; pressure uses generic demo units. Thresholds are invented, not OEM specifications.
- Sensor measurements are accepted by POST or generated with the simulator. No external IoT feed is wired.
- Risk index is a logistic transform of maximum threshold ratio. It is not a calibrated probability or a model trained on failure labels.
- Trend proxy estimates hours until an illustrative stress threshold of 1.25 using recent elapsed time; it returns unknown if a meaningful positive slope is not present. This is not a validated physical RUL.
- The digital twin is a simple counterfactual stress-index model; not a physics solver or third-party integration.
- Document retrieval uses weighted lexical term matching and returns source excerpts directly. No embeddings, generative synthesis, or external API calls.
- Agent roles are deterministic workflow stages; they do not use autonomous LLM planning.
- SQLite database defaults to data/energy.db (created automatically). Set ENERGY_DB to use a different path. To reset, stop the application and move the file to a backup location before restarting.
- The dashboard is a single-user local demo; do not expose the server to public networks or use sensitive customer data.

## API
See interactive OpenAPI at /docs. Routes include /api/assets, /api/assets/{id}/telemetry (GET, POST), /api/assets/{id}/analyze (POST), /api/simulate (POST), /api/orders, /api/orders/{id}/review (POST), /api/orders/{id}/complete (POST), /api/inventory, /api/runs, /api/assistant (POST), /api/documents (POST), and /api/audit.

# MVP verification

Executed in the build environment using Python 3.12:
- Seven integration tests passed (unittest + FastAPI TestClient), covering seeded data, telemetry validation, simulation, seven-agent analysis, duplicate suppression, stock decrement, repeat-approval rejection, approval with insufficient stock, work order completion, retrieval and audit records.
- Python compilation passed.
- Browser JavaScript syntax check passed with Node.js.
- Uvicorn application startup succeeded.
- Full browser interaction and visual inspection were not completed because the available Chromium launcher referenced a missing binary. Docker image build was not run.

Run local acceptance tests after installation:
1. Start the API, visit the dashboard, and verify the asset count is four.
2. Select GT-101 and confirm that history is displayed, no errors appear, and Analyze asset displays seven stages.
3. Review a generated pending order, verify stock decrements only on approval and confirm completion appears in audit.
4. Use the knowledge search, add a text source, and search a term unique to it.
5. Simulate readings, refresh and compare current sensor values.
6. Stop and restart the server; confirm orders and documents persist.

# Requirements review and MVP acceptance matrix

Source: EnergyAssetIQ.docx supplied by the requester. The documented business goal is to reduce unplanned downtime, extend asset life, reduce maintenance costs, improve safety and increase asset utilization. Those outcomes require a field pilot with measured baselines and are not demonstrated by synthetic data.

| Requirement | MVP implementation | Acceptance / limitation |
|---|---|---|
| Real-time health monitoring | Dashboard with recent reading history, status and ingestion endpoint | Manual refresh/simulation; real historian, streaming and alarm validation are not integrated |
| Predictive maintenance and anomaly detection | Configurable per-asset seeded thresholds and severity assessment | Threshold alarms, no supervised failure model |
| Failure probability forecasting | Heuristic risk index based on normalized sensor ratios | Not calibrated probability; requires labeled run-to-failure data |
| Remaining useful life | Trend extrapolation to illustrative stress threshold | Proxy; no physical RUL model |
| Automated root cause analysis | Equipment-specific candidate diagnoses and retrieved references | Hypotheses, not verified root cause |
| Scheduling and prioritization | Proposed timestamps and triage priorities | No labor/calendar/capacity optimizer |
| Spare parts optimization | Inventory check, reorder threshold, transactionally decrement one unit on demo approval | No procurement integration or multi-part bill of materials |
| Work order preparation | Persistent pending order, approval/rejection, completion, duplicate suppression | Local simulated lifecycle; no CMMS dispatch |
| Technical manuals/history RAG | Source-aware weighted lexical retrieval, seeded guides and text additions | Extractive retrieval only; no LLM generation or embedding store |
| Digital twin integration | Current and what-if stress-index scenarios | Surrogate, not external live/physics-based twin |
| Seven specialized agents | Monitoring, Diagnostics, Prediction, Maintenance, Inventory, Safety and Reporting named stages | Deterministic orchestration; no LLM tool planning |

## End-to-end architecture

```
     Sensor ingest / simulator
                |
      FastAPI + SQLite history
                |
      Monitoring & diagnostics
                |
        Prediction / risk
                |
      Maintenance recommendation ---- knowledge retrieval
                |
        Inventory verification
                |
        Safety review requirement
                |
     Reporting + pending work order
                |
        Human review (demo)
         |             |
      Approve         Reject
         |
   Atomic stock decrement
         |
   Complete simulated task
                |
      Persistent audit events
```

## Pilot metrics to establish with a customer
- Unplanned downtime hours per asset-month
- Mean time between failures and maintenance cost
- Alarm precision/recall, missed failure rate, warning lead time
- RUL MAE and calibrated failure probability (Brier score)
- Engineer acceptance and false-positive investigation burden
- Work order cycle time, spare-parts stockouts and data completeness
- Evidence retrieval precision and expert-rated usefulness

## Production roadmap
1. Interview plant reliability, operations, IT/OT security and maintenance leaders; select one asset class and one operating site.
2. Integrate read-only historian through approved segmented gateways; reconcile asset identifiers, units, sampling rates, missing data and provenance.
3. Obtain labeled failure/inspection data. Benchmark supervised/time-series models, validate calibration and RUL with time-based splits and drift monitoring.
4. Connect approved technical manuals and maintenance records under document-level access controls. Add embedding retrieval and optional validated LLM generation, citation evaluation and prompt-injection protections.
5. Connect existing CMMS/EAM using scoped APIs, idempotent writes and authenticated approval. Implement scheduling with resource and shutdown constraints; integrate parts procurement.
6. Partner with domain engineers on a validated digital twin and simulation constraints; test against plant data. Keep all model outputs advisory.
7. Add identity/SSO, RBAC, tenant isolation, secret management, secure network segmentation, encryption, signed append-only audit records, backups, observability, incident response and independent security testing.
8. Deploy in a controlled shadow-mode pilot. Measure the metrics above versus baseline and require reliability and safety approval before expanding.

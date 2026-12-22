"""EnergyAssetIQ demo API. All operational recommendations require human review."""
import os, sqlite3, json, math, random, re, uuid
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from contextlib import contextmanager, asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).parent
DB = os.getenv("ENERGY_DB", str(ROOT.parent / "data" / "energy.db"))
ASSETS = [
    ("GT-101","Gas Turbine","Generation","Turbine",75,4.0,65,"BRG-01"),
    ("P-204","Centrifugal Pump","Refinery","Pump",65,3.0,55,"SEAL-02"),
    ("C-301","Gas Compressor","Midstream","Compressor",82,4.5,75,"FILTER-03"),
    ("TR-402","Power Transformer","Substation","Transformer",70,2.0,60,"OIL-04"),
]
DOCS = [
    ("M-01","Demo turbine & rotating equipment guide","Elevated vibration together with rising temperature may indicate bearing wear or misalignment. Review vibration spectrum and lubricant condition before maintenance. Isolate the asset using site-approved procedures before inspection."),
    ("M-02","Demo pump service guide","Rising vibration and falling discharge pressure can be associated with cavitation, poor suction conditions, or seal wear. Verify sensor calibration and inspect suction conditions. Qualified personnel must approve maintenance."),
    ("M-03","Demo compressor guide","High temperature and declining pressure can signal restricted airflow, fouled filters or lubrication concerns. Compare readings to approved engineering limits; review filter and lubricant history."),
    ("M-04","Demo transformer guide","Increasing temperature can indicate abnormal cooling or loading. Verify load, coolant condition and cooling system status. Electrical inspection requires authorized personnel and site-approved isolation."),
    ("S-01","Demo safety policy","AI recommendations are advisory only. Before any maintenance, an authorized engineer must review the task, applicable permits, isolation requirements and equipment manual. Never use this prototype for live control or safety-critical decisions."),
    ("W-01","Synthetic maintenance history","GT-101 bearing inspection previously recorded increased vibration. P-204 seal replacement followed pressure fluctuations. C-301 filter inspection followed high temperature. TR-402 coolant inspection followed elevated temperature."),
]
def now(): return datetime.now(timezone.utc).isoformat()
@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback(); raise
    finally: c.close()
def rows(c,q,args=()): return [dict(x) for x in c.execute(q,args)]
def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY,name TEXT,site TEXT,type TEXT,temp_limit REAL,vib_limit REAL,pressure_min REAL,part TEXT);
        CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY AUTOINCREMENT,asset_id TEXT REFERENCES assets(id),ts TEXT,temp REAL,vibration REAL,pressure REAL);
        CREATE INDEX IF NOT EXISTS ix_telemetry_asset ON telemetry(asset_id,id);
        CREATE TABLE IF NOT EXISTS inventory(part TEXT PRIMARY KEY,name TEXT,stock INTEGER,reorder INTEGER);
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,asset_id TEXT REFERENCES assets(id),ts TEXT,result TEXT);
        CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,asset_id TEXT REFERENCES assets(id),run_id TEXT UNIQUE REFERENCES runs(id),status TEXT,priority TEXT,task TEXT,part TEXT REFERENCES inventory(part),scheduled TEXT,created TEXT,reviewer TEXT,review_note TEXT);
        CREATE TABLE IF NOT EXISTS docs(id TEXT PRIMARY KEY,title TEXT,body TEXT);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,ts TEXT,event TEXT,details TEXT);
        """)
        if c.execute("SELECT COUNT(*) FROM assets").fetchone()[0]: return
        c.executemany("INSERT INTO assets VALUES(?,?,?,?,?,?,?,?)",ASSETS)
        c.executemany("INSERT INTO inventory VALUES(?,?,?,?)",[("BRG-01","Bearing kit",4,2),("SEAL-02","Pump seal",1,2),("FILTER-03","Compressor filter",7,3),("OIL-04","Transformer oil kit",3,2)])
        c.executemany("INSERT INTO docs VALUES(?,?,?)",DOCS)
        rng=random.Random(42)
        for idx,a in enumerate(ASSETS):
            for i in range(48):
                drift=(i/47)*[.45,.30,.08,.03][idx]
                c.execute("INSERT INTO telemetry(asset_id,ts,temp,vibration,pressure) VALUES(?,?,?,?,?)",(a[0],(datetime.now(timezone.utc)-timedelta(hours=47-i)).isoformat(),round(a[4]*(.70+drift)+rng.uniform(-1,1),2),round(a[5]*(.60+drift*1.6)+rng.uniform(-.1,.1),2),round(a[6]*(1.3-drift)+rng.uniform(-1,1),2)))
def asset(c,aid):
    a=c.execute("SELECT * FROM assets WHERE id=?",(aid,)).fetchone()
    if not a: raise HTTPException(404,"Unknown asset")
    return dict(a)
def telemetry(c,aid,n=48):
    return list(reversed(rows(c,"SELECT ts,temp,vibration,pressure FROM telemetry WHERE asset_id=? ORDER BY id DESC LIMIT ?",(aid,n))))
def log(c,event,details):
    c.execute("INSERT INTO audit(ts,event,details) VALUES(?,?,?)",(now(),event,json.dumps(details)))
def retrieve(c,query,k=3):
    terms=lambda s: re.findall(r"[a-z0-9-]+",s.lower())
    q=Counter(terms(query)); docs=rows(c,"SELECT * FROM docs")
    df=Counter(t for d in docs for t in set(terms(d["title"]+" "+d["body"])))
    def score(d):
        counts=Counter(terms(d["title"]+" "+d["body"]))
        return sum(min(counts[t],3)*v*math.log(1+len(docs)/(1+df[t])) for t,v in q.items() if len(t)>2)
    ranked=sorted([(score(d),d) for d in docs],key=lambda x:x[0],reverse=True)
    return [{"id":d["id"],"title":d["title"],"excerpt":d["body"],"score":round(s,2)} for s,d in ranked[:k] if s>0]
def assess(a,t,stock):
    x=t[-1]; ratios={"Temperature":x["temp"]/a["temp_limit"],"Vibration":x["vibration"]/a["vib_limit"],"Low pressure":a["pressure_min"]/max(x["pressure"],.01)}
    signals=[k for k,v in ratios.items() if v>=1]
    sev=max(ratios.values()); risk=round(min(99,max(1,100/(1+math.exp(max(-700,min(700,-9*(sev-1.04))))))),1)
    baseline=t[max(0,len(t)-13)]
    old=max(baseline["temp"]/a["temp_limit"],baseline["vibration"]/a["vib_limit"],a["pressure_min"]/max(baseline["pressure"],.01))
    elapsed=(datetime.fromisoformat(x["ts"])-datetime.fromisoformat(baseline["ts"])).total_seconds()/3600
    slope=(sev-old)/elapsed if elapsed>=1 else 0
    rul=0 if sev>=1.25 else round((1.25-sev)/slope,1) if slope>.001 else None
    level="Critical" if sev>=1.15 else "Warning" if sev>=.95 else "Healthy"
    root={"Turbine":"Possible bearing wear, lubrication or misalignment","Pump":"Possible suction restriction, cavitation or seal deterioration","Compressor":"Possible cooling, filter or lubrication issue","Transformer":"Possible cooling or loading issue"}[a["type"]] if level!="Healthy" else "No elevated condition observed"
    priority="Urgent" if level=="Critical" else "High" if level=="Warning" else "Routine"
    task=f"Engineer review: {root}. Verify readings, inspect relevant components and confirm site-approved procedure."
    schedule=(datetime.now(timezone.utc)+timedelta(hours=4 if level=="Critical" else 24 if level=="Warning" else 168)).isoformat()
    twin={"model":"Threshold digital-twin surrogate (not a physics simulation)","baseline_index":round(sev,3),"scenarios":[{"name":"Current","stress":round(sev,3)},{"name":"Illustrative 10% lower temperature/vibration","stress":round(max(ratios["Temperature"]*.9,ratios["Vibration"]*.9,ratios["Low pressure"]),3)},{"name":"Illustrative 10% higher temperature/vibration","stress":round(max(ratios["Temperature"]*1.1,ratios["Vibration"]*1.1,ratios["Low pressure"]),3)}]}
    return dict(latest=x,ratios={k:round(v,2) for k,v in ratios.items()},level=level,risk=risk,rul_hours=rul,signals=signals,root_cause=root,priority=priority,task=task,schedule=schedule,part=stock["part"],stock=stock["stock"],reorder_needed=stock["stock"]<=stock["reorder"],twin=twin)
def run_agents(c,aid,create_order=True):
    a=asset(c,aid); t=telemetry(c,aid)
    if not t: raise HTTPException(409,"No sensor readings")
    stock=dict(c.execute("SELECT * FROM inventory WHERE part=?",(a["part"],)).fetchone())
    r=assess(a,t,stock)
    evidence=retrieve(c,a["type"]+" "+r["root_cause"]+" maintenance safety")
    r["evidence"]=evidence
    r["agents"]=[
      {"agent":"Monitoring","output":f'{r["level"]}; threshold signals: '+(", ".join(r["signals"]) or "none")},
      {"agent":"Diagnostics","output":r["root_cause"]+" (hypothesis, not confirmed)"},
      {"agent":"Prediction","output":f'Heuristic risk index {r["risk"]}/100; trend-based time to stress threshold: {r["rul_hours"] if r["rul_hours"] is not None else "unknown"} hours (heuristic proxy)'},
      {"agent":"Maintenance","output":r["priority"]+" priority; "+r["task"]},
      {"agent":"Inventory","output":f'{r["part"]}: {r["stock"]} in stock; reorder review: {r["reorder_needed"]}'},
      {"agent":"Safety","output":"Human approval required; advisory only; confirm site permits, isolation and maintenance criteria."},
      {"agent":"Reporting","output":f'{aid}: {r["level"]}; priority {r["priority"]}; {len(evidence)} retrieved references.'}
    ]
    rid=str(uuid.uuid4()); r.update(run_id=rid,asset_id=aid,ts=now(),order_id=None)
    # One active order per asset; healthy readings do not create orders.
    existing=c.execute("SELECT id FROM orders WHERE asset_id=? AND status IN ('Pending','Approved')",(aid,)).fetchone()
    if create_order and r["level"]!="Healthy" and not existing:
        r["order_id"]="WO-"+uuid.uuid4().hex[:8].upper()
    elif existing: r["order_id"]=existing["id"]
    c.execute("INSERT INTO runs VALUES(?,?,?,?)",(rid,aid,r["ts"],json.dumps(r)))
    if r["order_id"] and not existing:
        c.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?)",(r["order_id"],aid,rid,"Pending",r["priority"],r["task"],a["part"],r["schedule"],now(),None,None))
    log(c,"agent_run",{"asset":aid,"run":rid,"order":r["order_id"]})
    return r
@asynccontextmanager
async def lifespan(app):
    init(); yield
app=FastAPI(title="EnergyAssetIQ MVP",version="0.1.0",lifespan=lifespan)
@app.get("/")
def home(): return FileResponse(ROOT/"static"/"index.html")
@app.get("/api/health")
def health(): return {"status":"ok","mode":"local synthetic advisory MVP"}
@app.get("/api/assets")
def assets():
    with db() as c:
        results=[]
        for a in rows(c,"SELECT * FROM assets"):
            t=telemetry(c,a["id"])
            stock=dict(c.execute("SELECT * FROM inventory WHERE part=?",(a["part"],)).fetchone())
            r=assess(a,t,stock)
            results.append({**a,**r})
        return results
@app.get("/api/assets/{aid}/telemetry")
def history(aid:str):
    with db() as c: asset(c,aid); return telemetry(c,aid,96)
class Reading(BaseModel):
    temp:float=Field(ge=-80,le=600)
    vibration:float=Field(ge=0,le=100)
    pressure:float=Field(gt=0,le=10000)
@app.post("/api/assets/{aid}/telemetry")
def ingest(aid:str,reading:Reading):
    with db() as c:
        asset(c,aid)
        c.execute("INSERT INTO telemetry(asset_id,ts,temp,vibration,pressure) VALUES(?,?,?,?,?)",(aid,now(),reading.temp,reading.vibration,reading.pressure))
        log(c,"telemetry_ingested",{"asset":aid})
        return {"accepted":True}
@app.post("/api/assets/{aid}/analyze")
def analyze(aid:str):
    with db() as c: return run_agents(c,aid)
@app.post("/api/simulate")
def simulate():
    with db() as c:
        out=[]
        for a in rows(c,"SELECT * FROM assets"):
            last=telemetry(c,a["id"])[-1]
            vals=[round(max(.01,last[k]+ random.uniform(-step,step)),2) for k,step in [("temp",1.6),("vibration",.16),("pressure",1.0)]]
            c.execute("INSERT INTO telemetry(asset_id,ts,temp,vibration,pressure) VALUES(?,?,?,?,?)",(a["id"],now(),*vals)); out.append(a["id"])
        log(c,"simulated_readings",{"assets":out})
        return {"assets":out}
@app.get("/api/orders")
def orders():
    with db() as c: return rows(c,"SELECT * FROM orders ORDER BY created DESC")
class Review(BaseModel):
    decision:str
    reviewer:str=Field(min_length=2,max_length=100)
    note:str=Field(min_length=4,max_length=500)
@app.post("/api/orders/{oid}/review")
def review(oid:str,data:Review):
    if data.decision not in ("Approved","Rejected"): raise HTTPException(400,"Invalid decision")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        o=c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
        if not o: raise HTTPException(404,"Unknown order")
        if o["status"]!="Pending": raise HTTPException(409,"Order already reviewed")
        if data.decision=="Approved":
            if c.execute("UPDATE inventory SET stock=stock-1 WHERE part=? AND stock>0",(o["part"],)).rowcount!=1: raise HTTPException(409,"Part unavailable")
        c.execute("UPDATE orders SET status=?,reviewer=?,review_note=? WHERE id=?",(data.decision,data.reviewer,data.note,oid))
        log(c,"order_reviewed",{"order":oid,"decision":data.decision,"reviewer":data.reviewer})
        return {"status":data.decision}
@app.post("/api/orders/{oid}/complete")
def complete(oid:str):
    with db() as c:
        if c.execute("UPDATE orders SET status='Completed' WHERE id=? AND status='Approved'",(oid,)).rowcount!=1: raise HTTPException(409,"Order must be approved")
        log(c,"order_completed",{"order":oid}); return {"status":"Completed"}
@app.get("/api/inventory")
def inventory():
    with db() as c: return rows(c,"SELECT *,stock<=reorder AS reorder_needed FROM inventory")
@app.get("/api/runs")
def runs():
    with db() as c: return [json.loads(x["result"]) for x in rows(c,"SELECT result FROM runs ORDER BY ts DESC LIMIT 50")]
@app.get("/api/audit")
def audit():
    with db() as c: return rows(c,"SELECT * FROM audit ORDER BY id DESC LIMIT 50")
class Question(BaseModel):
    query:str=Field(min_length=3,max_length=500)
@app.post("/api/assistant")
def assistant(q:Question):
    with db() as c:
        refs=retrieve(c,q.query)
        return {"answer":"Relevant excerpts from the demonstration knowledge base:\n"+"\n".join(f'[{r["id"]}] {r["excerpt"]}' for r in refs) if refs else "No relevant evidence found. Consult an authorized engineer and approved documentation.","sources":refs,"mode":"Extractive retrieval; no external LLM"}
class Document(BaseModel):
    title:str=Field(min_length=2,max_length=150)
    body:str=Field(min_length=20,max_length=10000)
@app.post("/api/documents")
def document(d:Document):
    with db() as c:
        did="D-"+uuid.uuid4().hex[:8]
        c.execute("INSERT INTO docs VALUES(?,?,?)",(did,d.title,d.body));log(c,"document_added",{"id":did})
        return {"id":did}

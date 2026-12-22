import os, tempfile, unittest
from fastapi.testclient import TestClient
from app import main

class MVPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        main.DB=os.path.join(self.tmp.name,"test.db")
        self.client=TestClient(main.app)
        self.client.__enter__()
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
    def test_dashboard_seed_and_history(self):
        self.assertEqual(self.client.get("/").status_code,200)
        a=self.client.get("/api/assets").json()
        self.assertEqual(len(a),4)
        self.assertEqual(len(self.client.get("/api/assets/GT-101/telemetry").json()),48)
        self.assertIn("scenarios",a[0]["twin"])
    def test_analysis_order_inventory_review_and_audit(self):
        c=self.client
        r=c.post("/api/assets/GT-101/analyze").json()
        self.assertEqual(len(r["agents"]),7)
        self.assertEqual(r["level"],"Critical")
        oid=r["order_id"]; self.assertTrue(oid)
        self.assertEqual(c.post("/api/assets/GT-101/analyze").json()["order_id"],oid)
        self.assertEqual(len(c.get("/api/orders").json()),1)
        self.assertEqual(c.post(f"/api/orders/{oid}/review",json={"decision":"Approved","reviewer":"Engineer","note":"Reviewed demonstration safety"}).status_code,200)
        self.assertEqual(c.get("/api/inventory").json()[0]["stock"],3)
        self.assertEqual(c.post(f"/api/orders/{oid}/review",json={"decision":"Approved","reviewer":"Engineer","note":"Duplicate"}).status_code,409)
        self.assertEqual(c.post(f"/api/orders/{oid}/complete").json()["status"],"Completed")
        self.assertTrue(c.get("/api/audit").json())
    def test_healthy_no_order(self):
        r=self.client.post("/api/assets/TR-402/analyze").json()
        self.assertEqual(r["level"],"Healthy"); self.assertIsNone(r["order_id"])
    def test_ingestion_and_simulation(self):
        c=self.client
        self.assertEqual(c.post("/api/assets/P-204/telemetry",json={"temp":80,"vibration":5,"pressure":40}).status_code,200)
        self.assertEqual(c.get("/api/assets/P-204/telemetry").json()[-1]["temp"],80)
        self.assertEqual(c.post("/api/assets/P-204/telemetry",json={"temp":80,"vibration":-1,"pressure":40}).status_code,422)
        self.assertEqual(c.post("/api/assets/UNKNOWN/analyze").status_code,404)
        self.assertEqual(len(c.post("/api/simulate").json()["assets"]),4)
    def test_retrieval_persistence(self):
        c=self.client
        r=c.post("/api/assistant",json={"query":"turbine vibration bearing"}).json()
        self.assertTrue(any(s["id"]=="M-01" for s in r["sources"]))
        self.assertFalse(c.post("/api/assistant",json={"query":"zzzzxxyy"}).json()["sources"])
        did=c.post("/api/documents",json={"title":"Unique reference","body":"Zirconium calibration marker used in synthetic test."}).json()["id"]
        self.assertIn(did,[r["id"] for r in c.post("/api/assistant",json={"query":"zirconium calibration marker"}).json()["sources"]])
    def test_reject_no_stock_decrement(self):
        c=self.client
        oid=c.post("/api/assets/GT-101/analyze").json()["order_id"]
        self.assertEqual(c.post(f"/api/orders/{oid}/review",json={"decision":"Rejected","reviewer":"Engineer","note":"Demo rejection"}).status_code,200)
        self.assertEqual(c.get("/api/inventory").json()[0]["stock"],4)
    def test_unavailable_part_blocks_approval(self):
        c=self.client
        with main.db() as db: db.execute("UPDATE inventory SET stock=0 WHERE part='BRG-01'")
        oid=c.post("/api/assets/GT-101/analyze").json()["order_id"]
        self.assertEqual(c.post(f"/api/orders/{oid}/review",json={"decision":"Approved","reviewer":"Engineer","note":"Demo review"}).status_code,409)
        self.assertEqual(c.get("/api/orders").json()[0]["status"],"Pending")

if __name__=="__main__": unittest.main()

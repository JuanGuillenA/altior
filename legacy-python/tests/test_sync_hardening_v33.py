import hashlib, json, os, tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient

class SyncHardeningV33Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ['ALTIOR_SYNC_DB'] = str(Path(cls.tmp.name) / 'server.db')
        os.environ['ALTIOR_SYNC_TOKENS'] = json.dumps({'a'*40:'firm-A'})
        import altior.sync_server as mod
        mod.DB_PATH = Path(os.environ['ALTIOR_SYNC_DB'])
        mod.initialize()
        cls.mod = mod
        cls.client = TestClient(mod.app)
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def event(self, event_id, payload, created_at='2026-10-20T12:00:00Z'):
        raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        return {'event_id':event_id,'entity_type':'case','entity_id':'case-1','operation':'UPDATE','payload':payload,'payload_sha256':hashlib.sha256(raw).hexdigest(),'created_at':created_at}
    def test_naive_timestamp_rejected(self):
        ev=self.event('event-naive-01', {'title':'x'}, '2026-10-20T12:00:00')
        r=self.client.post('/v1/sync/events',headers={'Authorization':'Bearer '+'a'*40},json={'events':[ev]})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()['results'][0]['status'],'rechazado')
        self.assertIn('zona horaria',r.json()['results'][0]['reason'])
    def test_aggregate_batch_limit(self):
        events = [self.event(f"event-large-{i:02d}", {"notes": chr(96+i)*900_000}) for i in range(1, 13)]
        r=self.client.post('/v1/sync/events',headers={'Authorization':'Bearer '+'a'*40},json={'events':events})
        self.assertEqual(r.status_code,413)
    def test_health_explicitly_not_production(self):
        r=self.client.get('/health')
        self.assertFalse(r.json()['production_ready'])

import hashlib, json, os, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fastapi.testclient import TestClient

class SyncServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ['ALTIOR_SYNC_DB'] = str(Path(cls.tmp.name) / 'server.db')
        os.environ['ALTIOR_SYNC_TOKENS'] = json.dumps({'a'*40:'firm-A','b'*40:'firm-B'})
        import altior.sync_server as mod
        mod.DB_PATH = Path(os.environ['ALTIOR_SYNC_DB'])
        mod.initialize()
        cls.mod = mod
        cls.client = TestClient(mod.app)
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def setUp(self):
        with self.mod._connect() as c:
            c.execute('DELETE FROM sync_events')
    def event(self, event_id='event-0001', payload=None):
        payload = payload if payload is not None else {'status':'En trámite','title':'Prueba'}
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
        return {'event_id':event_id,'entity_type':'case','entity_id':'case-1','operation':'UPDATE','payload':payload,'payload_sha256':hashlib.sha256(raw).hexdigest(),'created_at':'2026-10-20T12:00:00Z'}
    def test_requires_auth(self):
        self.assertEqual(self.client.post('/v1/sync/events', json={'events':[self.event()]}).status_code, 401)
    def test_push_pull_and_tenant_isolation(self):
        r=self.client.post('/v1/sync/events', headers={'Authorization':'Bearer '+'a'*40}, json={'events':[self.event()]})
        self.assertEqual(r.status_code, 200); self.assertEqual(r.json()['results'][0]['status'], 'aceptado')
        other=self.client.get('/v1/sync/events', headers={'Authorization':'Bearer '+'b'*40})
        self.assertEqual(other.json()['events'], [])
        own=self.client.get('/v1/sync/events', headers={'Authorization':'Bearer '+'a'*40})
        self.assertEqual(len(own.json()['events']), 1)
    def test_idempotent_retry(self):
        ev=self.event('event-retry-01')
        headers={'Authorization':'Bearer '+'a'*40}
        self.client.post('/v1/sync/events', headers=headers, json={'events':[ev]})
        r=self.client.post('/v1/sync/events', headers=headers, json={'events':[ev]})
        self.assertEqual(r.json()['results'][0]['status'], 'duplicado_idempotente')
    def test_concurrent_retry_is_atomic_and_idempotent(self):
        ev = self.event('event-concurrent-01', {'id':'case-1','status':'En trámite'})
        headers = {'Authorization':'Bearer '+'a'*40}
        def submit(_):
            return self.client.post('/v1/sync/events', headers=headers, json={'events':[ev]})
        with ThreadPoolExecutor(max_workers=8) as pool:
            responses = list(pool.map(submit, range(8)))
        self.assertTrue(all(r.status_code == 200 for r in responses))
        statuses = [r.json()['results'][0]['status'] for r in responses]
        self.assertEqual(statuses.count('aceptado'), 1)
        self.assertEqual(statuses.count('duplicado_idempotente'), 7)
        with self.mod._connect() as c:
            count = c.execute("SELECT COUNT(*) FROM sync_events WHERE firm_id=? AND event_id=?", ('firm-A','event-concurrent-01')).fetchone()[0]
        self.assertEqual(count, 1)

    def test_token_is_stored_as_hash_and_can_be_revoked(self):
        raw = 'revocable-token-' + ('z' * 40)
        self.mod.provision_token(raw, 'firm-A')
        headers = {'Authorization': 'Bearer ' + raw}
        self.assertEqual(self.client.get('/v1/sync/events', headers=headers).status_code, 200)
        with self.mod._connect() as c:
            row = c.execute("SELECT token_hash,active FROM sync_api_tokens WHERE firm_id=? AND token_hash=?", ('firm-A', hashlib.sha256(raw.encode()).hexdigest())).fetchone()
            self.assertIsNotNone(row)
            self.assertNotEqual(row['token_hash'], raw)
            self.assertEqual(row['active'], 1)
        self.assertTrue(self.mod.revoke_token(raw))
        self.assertEqual(self.client.get('/v1/sync/events', headers=headers).status_code, 401)
        self.mod.initialize()  # reiniciar la inicialización no debe reactivar tokens revocados
        self.assertEqual(self.client.get('/v1/sync/events', headers=headers).status_code, 401)
        self.assertFalse(self.mod.revoke_token(raw))

    def test_expired_token_is_rejected(self):
        raw = 'expired-token-' + ('y' * 40)
        self.mod.provision_token(raw, 'firm-A', '2000-01-01T00:00:00+00:00')
        r = self.client.get('/v1/sync/events', headers={'Authorization':'Bearer '+raw})
        self.assertEqual(r.status_code, 401)

    def test_token_expiration_requires_timezone(self):
        with self.assertRaises(ValueError):
            self.mod.provision_token('timezone-token-' + ('x' * 40), 'firm-A', '2099-01-01T00:00:00')

    def test_rejects_bad_hash(self):
        ev=self.event('event-bad-hash'); ev['payload_sha256']='0'*64
        r=self.client.post('/v1/sync/events', headers={'Authorization':'Bearer '+'a'*40}, json={'events':[ev]})
        self.assertEqual(r.json()['results'][0]['status'], 'rechazado')
    def test_rejects_unsupported_entity_type(self):
        ev=self.event('event-unsupported'); ev['entity_type']='legal_article'
        headers={'Authorization':'Bearer '+'a'*40}
        r=self.client.post('/v1/sync/events',headers=headers,json={'events':[ev]})
        self.assertEqual(r.json()['results'][0]['status'],'rechazado')
        self.assertIn('no soportado',r.json()['results'][0]['reason'])

    def test_rejects_payload_entity_id_mismatch(self):
        ev=self.event('event-id-mismatch',{'id':'another-case','matter':'Civil'})
        raw=json.dumps(ev['payload'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        ev['payload_sha256']=hashlib.sha256(raw).hexdigest()
        headers={'Authorization':'Bearer '+'a'*40}
        r=self.client.post('/v1/sync/events',headers=headers,json={'events':[ev]})
        self.assertEqual(r.json()['results'][0]['status'],'rechazado')
        self.assertIn('no coincide',r.json()['results'][0]['reason'])

    def test_rejects_invalid_timestamp(self):
        ev=self.event('event-bad-time'); ev['created_at']='no-es-fecha'
        headers={'Authorization':'Bearer '+'a'*40}
        r=self.client.post('/v1/sync/events',headers=headers,json={'events':[ev]})
        self.assertEqual(r.json()['results'][0]['status'],'rechazado')

    def test_rejects_oversized_payload(self):
        ev=self.event('event-too-large',{'notes':'x'*(1_000_010)})
        raw=json.dumps(ev['payload'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        ev['payload_sha256']=hashlib.sha256(raw).hexdigest()
        headers={'Authorization':'Bearer '+'a'*40}
        r=self.client.post('/v1/sync/events',headers=headers,json={'events':[ev]})
        self.assertEqual(r.json()['results'][0]['status'],'rechazado')
        self.assertIn('1 MB',r.json()['results'][0]['reason'])

    def test_rejects_short_or_unknown_token(self):
        r=self.client.get('/v1/sync/events', headers={'Authorization':'Bearer '+'x'*40})
        self.assertEqual(r.status_code, 401)

if __name__ == '__main__': unittest.main()

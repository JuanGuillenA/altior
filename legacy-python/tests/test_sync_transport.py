import hashlib, json, tempfile, unittest
from pathlib import Path
import httpx
from altior.database import Database
from altior.service import AltiorService
from altior.sync import SyncService
from altior.sync_transport import SyncTransportClient, SyncTransportError, canonical_json

class SyncTransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=Database(self.root/'local.sqlite'); helper=AltiorService(self.db,'unused')
        self.firm=helper.create_firm('Firma transporte'); self.svc=AltiorService(self.db,self.firm)
        self.sync=SyncService(self.db,self.firm)
    def tearDown(self): self.tmp.cleanup()
    def make_client(self, handler):
        hc=httpx.Client(base_url='http://testserver', transport=httpx.MockTransport(handler))
        return SyncTransportClient(self.db,self.sync,'http://testserver','x'*40,client=hc)
    def test_requires_https_for_non_local_host(self):
        with self.assertRaises(ValueError): SyncTransportClient(self.db,self.sync,'http://sync.example.com','x'*40)
    def test_push_maps_acceptance_and_canonical_payload_hash(self):
        cid=self.svc.create_client('Cliente Sync')
        captured={}
        def handler(req):
            captured.update(json.loads(req.content))
            return httpx.Response(200,json={'firm_id':self.firm,'results':[{'event_id':captured['events'][0]['event_id'],'status':'aceptado'}]})
        client=self.make_client(handler)
        result=client.push_pending()
        self.assertEqual(result['accepted'],1)
        ev=captured['events'][0]
        self.assertEqual(ev['payload_sha256'],hashlib.sha256(canonical_json(ev['payload']).encode()).hexdigest())
        row=next(x for x in self.sync.list_outbox() if x['event_id']==ev['event_id'])
        self.assertEqual(row['status'],'Sincronizado')
        client.close()
    def test_network_error_keeps_event_retryable(self):
        self.svc.create_client('Cliente Error')
        def handler(req): raise httpx.ConnectError('sin red',request=req)
        client=self.make_client(handler)
        with self.assertRaises(SyncTransportError): client.push_pending()
        self.assertTrue(any(x['status']=='Error' for x in self.sync.list_outbox()))
        client.close()
    def test_pull_stores_pending_review_and_validates_hash(self):
        payload={'full_name':'Remoto'}; digest=hashlib.sha256(canonical_json(payload).encode()).hexdigest()
        def handler(req):
            return httpx.Response(200,json={'firm_id':self.firm,'events':[{'event_id':'remote-event-01','entity_type':'client','entity_id':'c-1','operation':'INSERT','payload':payload,'payload_sha256':digest,'created_at':'2026-10-20T12:00:00+00:00'}]})
        client=self.make_client(handler); result=client.pull_inbox()
        self.assertEqual(result['stored_new'],1)
        inbox=client.list_inbox(); self.assertEqual(inbox[0]['payload'],payload)
        self.assertEqual(inbox[0]['status'],'Pendiente de revisión')
        client.close()
    def test_inbox_review_requires_reason_and_is_firm_scoped(self):
        payload={'full_name':'Remoto'}; digest=hashlib.sha256(canonical_json(payload).encode()).hexdigest()
        def handler(req): return httpx.Response(200,json={'events':[{'event_id':'remote-event-02','entity_type':'client','entity_id':'c-2','operation':'INSERT','payload':payload,'payload_sha256':digest,'created_at':'2026-10-20T12:00:00+00:00'}]})
        client=self.make_client(handler); client.pull_inbox()
        with self.assertRaises(ValueError): client.mark_inbox_reviewed('remote-event-02','Revisado','')
        client.mark_inbox_reviewed('remote-event-02','Revisado','Verificado por administración')
        self.assertEqual(client.list_inbox(),[])
        other=AltiorService(self.db,'unused').create_firm('Otra firma'); other_sync=SyncService(self.db,other)
        other_client=SyncTransportClient(self.db,other_sync,'http://testserver','y'*40,client=httpx.Client(base_url='http://testserver',transport=httpx.MockTransport(handler)))
        self.assertEqual(other_client.list_inbox(),[])
        client.close(); other_client.close()

if __name__=='__main__': unittest.main()

import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.documents import DocumentService
from altior.email import EmailService
from altior.whatsapp import WhatsAppService
from altior.judicial_portal import JudicialPortalService
from altior.sync import SyncService

class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.db=Database(self.root/'db.sqlite')
        helper=AltiorService(self.db,'unused'); self.firm=helper.create_firm('Firma A'); self.svc=AltiorService(self.db,self.firm)
        self.docs=DocumentService(self.db,self.firm); self.email=EmailService(self.db,self.firm); self.wa=WhatsAppService(self.db,self.firm); self.judicial=JudicialPortalService(self.db,self.firm)
        self.sync=SyncService(self.db,self.firm)
    def tearDown(self): self.tmp.cleanup()
    def test_client_insert_auto_queued(self):
        self.svc.create_client('Cliente Uno')
        rows=self.sync.list_outbox(); self.assertTrue(any(r['entity_type']=='client' and r['operation']=='INSERT' for r in rows))
    def test_case_insert_auto_queued(self):
        client=self.svc.create_client('Cliente Uno'); self.svc.create_case(client,'Materia')
        self.assertTrue(any(r['entity_type']=='case' and r['operation']=='INSERT' for r in self.sync.list_outbox()))
    def test_update_auto_queued(self):
        client=self.svc.create_client('Cliente Uno')
        with self.db.connect() as c:c.execute("UPDATE clients SET notes='updated' WHERE firm_id=? AND id=?",(self.firm,client))
        self.assertTrue(any(r['entity_type']=='client' and r['operation']=='UPDATE' for r in self.sync.list_outbox()))
    def test_manual_queue_validation(self):
        with self.assertRaises(ValueError): self.sync.queue('case','')
        with self.assertRaises(ValueError): self.sync.queue('case','id','UPSERT')
    def test_conflict_requires_resolution_note(self):
        event=self.sync.queue('case','case-1'); conflict=self.sync.register_conflict(event,remote_revision='r2',remote_payload={'x':2},local_payload={'x':1})
        with self.assertRaises(ValueError): self.sync.resolve_conflict(conflict,'Resuelto conservando local','')
        self.sync.resolve_conflict(conflict,'Resuelto conservando local','Se verificó la versión local')
        self.assertEqual(self.sync.list_conflicts(),[])
        self.assertEqual(next(r for r in self.sync.list_outbox() if r['event_id']==event)['status'],'Pendiente')
    def test_keep_remote_marks_event_synced(self):
        event=self.sync.queue('case','case-1'); conflict=self.sync.register_conflict(event)
        self.sync.resolve_conflict(conflict,'Resuelto conservando remoto','Se confirmó la versión remota')
        self.assertEqual(next(r for r in self.sync.list_outbox() if r['event_id']==event)['status'],'Sincronizado')
    def test_tenant_isolation(self):
        event=self.sync.queue('case','secret-case'); otherfirm=AltiorService(self.db,'unused').create_firm('Firma B'); other=SyncService(self.db,otherfirm)
        self.assertEqual(other.list_outbox(),[])
        with self.assertRaises(ValueError): other.mark_result(event,'Sincronizado')
    def test_counts(self):
        self.sync.queue('case','a'); self.assertGreaterEqual(self.sync.counts()['Pendiente'],1)
    def test_status_validation(self):
        event=self.sync.queue('case','a')
        with self.assertRaises(ValueError): self.sync.mark_result(event,'DONE')


    def test_transport_batch_has_idempotency_and_hash(self):
        client=self.svc.create_client('Transport Cliente')
        batch=self.sync.build_transport_batch()
        item=next(x for x in batch if x['entity_type']=='client' and x['entity_id']==client)
        self.assertEqual(item['event_id'],item['idempotency_key'])
        self.assertEqual(len(item['payload_sha256']),64)
        self.assertEqual(item['payload']['full_name'],'Transport Cliente')

    def test_transport_batch_excludes_other_firm(self):
        event=self.sync.queue('client','private-client','UPDATE')
        otherfirm=AltiorService(self.db,'unused').create_firm('Firma B')
        other=SyncService(self.db,otherfirm)
        self.assertNotIn(event,[x['event_id'] for x in other.build_transport_batch()])

    def test_acknowledge_remote_only_known_events(self):
        event=self.sync.queue('client','c-1','UPDATE')
        otherfirm=AltiorService(self.db,'unused').create_firm('Firma B')
        other=SyncService(self.db,otherfirm)
        result=other.acknowledge_remote([{'event_id':event,'status':'Sincronizado'},{'event_id':'fake','status':'Sincronizado'}])
        self.assertEqual(result,{'accepted':0,'rejected':2})
        result=self.sync.acknowledge_remote([{'event_id':event,'status':'Sincronizado'}])
        self.assertEqual(result,{'accepted':1,'rejected':0})

    def test_transport_batch_limit(self):
        with self.assertRaises(ValueError): self.sync.build_transport_batch(0)

if __name__=='__main__':unittest.main()

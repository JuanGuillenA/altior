import hashlib, json, tempfile, unittest
from pathlib import Path
import httpx
from altior.database import Database
from altior.service import AltiorService
from altior.sync import SyncService
from altior.sync_transport import SyncTransportClient, canonical_json
from altior.sync_reconcile import SyncReconciler

class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'x.db')
        self.firm=AltiorService(self.db,'x').create_firm('Firma A'); self.svc=AltiorService(self.db,self.firm)
        self.sync=SyncService(self.db,self.firm)
        hc=httpx.Client(base_url='http://testserver',transport=httpx.MockTransport(lambda req:httpx.Response(200,json={})))
        self.transport=SyncTransportClient(self.db,self.sync,'http://testserver','x'*40,client=hc)
        self.rec=SyncReconciler(self.db,self.firm)
    def tearDown(self): self.transport.close(); self.tmp.cleanup()
    def inbox(self, kind, entity_id, op, payload):
        raw=canonical_json(payload); digest=hashlib.sha256(raw.encode()).hexdigest()
        with self.db.connect() as c:
            c.execute("INSERT INTO sync_inbox(firm_id,event_id,entity_type,entity_id,operation,payload_json,payload_sha256,created_at,status) VALUES(?,?,?,?,?,?,?,?,?)",
                      (self.firm,'evt-'+entity_id,kind,entity_id,op,raw,digest,'2026-10-20T12:00:00Z','Revisado'))
            c.execute("CREATE TABLE IF NOT EXISTS sync_inbox_review_audit(firm_id TEXT,event_id TEXT,status TEXT,note TEXT,reviewed_at TEXT DEFAULT CURRENT_TIMESTAMP)")
            c.execute("INSERT INTO sync_inbox_review_audit(firm_id,event_id,status,note) VALUES(?,?,?,?)",(self.firm,'evt-'+entity_id,'Revisado','Revisión de prueba'))
        return 'evt-'+entity_id
    def test_applies_reviewed_client_insert(self):
        eid=self.inbox('client','remote-c1','INSERT',{'id':'remote-c1','full_name':'Cliente remoto','email':'a@example.com'})
        result=self.rec.apply_reviewed(eid); self.assertEqual(result['status'],'Aplicado')
        with self.db.connect() as c: self.assertEqual(c.execute('SELECT full_name FROM clients WHERE firm_id=? AND id=?',(self.firm,'remote-c1')).fetchone()[0],'Cliente remoto')
    def test_requires_review_before_apply(self):
        eid=self.inbox('client','remote-c2','INSERT',{'id':'remote-c2','full_name':'Cliente'})
        with self.db.connect() as c: c.execute("UPDATE sync_inbox SET status='Pendiente de revisión' WHERE event_id=?",(eid,))
        with self.assertRaises(ValueError): self.rec.apply_reviewed(eid)
    def test_existing_different_row_creates_conflict_no_overwrite(self):
        cid=self.svc.create_client('Nombre local')
        eid=self.inbox('client',cid,'UPDATE',{'id':cid,'full_name':'Nombre remoto'})
        result=self.rec.apply_reviewed(eid); self.assertEqual(result['status'],'Conflicto')
        self.assertEqual(len(self.rec.list_conflicts()),1)
        self.assertEqual(self.svc.list_clients()[0]['full_name'],'Nombre local')
    def test_conflict_requires_explicit_decision_and_justification(self):
        cid=self.svc.create_client('Nombre local')
        eid=self.inbox('client',cid,'UPDATE',{'id':cid,'full_name':'Nombre remoto'})
        result=self.rec.apply_reviewed(eid)
        with self.assertRaises(ValueError): self.rec.resolve_conflict(result['conflict_id'],'remoto','')
        with self.assertRaises(ValueError): self.rec.resolve_conflict(result['conflict_id'],'merge','justificación suficiente')

    def test_conflict_can_keep_local_with_audit(self):
        cid=self.svc.create_client('Nombre local')
        eid=self.inbox('client',cid,'UPDATE',{'id':cid,'full_name':'Nombre remoto'})
        result=self.rec.apply_reviewed(eid)
        resolved=self.rec.resolve_conflict(result['conflict_id'],'local','Se conserva versión revisada local')
        self.assertEqual(resolved['status'],'Resuelto')
        self.assertEqual(self.svc.list_clients()[0]['full_name'],'Nombre local')
        self.assertEqual(len(self.rec.list_conflicts()),0)

    def test_conflict_can_accept_remote_with_audit(self):
        cid=self.svc.create_client('Nombre local')
        eid=self.inbox('client',cid,'UPDATE',{'id':cid,'full_name':'Nombre remoto'})
        result=self.rec.apply_reviewed(eid)
        resolved=self.rec.resolve_conflict(result['conflict_id'],'remoto','Cambio confirmado con el expediente')
        self.assertEqual(resolved['decision'],'remoto')
        with self.db.connect() as c:
            row=c.execute('SELECT full_name FROM clients WHERE firm_id=? AND id=?',(self.firm,cid)).fetchone()
            event=c.execute("SELECT action FROM audit_events WHERE firm_id=? AND entity_id=? ORDER BY rowid DESC LIMIT 1",(self.firm,cid)).fetchone()
        self.assertEqual(row['full_name'],'Nombre remoto')
        self.assertEqual(event['action'],'sync_conflict_accept_remote')

    def test_conflict_cannot_be_resolved_across_firms(self):
        cid=self.svc.create_client('Nombre local')
        eid=self.inbox('client',cid,'UPDATE',{'id':cid,'full_name':'Nombre remoto'})
        result=self.rec.apply_reviewed(eid)
        other_firm=AltiorService(self.db,'x').create_firm('Firma B')
        other=SyncReconciler(self.db,other_firm)
        with self.assertRaises(ValueError): other.resolve_conflict(result['conflict_id'],'local','Justificación suficientemente larga')

    def test_case_requires_client_in_same_firm(self):
        eid=self.inbox('case','case-x','INSERT',{'id':'case-x','client_id':'not-here','case_code':'ALT-2026-0999','matter':'Civil','status':'Iniciado'})
        with self.assertRaises(ValueError): self.rec.apply_reviewed(eid)
    def test_unsupported_entity_not_applied(self):
        eid=self.inbox('fee_payment','pay-x','INSERT',{'id':'pay-x'})
        with self.assertRaises(ValueError): self.rec.apply_reviewed(eid)
    def test_delete_archives_client_not_physical_delete(self):
        cid=self.svc.create_client('Archivar')
        eid=self.inbox('client',cid,'DELETE',{'_tombstone':True,'id':cid})
        self.assertEqual(self.rec.apply_reviewed(eid)['status'],'Aplicado')
        with self.db.connect() as c: row=c.execute('SELECT archived_at FROM clients WHERE id=?',(cid,)).fetchone()
        self.assertIsNotNone(row['archived_at'])

if __name__=='__main__': unittest.main()

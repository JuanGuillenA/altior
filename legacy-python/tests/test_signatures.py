import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.documents import DocumentService
from altior.signatures import SignatureService

class SignatureTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'db.sqlite'); self.s=AltiorService(self.db,'unused'); self.firm=self.s.create_firm('Firma A'); self.svc=AltiorService(self.db,self.firm); self.client=self.svc.create_client('Cliente'); self.case=self.svc.create_case(self.client,'Asunto'); self.docs=DocumentService(self.db,self.firm); self.sig=SignatureService(self.db,self.firm)
  self.writing=self.docs.create_writing('Escrito de prueba','Contenido de prueba',client_id=self.client,case_id=self.case['id'])
 def tearDown(self): self.tmp.cleanup()
 def test_create_and_list(self):
  rid=self.sig.create_request('writing',self.writing,'Abogada','a@example.com','Proveedor X'); rows=self.sig.list_requests(); self.assertEqual(rows[0]['id'],rid); self.assertEqual(rows[0]['status'],'Preparado')
 def test_requires_signer(self):
  with self.assertRaises(ValueError): self.sig.create_request('writing',self.writing,'  ')
 def test_invalid_source(self):
  with self.assertRaises(ValueError): self.sig.create_request('document','bad-id','Firmante')
 def test_transition_to_provider(self):
  rid=self.sig.create_request('writing',self.writing,'Firmante'); self.sig.transition(rid,'Pendiente de proveedor'); self.assertEqual(self.sig.list_requests()[0]['status'],'Pendiente de proveedor')
 def test_no_fake_signed_state(self):
  rid=self.sig.create_request('writing',self.writing,'Firmante'); self.sig.transition(rid,'Pendiente de proveedor')
  with self.assertRaises(ValueError): self.sig.transition(rid,'Firmado verificado',provider_reference='ref')
 def test_verified_signature_requires_provider_and_file(self):
  rid=self.sig.create_request('writing',self.writing,'Firmante'); self.sig.transition(rid,'Pendiente de proveedor')
  f=Path(self.tmp.name)/'signed.pdf'; f.write_bytes(b'%PDF- test signed output')
  with self.assertRaises(ValueError): self.sig.transition(rid,'Firmado verificado',signed_file_path=str(f))
  digest=self.sig.transition(rid,'Firmado verificado',provider_reference='provider-ref-123',signed_file_path=str(f))
  self.assertEqual(len(digest),64); self.assertEqual(self.sig.list_requests()[0]['status'],'Firmado verificado')
 def test_firm_isolation(self):
  rid=self.sig.create_request('writing',self.writing,'Firmante'); other=SignatureService(self.db,self.s.create_firm('Firma B'))
  self.assertEqual(other.list_requests(),[])
  with self.assertRaises(ValueError): other.transition(rid,'Pendiente de proveedor')
 def test_invalid_transition(self):
  rid=self.sig.create_request('writing',self.writing,'Firmante')
  with self.assertRaises(ValueError): self.sig.transition(rid,'Firmado verificado')

if __name__=='__main__': unittest.main()

import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.email import EmailService

class EmailTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Database(Path(self.tmp.name)/'test.db')
        self.svc=AltiorService(self.db,'unused');self.firm=self.svc.create_firm('Firma A');self.svc2=AltiorService(self.db,self.firm)
        self.client=self.svc2.create_client('Cliente Uno',email='cliente@example.com')
        self.email=EmailService(self.db,self.firm)
    def tearDown(self): self.tmp.cleanup()
    def test_create_draft_and_list(self):
        mid=self.email.create_draft('destino@example.com','Asunto','Texto',client_id=self.client)
        rows=self.email.list_messages()
        self.assertEqual(rows[0]['id'],mid);self.assertEqual(rows[0]['status'],'Borrador')
    def test_requires_recipient(self):
        with self.assertRaises(ValueError):self.email.create_draft('','Asunto','Texto')
    def test_requires_subject(self):
        with self.assertRaises(ValueError):self.email.create_draft('a@b.com','','Texto')
    def test_queue_only_draft(self):
        mid=self.email.create_draft('a@b.com','Asunto','Texto');self.email.queue(mid)
        self.assertEqual(self.email.list_messages()[0]['status'],'En cola')
        with self.assertRaises(ValueError):self.email.queue(mid)
    def test_tenant_isolation(self):
        mid=self.email.create_draft('a@b.com','Asunto privado','Texto')
        other=EmailService(self.db,self.svc.create_firm('Firma B'))
        self.assertEqual(other.list_messages(),[])
        with self.assertRaises(ValueError):other.queue(mid)
    def test_received_idempotency(self):
        a=self.email.record_received('a@b.com','me@b.com','hola','texto',external_message_id='msg-1')
        b=self.email.record_received('a@b.com','me@b.com','hola','texto duplicado',external_message_id='msg-1')
        self.assertEqual(a,b);self.assertEqual(len(self.email.list_messages()),1)
    def test_service_permissions_are_enforced_after_login(self):
        self.email.set_session('readonly-user', 'Solo lectura')
        with self.assertRaises(PermissionError):
            self.email.create_draft('destino@example.com', 'Privado', 'Texto')
        self.assertEqual(self.email.list_messages(), [])

    def test_email_read_permission_denied_for_accounting_role(self):
        self.email.set_session('accounting-user', 'Contabilidad')
        with self.assertRaises(PermissionError):
            self.email.list_messages()

    def test_case_client_consistency(self):
        case=self.svc2.create_case(self.client,'Asunto de prueba')['id']
        other_client=self.svc2.create_client('Cliente Dos')
        with self.assertRaises(ValueError):self.email.create_draft('a@b.com','Asunto','Texto',client_id=other_client,case_id=case)
    def test_archive(self):
        mid=self.email.create_draft('a@b.com','Asunto','Texto');self.email.archive(mid)
        self.assertEqual(self.email.list_messages(),[])
        self.assertEqual(self.email.list_messages(include_archived=True)[0]['status'],'Archivado')

if __name__=='__main__':unittest.main()

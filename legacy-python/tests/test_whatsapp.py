import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.whatsapp import WhatsAppService, normalize_phone

class WhatsAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'db.sqlite')
        helper=AltiorService(self.db,'unused'); self.firm=helper.create_firm('Firma A'); self.svc=AltiorService(self.db,self.firm)
        self.client=self.svc.create_client('Cliente Uno',phone='0991234567')
        self.wa=WhatsAppService(self.db,self.firm)
    def tearDown(self): self.tmp.cleanup()
    def test_normalize_ec_phone(self): self.assertEqual(normalize_phone('099 123 4567'),'593991234567')
    def test_invalid_phone(self):
        with self.assertRaises(ValueError): normalize_phone('abc')
    def test_contact_consent_required(self):
        self.wa.set_contact(self.client,'0991234567','No registrado')
        with self.assertRaises(ValueError): self.wa.prepare_message(self.client,'Hola')
    def test_prepare_and_url(self):
        self.wa.set_contact(self.client,'0991234567','Autorizado','Autorizó contacto')
        msg=self.wa.prepare_message(self.client,'Hola, ¿cómo está?')
        url=self.wa.wa_url(msg['id'])
        self.assertIn('https://wa.me/593991234567?text=',url)
        self.assertIn('Preparado para abrir',[x['status'] for x in self.wa.list_messages()])
    def test_empty_message(self):
        self.wa.set_contact(self.client,'0991234567','Autorizado')
        with self.assertRaises(ValueError): self.wa.prepare_message(self.client,'  ')
    def test_case_client_consistency(self):
        self.wa.set_contact(self.client,'0991234567','Autorizado')
        other=self.svc.create_client('Cliente Dos'); case=self.svc.create_case(self.client,'Asunto')['id']
        with self.assertRaises(ValueError): self.wa.prepare_message(other,'Hola',case_id=case)
    def test_manual_sent_transition(self):
        self.wa.set_contact(self.client,'0991234567','Autorizado')
        m=self.wa.prepare_message(self.client,'Hola')
        with self.assertRaises(ValueError): self.wa.record_user_sent(m['id'])
        self.wa.wa_url(m['id']); self.wa.record_user_sent(m['id'],external_reference='manual')
        self.assertEqual(self.wa.list_messages()[0]['status'],'Registrado como enviado por usuario')
    def test_tenant_isolation(self):
        self.wa.set_contact(self.client,'0991234567','Autorizado');m=self.wa.prepare_message(self.client,'Privado')
        other=WhatsAppService(self.db,AltiorService(self.db,'unused').create_firm('Firma B'))
        self.assertEqual(other.list_messages(),[])
        with self.assertRaises(ValueError): other.wa_url(m['id'])
    def test_service_permissions_are_enforced_after_login(self):
        self.wa.set_session('readonly-user', 'Solo lectura')
        with self.assertRaises(PermissionError):
            self.wa.set_contact(self.client, '0991234567', 'Autorizado')
        self.assertEqual(self.wa.list_messages(), [])

    def test_assistant_can_read_but_cannot_prepare_whatsapp(self):
        self.wa.set_session('assistant-user', 'Asistente')
        self.assertEqual(self.wa.list_messages(), [])
        with self.assertRaises(PermissionError):
            self.wa.prepare_message(self.client, 'Hola')

    def test_revoke_consent_blocks_url(self):
        self.wa.set_contact(self.client,'0991234567','Autorizado');m=self.wa.prepare_message(self.client,'Hola')
        self.wa.set_contact(self.client,'0991234567','Revocado')
        with self.assertRaises(ValueError): self.wa.wa_url(m['id'])

if __name__=='__main__':unittest.main()

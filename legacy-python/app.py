"""ALTIOR desktop client — integrated release candidate.
Run: python app.py. This is not a production release until external integrations and security gates pass.
"""
from __future__ import annotations
import tkinter as tk
import webbrowser
import calendar as pycalendar
import shutil
import os
import sys
from tkinter import ttk, messagebox, colorchooser
from datetime import datetime
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.alerts import evaluate_alert, format_remaining
from altior.documents import DocumentService, ALLOWED_CATEGORIES
from altior.security import UserService, ROLES
from altior.settings import SettingsService
from altior.reports import ReportService, REPORTS
from altior.billing import BillingService
from altior.signatures import SignatureService
from altior.email import EmailService
from altior.whatsapp import WhatsAppService
from altior.judicial_portal import JudicialPortalService, SOURCES as JUDICIAL_SOURCES, STATUSES as JUDICIAL_STATUSES
from altior.sync import SyncService
from altior.sync_reconcile import SyncReconciler
from altior.integrations import IntegrationService, CATALOG as INTEGRATION_CATALOG, STATUSES as INTEGRATION_STATUSES
from altior.licensing import LicensingService, PLANS as LICENSE_PLANS, PAYMENT_METHODS as LICENSE_PAYMENT_METHODS
from altior.backups import BackupService
from altior.full_backups import FullBackupService
from altior.templates import TemplateService
from altior.authorities import AuthorityCatalogService
from tkinter import filedialog
try:
    from PIL import Image, ImageTk
except Exception:
    Image = ImageTk = None

APP_VERSION = '0.68.0-rc14'
APP_VERSION_LABEL = 'RC integrada 0.68.0-rc14'
BURGUNDY='#6D1F2B'; DARK='#531720'; BEIGE='#E8DDCB'; CREAM='#F7F4EF'; WHITE='#FFFFFF'; TEXT='#292929'; MUTED='#6D6870'; BORDER='#DED6CD'
MODULES=[('Inicio','⌂','Panel principal'),('Clientes','♟','Clientes'),('Expedientes','▣','Expedientes'),('Agenda','▦','Agenda y vencimientos'),('Audiencias','⚖','Audiencias'),('Tareas','☑','Tareas'),('Escritos','▤','Escritos y plantillas'),('Documentos','▥','Gestión documental'),('Biblioteca Jurídica','▤','Biblioteca Jurídica'),('Calculadora de Plazos','◷','Calculadora de plazos y términos'),('IA Jurídica','✧','Asistente jurídico'),('SATJE','⚑','SATJE / Función Judicial'),('Sincronización','⇄','Cola offline y sincronización'),('Integraciones','🔌','Conectores externos'),('Correo','✉','Correo electrónico'),('WhatsApp','◉','WhatsApp'),('Honorarios y Pagos','$','Honorarios y pagos'),('Fondos de Terceros','▤','Fondos de terceros'),('Contabilidad','▦','Contabilidad'),('Facturación Electrónica','▦','Facturación electrónica'),('Firma Electrónica','✎','Firma electrónica'),('Reportes','▥','Reportes e indicadores'),('Usuarios','♟','Usuarios y permisos'),('Configuración','⚙','Configuración de ALTIOR'),('Pago Suscripción','♛','Licencia y suscripción'),('Respaldos','▣','Copias cifradas y recuperación')]

class AltiorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f'ALTIOR · Gestión Jurídica · {APP_VERSION_LABEL}')
        self.geometry('1420x880'); self.minsize(1100,700); self.configure(bg=CREAM)
        self.withdraw()
        self.db = Database()
        self.firm_id = self._ensure_demo_firm()
        self.svc = AltiorService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        try:
            self.docs = DocumentService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        except Exception as exc:
            messagebox.showerror(
                'No se pudo iniciar la protección documental',
                'ALTIOR no pudo abrir el almacén de claves o preparar los documentos cifrados. '
                'No se creó una clave sustituta ni se modificaron los documentos. '
                'Comprueba el almacén seguro del sistema operativo o restaura la clave desde un respaldo integral válido.\n\n'
                f'Detalle técnico: {exc}', parent=self)
            self.destroy()
            return
        self.users = UserService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.settings = SettingsService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.reports = ReportService(self.svc)
        self.billing = BillingService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.signatures = SignatureService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.email = EmailService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.whatsapp = WhatsAppService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.judicial = JudicialPortalService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.sync = SyncService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.sync_reconciler = SyncReconciler(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.integrations = IntegrationService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.licensing = LicensingService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.backups = BackupService(self.db)
        self.full_backups = FullBackupService(self.db)
        self.templates = TemplateService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        self.authorities_catalog = AuthorityCatalogService(self.db, self.firm_id, actor_id='usuario-local-prototipo')
        # Fail-closed para servicios de negocio: ninguna operación protegida debe
        # quedar abierta por el simple hecho de no tener un rol en la instancia.
        self._service_names = ('svc','docs','users','settings','reports','billing','signatures',
            'email','whatsapp','judicial','sync','sync_reconciler','integrations','licensing',
            'backups','full_backups','templates','authorities_catalog')
        for name in self._service_names:
            protected_service = getattr(self, name, None)
            if protected_service is not None:
                protected_service.session_required = True
                if not hasattr(protected_service, 'role'):
                    protected_service.role = None
        # El flujo de acceso necesita consultar usuarios y autenticar antes de que exista sesión.
        # Tras iniciar sesión, _bind_authenticated_session activa el modo fail-closed.
        self.users.session_required = False
        self.active='Inicio'; self.nav_buttons={}; self._nav_history=[]; self._nav_index=-1; self._navigating_history=False; self._dashboard_month=datetime.now().replace(day=1); self._dashboard_selected=datetime.now().date(); self._style()
        if not self._login_gate():
            self.destroy(); return
        self._set_actor(self.session_user['id'])
        self._bind_authenticated_session()
        self._layout(); self.deiconify(); self.show_module('Inicio'); self._start_session_watch()
    def destroy(self):
        """Limpia las copias temporales descifradas al cerrar la aplicación."""
        try:
            docs = getattr(self, 'docs', None)
            if docs is not None:
                docs.close()
        finally:
            super().destroy()

    def _bind_authenticated_session(self):
        """Propaga identidad/rol a todos los servicios protegidos tras autenticación."""
        actor_id, role = self.session_user['id'], self.session_user['role']
        for name in getattr(self, '_service_names', ()):
            service = getattr(self, name, None)
            if service is None:
                continue
            service.actor_id = actor_id if hasattr(service, 'actor_id') else getattr(service, 'actor_id', actor_id)
            service.role = role
            service.session_required = True
            setter = getattr(service, 'set_session', None)
            if callable(setter):
                setter(actor_id, role)
        # Los informes reutilizan AltiorService; el rol se comprueba en el servicio base.

    def _ensure_demo_firm(self):
        with self.db.connect() as c:
            row=c.execute('SELECT id FROM firms ORDER BY created_at LIMIT 1').fetchone()
            if row: return row['id']
        return AltiorService(self.db,'unused').create_firm('Firma local de prueba')

    def _set_actor(self, actor_id):
        """Actualiza el actor usado por los servicios locales tras autenticación."""
        self.session_user_id=actor_id
        for service_name in ('svc','docs','users','settings','billing','signatures','email','whatsapp','judicial','sync','integrations','licensing','templates'):
            service=getattr(self,service_name,None)
            if service is not None and hasattr(service,'actor_id'): service.actor_id=actor_id

    def _login_gate(self):
        """Exige cuenta local para abrir la interfaz. No equivale a autenticación remota/producción."""
        from tkinter import simpledialog
        users=self.users.list_users(include_inactive=True)
        if not users:
            messagebox.showinfo('Configuración inicial','Esta firma aún no tiene usuarios. Crea la primera cuenta Administrador para continuar.',parent=self)
            name=simpledialog.askstring('Primer administrador','Nombre completo:',parent=self)
            if not name:return False
            email=simpledialog.askstring('Primer administrador','Correo de acceso:',parent=self)
            if not email:return False
            password=simpledialog.askstring('Primer administrador','Contraseña (mínimo 12 caracteres, mayúscula, minúscula y número):',show='*',parent=self)
            if password is None:return False
            confirm=simpledialog.askstring('Primer administrador','Repite la contraseña:',show='*',parent=self)
            if confirm is None or confirm!=password:
                messagebox.showerror('Configuración inicial','Las contraseñas no coinciden.',parent=self);return False
            try:self.users.create_user(name,email,'Administrador',password)
            except Exception as exc:messagebox.showerror('No se pudo crear el administrador',str(exc),parent=self);return False
        # Evita bucles infinitos: tras cinco intentos se cierra y el servicio aplica bloqueo por cuenta.
        for _ in range(5):
            email=simpledialog.askstring('Acceso a ALTIOR','Correo de usuario:',parent=self)
            if not email:return False
            password=simpledialog.askstring('Acceso a ALTIOR','Contraseña:',show='*',parent=self)
            if password is None:return False
            result=self.users.authenticate(email,password)
            if result:
                if result.get('must_change_password'):
                    if not self._force_password_change(result):
                        return False
                    result['must_change_password']=False
                self.session_user=result
                return True
            messagebox.showerror('Acceso denegado','Credenciales incorrectas, cuenta desactivada o bloqueo temporal.',parent=self)
        return False

    def _force_password_change(self, user):
        from tkinter import simpledialog
        messagebox.showinfo('Cambio obligatorio','Debes establecer una nueva contraseña antes de continuar.',parent=self)
        new=simpledialog.askstring('Nueva contraseña','Mínimo 12 caracteres, con mayúscula, minúscula y número:',show='*',parent=self)
        if not new:return False
        confirm=simpledialog.askstring('Confirmar contraseña','Repite la nueva contraseña:',show='*',parent=self)
        if confirm is None or confirm!=new:
            messagebox.showerror('Cambio no realizado','Las contraseñas no coinciden.',parent=self); return False
        try:
            self.users.change_password(user['id'],new)
            return True
        except Exception as exc:
            messagebox.showerror('Contraseña no válida',str(exc),parent=self); return False

    SESSION_IDLE_MS = 15 * 60 * 1000
    def _start_session_watch(self):
        """Bloqueo local por inactividad; es una protección de interfaz, no una sesión remota."""
        self._last_activity_after=None
        self.bind_all('<KeyPress>', self._reset_session_watch, add='+')
        self.bind_all('<Button>', self._reset_session_watch, add='+')
        self.bind_all('<Motion>', self._reset_session_watch, add='+')
        self._reset_session_watch()
    def _reset_session_watch(self, event=None):
        try:
            if getattr(self,'_last_activity_after',None): self.after_cancel(self._last_activity_after)
        except Exception: pass
        self._last_activity_after=self.after(self.SESSION_IDLE_MS,self._lock_idle_session)
    def _lock_idle_session(self):
        self.withdraw()
        messagebox.showinfo('Sesión bloqueada','ALTIOR bloqueó la sesión local por 15 minutos de inactividad. Inicia sesión nuevamente.',parent=self)
        if not self._login_gate():
            self.destroy(); return
        self._set_actor(self.session_user['id'])
        self._bind_authenticated_session()
        for child in self.winfo_children(): child.destroy()
        self.nav_buttons={}
        self._layout(); self.deiconify(); self.show_module('Inicio')
        self._reset_session_watch()

    def _style(self):
        try: prefs=self.settings.get_all() if hasattr(self,'settings') else {}
        except Exception: prefs={}
        family=prefs.get('font_family','Helvetica'); size=int(prefs.get('font_size','10') or 10)
        try:self.option_add('*Font',(family,size))
        except Exception:pass
        s=ttk.Style(self); s.theme_use('clam'); s.configure('TButton',font=(family,size),padding=7); s.configure('TLabel',font=(family,size)); s.configure('TEntry',font=(family,size)); s.configure('TCombobox',font=(family,size)); s.configure('Treeview',rowheight=max(25,size+17),font=(family,size),background=WHITE,fieldbackground=WHITE); s.configure('Treeview.Heading',font=(family,size,'bold'))
    def _layout(self):
        top=tk.Frame(self,bg=DARK,height=76); top.pack(fill='x'); top.pack_propagate(False)
        self.brand_logo_label=tk.Label(top,bg=DARK,fg=WHITE); self.brand_logo_label.pack(side='left',padx=(12,4),pady=5)
        self.brand_logo_img=None
        self.brand_name_label=tk.Label(top,text='ALTIOR',bg=DARK,fg=WHITE,font=('Helvetica',22,'bold')); self.brand_name_label.pack(side='left',padx=(4,12))
        self.brand_firm_label=tk.Label(top,text='',bg=DARK,fg=BEIGE,font=('Helvetica',9)); self.brand_firm_label.pack(side='left',padx=3,pady=(22,0))
        nav=tk.Frame(top,bg=DARK); nav.pack(side='right',padx=8,pady=12)
        self.back_button=ttk.Button(nav,text='‹ Atrás',command=lambda:self._navigate_history(-1),state='disabled'); self.back_button.pack(side='left',padx=3)
        self.forward_button=ttk.Button(nav,text='Adelante ›',command=lambda:self._navigate_history(1),state='disabled'); self.forward_button.pack(side='left',padx=3)
        ttk.Button(nav,text='⚙ Configuración',command=lambda:self.show_module('Configuración')).pack(side='left',padx=6)
        self.conn_label=tk.Label(top,text='● BASE LOCAL',bg=DARK,fg='#D6EBD9',font=('Helvetica',9,'bold')); self.conn_label.pack(side='right',padx=12)
        base=tk.Frame(self,bg=CREAM); base.pack(fill='both',expand=True)
        self.sidebar=tk.Frame(base,bg=BEIGE,width=225); self.sidebar.pack(side='left',fill='y'); self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar,text='MENÚ PRINCIPAL',bg=BEIGE,fg=DARK,font=('Helvetica',9,'bold')).pack(anchor='w',padx=14,pady=(12,6))
        canvas=tk.Canvas(self.sidebar,bg=BEIGE,highlightthickness=0); sb=ttk.Scrollbar(self.sidebar,orient='vertical',command=canvas.yview); canvas.configure(yscrollcommand=sb.set); sb.pack(side='right',fill='y'); canvas.pack(side='left',fill='both',expand=True)
        inner=tk.Frame(canvas,bg=BEIGE); canvas.create_window((0,0),window=inner,anchor='nw',width=205); inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        for name,ico,_ in MODULES:
            allowed=self._has_permission(UserService.permission_for_module(name))
            b=tk.Button(inner,text=f'{ico}   {name}',anchor='w',font=('Helvetica',10),bd=0,bg=BEIGE,fg=TEXT if allowed else MUTED,activebackground=BURGUNDY,activeforeground=WHITE,padx=12,pady=8,command=lambda n=name:self.show_module(n),state='normal' if allowed else 'disabled'); b.pack(fill='x',padx=5,pady=1); self.nav_buttons[name]=b
        self.content=tk.Frame(base,bg=CREAM); self.content.pack(side='left',fill='both',expand=True,padx=18,pady=15)
        foot=tk.Frame(self,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); foot.pack(fill='x',side='bottom'); tk.Label(foot,text=f'ALTIOR {APP_VERSION_LABEL} · Sesión local · Datos locales' ,bg=WHITE,fg=MUTED,font=('Helvetica',9)).pack(side='left',padx=12,pady=7); tk.Label(foot,text='No usar todavía con datos sensibles',bg=WHITE,fg=BURGUNDY,font=('Helvetica',9,'bold')).pack(side='right',padx=12)
        self._refresh_branding()
    def clear(self):
        for w in self.content.winfo_children(): w.destroy()
    def heading(self,title,subtitle=''):
        tk.Label(self.content,text=title,bg=CREAM,fg=DARK,font=('Helvetica',23,'bold')).pack(anchor='w'); tk.Label(self.content,text=subtitle,bg=CREAM,fg=MUTED,font=('Helvetica',10),wraplength=1050,justify='left').pack(anchor='w',pady=(4,12))
    def _has_permission(self, permission):
        return UserService.allowed(self.session_user.get('role', ''), permission)
    def _deny_permission(self, permission):
        messagebox.showwarning('Permiso insuficiente',f'Tu rol no tiene permiso para realizar esta acción ({permission}).',parent=self)
    def _update_nav_buttons(self):
        if hasattr(self,'back_button'):
            self.back_button.configure(state='normal' if self._nav_index>0 else 'disabled')
            self.forward_button.configure(state='normal' if 0<=self._nav_index<len(self._nav_history)-1 else 'disabled')
    def _navigate_history(self,delta):
        target=self._nav_index+delta
        if target<0 or target>=len(self._nav_history): return
        name=self._nav_history[target]
        self._nav_index=target; self._navigating_history=True
        try: self.show_module(name)
        finally: self._navigating_history=False; self._update_nav_buttons()
    def _refresh_branding(self):
        try:
            values=self.settings.get_all()
            name=(values.get('firm_name') or 'ALTIOR').strip()
            self.brand_name_label.configure(text=name or 'ALTIOR')
            self.title(f"{name or 'ALTIOR'} · Gestión Jurídica · {APP_VERSION_LABEL}")
            self.brand_firm_label.configure(text=f"GESTIÓN JURÍDICA INTEGRADA · {self.session_user['full_name']} ({self.session_user['role']})")
            path=values.get('logo_path','')
            self.brand_logo_img=None
            if path and os.path.isfile(path):
                try:
                    if Image is not None:
                        img=Image.open(path).convert('RGBA'); img.thumbnail((58,58)); self.brand_logo_img=ImageTk.PhotoImage(img)
                    else:
                        self.brand_logo_img=tk.PhotoImage(file=path)
                except Exception:
                    self.brand_logo_img=None
            if self.brand_logo_img:
                self.brand_logo_label.configure(image=self.brand_logo_img,text='')
            else:
                self.brand_logo_label.configure(image='',text='♧',font=('Helvetica',24,'bold'))
        except Exception:
            pass
    def _copy_logo_to_app_data(self, source):
        src=Path(source).expanduser()
        if not src.is_file(): raise ValueError('No se encuentra el archivo de logotipo seleccionado.')
        assets=self.db.path.parent/'assets'; assets.mkdir(parents=True,exist_ok=True)
        suffix=src.suffix.lower()
        if suffix not in ('.png','.jpg','.jpeg','.webp','.gif'): raise ValueError('Formato no compatible. Usa PNG, JPG, WEBP o GIF.')
        dest=assets/('logo_firma'+suffix)
        shutil.copy2(src,dest)
        return str(dest)
    def _apply_theme_values(self, data):
        global BURGUNDY,DARK,BEIGE,CREAM,WHITE,TEXT
        BURGUNDY=data.get('primary_color') or '#6D1F2B'; DARK=data.get('dark_color') or '#531720'; BEIGE=data.get('accent_color') or '#E8DDCB'; CREAM=data.get('background_color') or '#F7F4EF'; TEXT=data.get('text_color') or '#292929'
        self._style()
        for child in self.winfo_children():
            try: child.destroy()
            except Exception: pass
        self.nav_buttons={}; self._layout(); self.show_module('Configuración')
    def buttonbar(self,parent,buttons):
        bar=tk.Frame(parent,bg=CREAM); bar.pack(fill='x',pady=(0,9))
        write_permission=UserService.module_writable(getattr(self,'active',''))
        for label,fn in buttons:
            # Acciones que cambian datos quedan bloqueadas si el rol solo puede consultar.
            mutating=bool(write_permission and any(word in label.lower() for word in (
                'nuevo','crear','guardar','registrar','editar','eliminar','archivar','restaurar',
                'marcar completada','reabrir','cerrar fondo','configurar licencia','revisar pago',
                'activar seleccionado','desactivar seleccionado','importar','resolver conflicto',
                'enviar','firmar','anular','actualizar estado')))
            command=(lambda p=write_permission:self._deny_permission(p)) if mutating and not self._has_permission(write_permission) else fn
            ttk.Button(bar,text=label,command=command).pack(side='left',padx=(0,6))
        return bar
    def tree(self,parent,columns,headings,widths=None):
        wrap=tk.Frame(parent,bg=CREAM); wrap.pack(fill='both',expand=True)
        t=ttk.Treeview(wrap,columns=columns,show='headings',selectmode='browse')
        for i,col in enumerate(columns): t.heading(col,text=headings[i]); t.column(col,width=(widths[i] if widths else 140),anchor='w')
        ys=ttk.Scrollbar(wrap,orient='vertical',command=t.yview); xs=ttk.Scrollbar(wrap,orient='horizontal',command=t.xview); t.configure(yscrollcommand=ys.set,xscrollcommand=xs.set)
        t.grid(row=0,column=0,sticky='nsew'); ys.grid(row=0,column=1,sticky='ns'); xs.grid(row=1,column=0,sticky='ew'); wrap.rowconfigure(0,weight=1); wrap.columnconfigure(0,weight=1)
        return t
    def show_module(self,name):
        required=UserService.permission_for_module(name)
        if not self._has_permission(required):
            self._deny_permission(required)
            return
        if not getattr(self,'_navigating_history',False):
            if self._nav_index < len(self._nav_history)-1: self._nav_history=self._nav_history[:self._nav_index+1]
            if not self._nav_history or self._nav_history[-1] != name:
                self._nav_history.append(name); self._nav_index=len(self._nav_history)-1
        self._update_nav_buttons()
        self.active=name; self.clear()
        for n,b in self.nav_buttons.items(): b.configure(bg=BURGUNDY if n==name else BEIGE,fg=WHITE if n==name else TEXT)
        if name=='Inicio': self.dashboard()
        elif name=='Clientes': self.clients_view()
        elif name=='Expedientes': self.cases_view()
        elif name in ('Agenda','Tareas','Audiencias'): self.agenda_view(name)
        elif name=='Configuración': self.config_view()
        elif name=='Usuarios': self.users_view()
        elif name=='Honorarios y Pagos': self.fees_view()
        elif name=='Fondos de Terceros': self.third_party_funds_view()
        elif name=='Contabilidad': self.accounting_view()
        elif name=='Biblioteca Jurídica': self.legal_library_view()
        elif name=='IA Jurídica': self.ai_legal_view()
        elif name=='Calculadora de Plazos': self.deadline_calculator_view()
        elif name=='Documentos': self.documents_view()
        elif name=='Reportes': self.reports_view()
        elif name=='Facturación Electrónica': self.invoices_view()
        elif name=='Firma Electrónica': self.signatures_view()
        elif name=='Correo': self.email_view()
        elif name=='WhatsApp': self.whatsapp_view()
        elif name=='SATJE': self.judicial_view()
        elif name=='Sincronización': self.sync_view()
        elif name=='Integraciones': self.integrations_view()
        elif name=='Pago Suscripción': self.licensing_view()
        elif name=='Respaldos': self.backups_view()
        elif name=='Escritos': self.writings_view()
        else: self.placeholder(name)
    def dashboard(self):
        clients=self.svc.list_clients(); cases=self.svc.list_cases(); items=self.svc.list_agenda_items(include_completed=False)
        self.heading('Panel principal','Calendario y actividades de la firma. Selecciona una fecha para ver sus eventos; pulsa una actividad para consultar sus detalles.')
        cards=tk.Frame(self.content,bg=CREAM); cards.pack(fill='x')
        metrics=[('Clientes',str(len(clients)),'Registros activos'),('Expedientes',str(len(cases)),'No archivados'),('Agenda abierta',str(len(items)),'Tareas, audiencias y actividades'),('Alertas',str(sum(1 for x in items if self._alert(x['due_at'],x['status']).level.value in ('VENCIDA','URGENTE'))),'Vencidas o urgentes')]
        for i,(title,value,desc) in enumerate(metrics):
            f=tk.Frame(cards,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); f.grid(row=0,column=i,sticky='nsew',padx=4,pady=4); tk.Label(f,text=title,bg=WHITE,fg=MUTED,font=('Helvetica',10)).pack(anchor='w',padx=12,pady=(10,2)); tk.Label(f,text=value,bg=WHITE,fg=DARK,font=('Helvetica',20,'bold')).pack(anchor='w',padx=12); tk.Label(f,text=desc,bg=WHITE,fg=TEXT,font=('Helvetica',9),wraplength=200).pack(anchor='w',padx=12,pady=(0,10)); cards.columnconfigure(i,weight=1)
        self.buttonbar(self.content,[('Nuevo cliente',lambda:self.client_dialog()),('Nuevo expediente',lambda:self.case_dialog()),('Nueva tarea/actividad',lambda:self.agenda_dialog()),('Ver agenda',lambda:self.show_module('Agenda'))])
        calwrap=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); calwrap.pack(fill='x',pady=(2,10))
        calleft=tk.Frame(calwrap,bg=WHITE); calleft.pack(side='left',fill='y',padx=8,pady=8)
        calright=tk.Frame(calwrap,bg=WHITE); calright.pack(side='left',fill='both',expand=True,padx=8,pady=8)
        calhead=tk.Frame(calleft,bg=WHITE); calhead.pack(fill='x')
        ttk.Button(calhead,text='‹',width=3,command=lambda:self._shift_dashboard_month(-1)).pack(side='left')
        tk.Label(calhead,text=f"{('enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre')[self._dashboard_month.month-1].capitalize()} {self._dashboard_month.year}",bg=WHITE,fg=DARK,font=('Helvetica',12,'bold'),width=18).pack(side='left',padx=4)
        ttk.Button(calhead,text='›',width=3,command=lambda:self._shift_dashboard_month(1)).pack(side='left')
        ttk.Button(calhead,text='Hoy',command=lambda:self._select_dashboard_day(datetime.now().date())).pack(side='left',padx=4)
        grid=tk.Frame(calleft,bg=WHITE); grid.pack(pady=5)
        for col,dn in enumerate(('Lu','Ma','Mi','Ju','Vi','Sá','Do')): tk.Label(grid,text=dn,bg=BEIGE,fg=DARK,width=4,font=('Helvetica',9,'bold')).grid(row=0,column=col,padx=1,pady=1)
        dated={}
        for it in items:
            try: dated.setdefault(datetime.fromisoformat(str(it['due_at']).replace('Z','')).date(),[]).append(it)
            except Exception: pass
        for rr,week in enumerate(pycalendar.monthcalendar(self._dashboard_month.year,self._dashboard_month.month),1):
            for cc,day in enumerate(week):
                if not day: tk.Label(grid,text='',bg=WHITE,width=4).grid(row=rr,column=cc,padx=1,pady=1); continue
                dt=self._dashboard_month.date().replace(day=day); active=(dt==self._dashboard_selected); has=dt in dated
                txt=f'{day}•' if has else str(day)
                b=tk.Button(grid,text=txt,width=4,bd=1,relief='solid' if active else 'flat',bg=BURGUNDY if active else (BEIGE if has else WHITE),fg=WHITE if active else TEXT,command=lambda d=dt:self._select_dashboard_day(d))
                b.grid(row=rr,column=cc,padx=1,pady=1)
        tk.Label(calright,text=f'Actividades del {self._dashboard_selected.strftime("%d/%m/%Y")}',bg=WHITE,fg=DARK,font=('Helvetica',12,'bold')).pack(anchor='w',pady=(0,5))
        dayitems=sorted(dated.get(self._dashboard_selected,[]),key=lambda x:x.get('due_at',''))
        # Agenda diaria en cuadrícula horaria, además de la vista mensual.
        hourgrid=tk.Frame(calright,bg=WHITE);hourgrid.pack(fill='both',expand=True)
        hour_canvas=tk.Canvas(hourgrid,bg=WHITE,highlightthickness=0,height=245);hour_scroll=ttk.Scrollbar(hourgrid,orient='vertical',command=hour_canvas.yview);hour_canvas.configure(yscrollcommand=hour_scroll.set);hour_scroll.pack(side='right',fill='y');hour_canvas.pack(side='left',fill='both',expand=True)
        hour_inner=tk.Frame(hour_canvas,bg=WHITE);hour_canvas.create_window((0,0),window=hour_inner,anchor='nw');hour_inner.bind('<Configure>',lambda e:hour_canvas.configure(scrollregion=hour_canvas.bbox('all')))
        def _agenda_hour(item):
            try:return datetime.fromisoformat(str(item.get('due_at','')).replace('Z','')).hour
            except Exception:return -1
        for hour in range(7,22):
            slot=[it for it in dayitems if _agenda_hour(it)==hour]
            row=tk.Frame(hour_inner,bg='#F7F4EF' if hour%2 else WHITE,highlightbackground=BORDER,highlightthickness=1);row.pack(fill='x',pady=1)
            tk.Label(row,text=f'{hour:02d}:00',bg=row['bg'],fg=MUTED,width=7,anchor='nw').pack(side='left',padx=5,pady=4)
            if slot:
                for it in slot:
                    try:when=datetime.fromisoformat(str(it['due_at']).replace('Z','')).strftime('%H:%M')
                    except Exception:when=f'{hour:02d}:00'
                    ttk.Button(row,text=f'{when} · {it["title"]} ({it["item_type"]})',command=lambda x=it:self._show_agenda_detail(x)).pack(side='left',fill='x',expand=True,padx=3,pady=2)
            else:tk.Label(row,text='—',bg=row['bg'],fg='#B5AFAB',anchor='w').pack(side='left',fill='x',expand=True,padx=4,pady=4)
        if not dayitems:tk.Label(calright,text='No hay actividades para esta fecha; los bloques horarios están listos para programarlas.',bg=WHITE,fg=MUTED).pack(anchor='w',pady=4)
        # Bandeja visible en Inicio: el contador refleja mensajes entrantes que ya están registrados localmente.
        try:
            received=self.email.list_messages(direction='Entrante')
        except Exception:
            received=[]
        mailbox=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); mailbox.pack(fill='x',pady=(0,8))
        ttk.Button(mailbox,text=f'✉  Correo recibido ({len(received)}) — abrir bandeja',command=lambda:self.show_module('Correo')).pack(side='left',padx=10,pady=8)
        recent=[m for m in received if m.get('status')!='Archivado'][:3]
        if recent:
            for m in recent:
                ttk.Button(mailbox,text=f"{m.get('sender') or 'Remitente'} · {m.get('subject') or '(sin asunto)'}",command=lambda:self.show_module('Correo')).pack(side='left',padx=3,pady=8)
        else:
            tk.Label(mailbox,text='Sin correos recibidos registrados localmente. Para recibir correo automáticamente falta vincular y probar la cuenta.',bg=WHITE,fg=MUTED).pack(side='left',padx=10,pady=8)
        self.heading('Próximas actividades','Pulsa una actividad para consultar sus datos. Las alertas no sustituyen el cálculo jurídico verificado de plazos.')
        t=self.tree(self.content,('title','type','due','case','alert'),('Actividad','Tipo','Fecha y hora','Expediente','Estado de alerta'),[250,120,170,150,240])
        for x in sorted(items,key=lambda x:x.get('due_at',''))[:12]:
            alert=self._alert(x['due_at'],x['status']); t.insert('', 'end', iid=x['id'],values=(x['title'],x['item_type'],x['due_at'],x.get('case_code') or '—',f'{alert.label} · {format_remaining(x)}'),tags=(alert.level.value,))
        t.tag_configure('VENCIDA',foreground='#B42318'); t.tag_configure('URGENTE',foreground='#C2410C'); t.tag_configure('PRÓXIMA',foreground='#8A5A00')
        t.bind('<Double-1>',lambda e:self._show_selected_agenda_detail(t))
    def _shift_dashboard_month(self,delta):
        m=self._dashboard_month.month+delta; y=self._dashboard_month.year
        if m<1: m=12; y-=1
        elif m>12: m=1; y+=1
        self._dashboard_month=self._dashboard_month.replace(year=y,month=m,day=1)
        self.show_module('Inicio')
    def _select_dashboard_day(self,day):
        self._dashboard_selected=day; self._dashboard_month=day.replace(day=1); self.show_module('Inicio')
    def _show_agenda_detail(self,item):
        win=tk.Toplevel(self); win.title('Detalle de actividad'); win.configure(bg=CREAM); win.transient(self)
        for label,key in [('Actividad','title'),('Tipo','item_type'),('Fecha y hora','due_at'),('Responsable','responsible'),('Estado','status'),('Descripción','description'),('Expediente','case_code')]:
            value=item.get(key,'') or '—'; tk.Label(win,text=f'{label}: {value}',bg=CREAM,fg=DARK,anchor='w',wraplength=620,justify='left').pack(fill='x',padx=16,pady=5)
        ttk.Button(win,text='Abrir agenda',command=lambda:(win.destroy(),self.show_module('Agenda'))).pack(anchor='e',padx=16,pady=12)
    def _show_selected_agenda_detail(self,tree):
        sel=tree.selection()
        if not sel:return
        ident=sel[0]
        item=next((x for x in self.svc.list_agenda_items(include_completed=True) if x['id']==ident),None)
        if item:self._show_agenda_detail(item)
    def clients_view(self, include_archived=False):
        self.heading('Clientes','Los clientes se relacionan con expedientes y actividades. El archivado es reversible y se conserva el historial.')
        self.buttonbar(self.content,[('Nuevo cliente',self.client_dialog),('Editar seleccionado',self.edit_client),('Archivar seleccionado',self.archive_client),('Restaurar seleccionado',self.restore_client),('Ver activos',lambda:self.clients_view(False)),('Ver archivados',lambda:self.clients_view(True))])
        self.client_tree=self.tree(self.content,('name','idno','email','phone','state'),('Nombre','Identificación','Correo','Teléfono','Estado'),[260,160,250,150,100]); self._clients_archived=include_archived; self._fill_clients(include_archived)
    def _fill_clients(self,include_archived=False):
        self._clients_archived=include_archived
        if not hasattr(self,'client_tree') or not self.client_tree.winfo_exists(): return
        self.client_tree.delete(*self.client_tree.get_children())
        for c in self.svc.list_clients(include_archived): self.client_tree.insert('','end',iid=c['id'],values=(c['full_name'],c['identification'],c['email'],c['phone'],'Archivado' if c['archived_at'] else 'Activo'))
    def _selected(self,tree):
        sel=tree.selection()
        if not sel: messagebox.showwarning('Seleccionar registro','Selecciona un registro de la tabla.'); return None
        return sel[0]
    def client_dialog(self,client=None):
        win=tk.Toplevel(self); win.title('Editar cliente' if client else 'Nuevo cliente'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        values=client or {}; specs=[('Nombre completo','full_name'),('Identificación','identification'),('Correo','email'),('Teléfono','phone'),('Notas','notes')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=6); e=tk.Entry(win,width=45); e.grid(row=r,column=1,padx=12,pady=6); e.insert(0,values.get(key,'') or ''); fields[key]=e
        def save():
            data={k:e.get().strip() for k,e in fields.items()}
            try:
                if client: self.svc.update_client(client['id'],**data)
                else: self.svc.create_client(**data)
                win.destroy(); self.show_module('Clientes')
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar',command=save).grid(row=len(specs),column=1,sticky='e',padx=12,pady=12)
    def edit_client(self):
        ident=self._selected(self.client_tree)
        if ident:
            c=next((x for x in self.svc.list_clients(include_archived=True) if x['id']==ident),None)
            if c and not c['archived_at']: self.client_dialog(c)
            elif c: messagebox.showinfo('Cliente archivado','Restaura el cliente desde la vista de archivados antes de editarlo.')
    def archive_client(self):
        ident=self._selected(self.client_tree)
        if not ident:return
        try: self.svc.archive_client(ident); self.show_module('Clientes')
        except Exception as exc: messagebox.showerror('No se pudo archivar',str(exc))
    def restore_client(self):
        ident=self._selected(self.client_tree)
        if not ident:return
        try: self.svc.restore_client(ident); self.clients_view(True)
        except Exception as exc: messagebox.showerror('No se pudo restaurar',str(exc))
    def cases_view(self,include_archived=False):
        self.heading('Expedientes','Códigos anuales ALT-AAAA-NNNN. Editar conserva el código; archivar no elimina el historial.')
        self.buttonbar(self.content,[('Nuevo expediente',self.case_dialog),('Editar seleccionado',self.edit_case),('Archivar seleccionado',self.archive_case),('Restaurar seleccionado',self.restore_case),('Catálogo de autoridades',self.authorities_catalog_dialog),('Ver activos',lambda:self.cases_view(False)),('Ver archivados',lambda:self.cases_view(True))])
        row=tk.Frame(self.content,bg=CREAM); row.pack(fill='x',pady=(0,8)); tk.Label(row,text='Buscar',bg=CREAM,fg=DARK).pack(side='left'); self.case_search=tk.Entry(row,width=42); self.case_search.pack(side='left',padx=7); self.case_search.bind('<KeyRelease>',lambda e:self._fill_cases(include_archived)); ttk.Button(row,text='Buscar',command=lambda:self._fill_cases(include_archived)).pack(side='left')
        self._cases_archived=include_archived
        self.case_tree=self.tree(self.content,('code','client','matter','process','status','start'),('Código','Cliente','Materia','N.º proceso','Estado','Inicio'),[145,210,220,160,130,110]); self._fill_cases(include_archived)
    def authorities_catalog_dialog(self):
        win=tk.Toplevel(self); win.title('Catálogo de autoridades y unidades'); win.configure(bg=CREAM); win.geometry('1000x600'); win.transient(self)
        tk.Label(win,text='Catálogo editable por firma. Verifica las denominaciones con fuentes oficiales; esta lista inicial no es un padrón oficial exhaustivo.',bg=CREAM,fg=DARK,wraplength=940,justify='left').pack(anchor='w',padx=12,pady=8)
        toolbar=tk.Frame(win,bg=CREAM); toolbar.pack(fill='x',padx=12,pady=5)
        search=tk.StringVar(); tk.Label(toolbar,text='Buscar',bg=CREAM,fg=DARK).pack(side='left'); ent=ttk.Entry(toolbar,textvariable=search,width=35); ent.pack(side='left',padx=6)
        tree=self.tree(win,('name','type','level','matter','province','canton','unit'),('Autoridad','Tipo','Instancia','Materia','Provincia','Cantón','Unidad'),[260,130,130,140,110,110,180])
        def refresh():
            tree.delete(*tree.get_children())
            for a in self.authorities_catalog.list(search=search.get()): tree.insert('','end',iid=a['id'],values=(a['name'],a['authority_type'],a['instance_level'],a['matter'],a['province'],a['canton'],a['unit_name']))
        def edit(selected=None):
            current=next((a for a in self.authorities_catalog.list(active_only=False) if selected and a['id']==selected),{})
            dlg=tk.Toplevel(win); dlg.title('Editar autoridad' if current else 'Nueva autoridad'); dlg.configure(bg=CREAM); fields={}
            specs=[('Nombre','name'),('Tipo','authority_type'),('Nivel / instancia','instance_level'),('Materia','matter'),('Provincia','province'),('Cantón','canton'),('Unidad / dependencia','unit_name'),('URL oficial','official_url'),('Fecha de verificación','verified_on')]
            for i,(label,key) in enumerate(specs):
                tk.Label(dlg,text=label,bg=CREAM,fg=DARK).grid(row=i,column=0,sticky='w',padx=10,pady=5)
                e=ttk.Entry(dlg,width=48); e.insert(0,current.get(key,'') or ''); e.grid(row=i,column=1,padx=10,pady=5,sticky='ew'); fields[key]=e
            def save():
                try:
                    self.authorities_catalog.upsert(**{k:w.get().strip() for k,w in fields.items()},ident=current.get('id'))
                    refresh(); dlg.destroy()
                except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=dlg)
            ttk.Button(dlg,text='Guardar autoridad',command=save).grid(row=len(specs),column=1,sticky='e',padx=10,pady=10)
        def selected_id():
            sel=tree.selection(); return sel[0] if sel else None
        actions=tk.Frame(win,bg=CREAM); actions.pack(fill='x',padx=12,pady=8)
        ttk.Button(actions,text='Nueva autoridad',command=lambda:edit()).pack(side='left',padx=4)
        ttk.Button(actions,text='Editar seleccionada',command=lambda:edit(selected_id()) if selected_id() else messagebox.showinfo('Selecciona','Selecciona una autoridad.',parent=win)).pack(side='left',padx=4)
        def deactivate():
            ident=selected_id()
            if not ident:return messagebox.showinfo('Selecciona','Selecciona una autoridad.',parent=win)
            if messagebox.askyesno('Desactivar','¿Desactivar esta opción del catálogo? Los expedientes históricos no se borrarán.',parent=win):
                try:self.authorities_catalog.deactivate(ident);refresh()
                except Exception as exc:messagebox.showerror('No se pudo desactivar',str(exc),parent=win)
        ttk.Button(actions,text='Desactivar seleccionada',command=deactivate).pack(side='left',padx=4)
        ttk.Button(actions,text='Cerrar',command=win.destroy).pack(side='right',padx=4)
        search.trace_add('write',lambda *_:refresh()); refresh()

    def _fill_cases(self,include_archived=False):
        if not hasattr(self,'case_tree') or not self.case_tree.winfo_exists():return
        self.case_tree.delete(*self.case_tree.get_children()); q=self.case_search.get() if hasattr(self,'case_search') else ''
        for c in self.svc.list_cases(search=q,include_archived=include_archived): self.case_tree.insert('','end',iid=c['id'],values=(c['case_code'],c['client_name'],c['matter'],c['process_number'],c['status'],c['start_date']))
    def case_dialog(self,case=None):
        win=tk.Toplevel(self); win.title('Editar expediente' if case else 'Nuevo expediente'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        clients=self.svc.list_clients()
        if not clients: messagebox.showinfo('Falta cliente','Primero registra un cliente.',parent=win); win.destroy(); self.show_module('Clientes'); return
        tk.Label(win,text='Cliente',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=10,pady=5)
        client_values=[f"{c['full_name']} — {c.get('identification') or 'sin identificación'}" for c in clients]; client_ids={label:c['id'] for label,c in zip(client_values,clients)}; client_var=tk.StringVar(value=next((label for label,c in zip(client_values,clients) if case and c['id']==case['client_id']),client_values[0])); client_combo=ttk.Combobox(win,textvariable=client_var,values=client_values,state='readonly',width=48); client_combo.grid(row=0,column=1,padx=10,pady=5)
        matters=['Civil','Familia','Penal','Laboral','Constitucional','Administrativo','Tributario','Contencioso-administrativo','Contencioso-tributario','Mercantil','Societario','Inquilinato','Tránsito','Niñez y adolescencia','Violencia intrafamiliar','Propiedad intelectual','Ambiental','Consumidor','Electoral','Internacional','Otra']
        procedures=['COGEP — Ordinario','COGEP — Sumario','COGEP — Ejecutivo','COGEP — Monitorio','COGEP — Voluntario','COGEP — Ejecución','COIP — Procedimiento ordinario','COIP — Directo','COIP — Abreviado','COIP — Expedito','COIP — Ejercicio privado de la acción','COA — Procedimiento administrativo','Constitucional — Garantías jurisdiccionales','Tributario — Impugnación/acción','Contencioso-administrativo','Contencioso-tributario','Especial','Por determinar','Otro']
        instances=['Primera instancia','Segunda instancia','Casación','Administrativa','Constitucional','Otra']
        statuses=['Iniciado','En trámite','Suspendido','Finalizado']
        authorities=sorted({x['name'] + ((' — ' + x['province'] + (', ' + x['canton'] if x['canton'] else '')) if x['province'] else '') for x in self.authorities_catalog.list()} | {'Otra autoridad (ingresar manualmente)'})
        specs=[('Materia','matter',matters),('Tipo de trámite','submatter',[]),('Régimen / cuerpo normativo','legal_regime',['COGEP','COIP','COA','Constitución y LOGJCC','Código Tributario','Código del Trabajo','Código Civil','Normativa especial','Otro']),('Tipo de procedimiento','procedure_type',procedures),('N.º de proceso','process_number','process'),('Contraparte','opposing_party',None),('Autoridad / unidad judicial','authority',authorities),('Instancia','instance',instances),('Juez / autoridad responsable','judge',None),('Estado','status',statuses),('Fecha de inicio','start_date','date'),('Abogado responsable','responsible_attorney',None),('Notas','notes',None)]
        row=1
        for label,key,opts in specs:
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=row,column=0,sticky='w',padx=10,pady=4)
            old=(case or {}).get(key,'') or ''
            if key=='submatter':
                w=ttk.Combobox(win,values=['Divorcio contencioso','Divorcio por mutuo consentimiento','Pensión alimenticia: fijación','Pensión alimenticia: aumento','Pensión alimenticia: disminución','Tenencia','Régimen de visitas','Unión de hecho','Reconocimiento de paternidad','Impugnación/nulidad de reconocimiento de paternidad','Inventario/partición','Otro'],width=46)
                w.set(old)
            elif isinstance(opts,list):
                w=ttk.Combobox(win,values=opts,width=46)
                if old in opts:w.set(old)
                elif old:w.set(old)
                elif opts:w.set(opts[0])
                if key=='matter':
                    w.bind('<<ComboboxSelected>>',lambda e: refresh_matter())
                if key=='legal_regime':
                    w.bind('<<ComboboxSelected>>',lambda e: refresh_procedures())
            elif opts=='process':
                existing=sorted({x['process_number'] for x in self.svc.list_cases(include_archived=True) if x['client_id']==(case or {}).get('client_id','') and x.get('process_number')})
                w=ttk.Combobox(win,values=existing,width=46); w.set(old)
            elif opts=='date':
                frame=tk.Frame(win,bg=CREAM); frame.grid(row=row,column=1,padx=10,pady=4,sticky='w')
                w=tk.Entry(frame,width=37); w.insert(0,old or datetime.now().date().isoformat()); w.pack(side='left')
                ttk.Button(frame,text='▦',width=3,command=lambda e=w:self._calendar_picker(e)).pack(side='left',padx=4)
            else:
                w=tk.Entry(win,width=49); w.insert(0,old)
            if key!='start_date': w.grid(row=row,column=1,padx=10,pady=4,sticky='ew')
            fields[key]=w; row+=1
        def refresh_process_numbers(*_):
            selected_client=client_ids.get(client_var.get(),'')
            existing=sorted({x['process_number'] for x in self.svc.list_cases(include_archived=True) if x['client_id']==selected_client and x.get('process_number')})
            current=fields['process_number'].get().strip()
            fields['process_number']['values']=existing
            if current and current not in existing:
                fields['process_number'].set(current)
        client_combo.bind('<<ComboboxSelected>>', refresh_process_numbers)
        def refresh_matter():
            # El catálogo de trámites se adapta a la materia seleccionada; las opciones son ejemplos editables y requieren validación jurídica.
            matter=fields['matter'].get()
            opts={
                'Familia':['Divorcio contencioso','Divorcio por mutuo consentimiento','Pensión alimenticia: fijación','Pensión alimenticia: aumento','Pensión alimenticia: disminución','Extinción de pensión alimenticia','Tenencia','Régimen de visitas','Unión de hecho: declaración','Liquidación de sociedad conyugal','Inventario y partición','Autorización de salida del país','Reconocimiento de paternidad','Impugnación de paternidad','Nulidad del reconocimiento de paternidad','Adopción','Tutela o curaduría','Otro'],
                'Niñez y adolescencia':['Medidas de protección','Alimentos','Tenencia','Régimen de visitas','Adopción','Acogimiento familiar/institucional','Restitución internacional','Otro'],
                'Laboral':['Despido intempestivo','Visto bueno','Desahucio','Reclamo de haberes','Jubilación patronal','Accidente de trabajo','Enfermedad profesional','Impugnación de acta de finiquito','Reintegro','Conflicto colectivo','Otro'],
                'Civil':['Cobro de deuda','Daños y perjuicios','Incumplimiento contractual','Prescripción adquisitiva de dominio','Reivindicación','Servidumbre','Obligaciones','Nulidad de contrato','Resolución contractual','Interdicción','Inventario y partición','Sucesión/herencia','Medidas cautelares','Otro'],
                'Penal':['Investigación previa','Instrucción fiscal','Evaluación y preparatoria de juicio','Juicio','Procedimiento directo','Procedimiento abreviado','Procedimiento expedito','Ejercicio privado de la acción','Impugnación de contravención','Medidas cautelares','Reparación integral','Otro'],
                'Tránsito':['Contravención de tránsito','Accidente con daños materiales','Accidente con lesiones','Accidente con resultado de muerte','Impugnación de citación','Responsabilidad civil derivada de accidente','Otro'],
                'Tributario':['Reclamo administrativo tributario','Impugnación de acto tributario','Acción de pago indebido','Acción de pago en exceso','Devolución de tributos','Excepción a coactiva','Impugnación de determinación','Otro'],
                'Constitucional':['Acción de protección','Hábeas corpus','Hábeas data','Acceso a la información pública','Acción por incumplimiento','Acción extraordinaria de protección','Medidas cautelares constitucionales','Acción de incumplimiento','Otro'],
                'Administrativo':['Recurso administrativo','Impugnación de acto administrativo','Procedimiento sancionador','Responsabilidad administrativa','Contratación pública','Coactiva','Reclamo de servidor público','Otro'],
                'Contencioso-administrativo':['Impugnación de acto administrativo','Controversia de contratación pública','Responsabilidad extracontractual del Estado','Materia laboral del sector público','Excepción a coactiva','Otro'],
                'Contencioso-tributario':['Impugnación de acto determinativo','Acción directa','Pago indebido o en exceso','Excepciones a coactiva','Silencio administrativo tributario','Otro'],
                'Mercantil':['Cobro de título valor','Incumplimiento mercantil','Contrato de distribución','Agencia y representación','Seguro','Transporte','Competencia desleal','Otro'],
                'Societario':['Constitución/reforma societaria','Impugnación de decisiones societarias','Responsabilidad de administradores','Disolución y liquidación','Conflicto entre socios','Intervención societaria','Otro'],
                'Inquilinato':['Terminación de arrendamiento','Desahucio','Cobro de cánones','Restitución del inmueble','Consignación de cánones','Otro'],
                'Violencia intrafamiliar':['Medidas administrativas de protección','Medidas judiciales de protección','Contravención de violencia','Investigación penal','Incumplimiento de medidas','Otro'],
                'Propiedad intelectual':['Registro/oposición de marca','Infracción de derechos de autor','Infracción de propiedad industrial','Medidas en frontera','Competencia desleal','Otro'],
                'Ambiental':['Acción por daño ambiental','Sanción administrativa ambiental','Licenciamiento ambiental','Reparación integral ambiental','Otro'],
                'Consumidor':['Reclamo por producto/servicio','Publicidad engañosa','Garantía y reparación','Práctica abusiva','Otro'],
                'Electoral':['Impugnación electoral','Infracción electoral','Recurso contencioso electoral','Otro'],
                'Internacional':['Reconocimiento de sentencia extranjera','Exhorto/cooperación judicial','Restitución internacional de menores','Arbitraje internacional','Otro']
            }.get(matter,['Proceso principal','Impugnación/recurso','Medidas cautelares','Otro'])
            current=fields['submatter'].get().strip()
            if current and current not in opts: opts=[current]+opts
            fields['submatter']['values']=opts
            if not current and opts: fields['submatter'].set(opts[0])
        def refresh_procedures():
            regime=fields['legal_regime'].get()
            catalogs={
                'COGEP':['Ordinario','Sumario','Ejecutivo','Monitorio','Voluntario','Ejecución','Otro / verificar'],
                'COIP':['Ordinario','Directo','Abreviado','Expedito','Ejercicio privado de la acción','Otro / verificar'],
                'COA':['Procedimiento administrativo general','Procedimiento sancionador','Recurso administrativo','Ejecución coactiva','Otro / verificar'],
                'Constitución y LOGJCC':['Garantía jurisdiccional aplicable','Medidas cautelares constitucionales','Otro / verificar'],
                'Código Tributario':['Reclamo administrativo tributario','Impugnación judicial','Pago indebido o en exceso','Coactiva','Otro / verificar'],
                'Código del Trabajo':['Procedimiento laboral aplicable','Visto bueno/desahucio administrativo','Otro / verificar'],
                'Código Civil':['Procedimiento conforme a COGEP','Voluntario, si corresponde','Otro / verificar'],
                'Normativa especial':['Procedimiento especial según norma','Otro / verificar'],
                'Otro':['Por determinar','Otro / verificar']}
            opts=catalogs.get(regime,['Por determinar','Otro / verificar'])
            current=fields['procedure_type'].get().strip()
            if current and current not in opts: opts=[current]+opts
            fields['procedure_type']['values']=opts
            if not current and opts: fields['procedure_type'].set(opts[0])
        refresh_matter(); refresh_procedures()
        def save():
            data={k:w.get().strip() for k,w in fields.items()}; cid=client_ids.get(client_var.get(),'')
            if not cid: messagebox.showerror('Cliente obligatorio','Selecciona un cliente registrado.',parent=win); return
            # Los campos jurídicos adicionales se guardan en columnas propias mediante migración de esquema v7.
            try:
                if case: self.svc.update_case(case['id'],**data)
                else: result=self.svc.create_case(cid,data.pop('matter'),**data); messagebox.showinfo('Expediente creado',f"Código asignado: {result['case_code']}",parent=win)
                win.destroy(); self.show_module('Expedientes')
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar expediente',command=save).grid(row=row,column=1,sticky='e',padx=10,pady=12)
        refresh_process_numbers()
        win.columnconfigure(1,weight=1)

    def edit_case(self):
        ident=self._selected(self.case_tree)
        if ident:
            c=self.svc.get_case(ident)
            if c and not c['archived_at']: self.case_dialog(c)
            elif c: messagebox.showinfo('Archivado','Restaura el expediente antes de editarlo.')
    def archive_case(self):
        ident=self._selected(self.case_tree)
        if ident:
            try:self.svc.archive_case(ident); self.show_module('Expedientes')
            except Exception as exc:messagebox.showerror('Error',str(exc))
    def restore_case(self):
        ident=self._selected(self.case_tree)
        if ident:
            try:self.svc.restore_case(ident); self.cases_view(True)
            except Exception as exc:messagebox.showerror('Error',str(exc))
    def agenda_view(self,filter_name='Agenda'):
        self.heading('Agenda y alertas' if filter_name=='Agenda' else filter_name,'Tareas, audiencias, actividades y vencimientos comparten el mismo registro de agenda. Las alertas son temporales, no validan por sí mismas un plazo legal.')
        self.buttonbar(self.content,[('Nueva actividad',self.agenda_dialog),('Marcar completada',lambda:self.set_agenda_status('Completada')),('Reabrir',lambda:self.set_agenda_status('Pendiente')),('Actualizar',lambda:self.show_module(filter_name))])
        self.agenda_tree=self.tree(self.content,('title','type','due','priority','status','case','alert'),('Actividad','Tipo','Fecha y hora','Prioridad','Estado','Expediente','Alerta'),[220,115,165,90,115,145,230]); self._fill_agenda(filter_name)
    def _alert(self,due,status):
        if status in ('Completada','Cancelada'): return evaluate_alert(None,completed=True)
        try: dt=datetime.fromisoformat(due.replace('Z','+00:00'))
        except ValueError:return evaluate_alert(None)
        now=datetime.now(dt.tzinfo)
        return evaluate_alert(dt,now=now)
    def _fill_agenda(self,filter_name='Agenda'):
        if not hasattr(self,'agenda_tree') or not self.agenda_tree.winfo_exists():return
        self.agenda_tree.delete(*self.agenda_tree.get_children())
        type_map={'Tareas':'Tarea','Audiencias':'Audiencia'}
        for x in self.svc.list_agenda_items():
            if filter_name in type_map and x['item_type']!=type_map[filter_name]:continue
            a=self._alert(x['due_at'],x['status']); iid=x['id']; self.agenda_tree.insert('','end',iid=iid,values=(x['title'],x['item_type'],x['due_at'],x['priority'],x['status'],x.get('case_code') or '—',f'{a.label} · {format_remaining(a)}'),tags=(a.level.value,))
        for level,color in [('VENCIDA','#B42318'),('URGENTE','#C2410C'),('PRÓXIMA','#8A5A00'),('PROGRAMADA','#237A57')]:self.agenda_tree.tag_configure(level,foreground=color)
    def agenda_dialog(self):
        win=tk.Toplevel(self); win.title('Nueva tarea / actividad'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        specs=[('Título','title'),('Tipo','item_type'),('Fecha y hora AAAA-MM-DD HH:MM','due_at'),('Prioridad','priority'),('Responsable','responsible'),('Descripción','description')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=10,pady=5)
            if key=='item_type': w=ttk.Combobox(win,values=['Tarea','Audiencia','Actividad','Vencimiento','Reunión'],state='readonly',width=42); w.set('Tarea')
            elif key=='priority': w=ttk.Combobox(win,values=['Baja','Media','Alta','Urgente'],state='readonly',width=42); w.set('Media')
            elif key=='due_at':
                frame,w=self._date_entry(win,datetime.now().strftime('%Y-%m-%d %H:%M'),include_time=True,width=36); frame.grid(row=r,column=1,padx=10,pady=5,sticky='w')
            else:w=tk.Entry(win,width=45)
            if key!='due_at': w.grid(row=r,column=1,padx=10,pady=5)
            fields[key]=w
        tk.Label(win,text='Expediente (opcional)',bg=CREAM,fg=DARK).grid(row=len(specs),column=0,sticky='w',padx=10,pady=5)
        cases=self.svc.list_cases(); case_options=['— Sin expediente —']+[f"{c['case_code']} · {c['matter']} · {c['id']}" for c in cases]; cv=tk.StringVar(value=case_options[0]); ttk.Combobox(win,textvariable=cv,values=case_options,state='readonly',width=42).grid(row=len(specs),column=1,padx=10,pady=5)
        clients=self.svc.list_clients(); client_options=['— Sin cliente —']+[f"{c['full_name']} · {c['id']}" for c in clients]; clv=tk.StringVar(value=client_options[0]); tk.Label(win,text='Cliente (opcional)',bg=CREAM,fg=DARK).grid(row=len(specs)+1,column=0,sticky='w',padx=10,pady=5); ttk.Combobox(win,textvariable=clv,values=client_options,state='readonly',width=42).grid(row=len(specs)+1,column=1,padx=10,pady=5)
        def save():
            d={k:w.get().strip() for k,w in fields.items()}; cid=cv.get().rsplit(' · ',1)[-1] if cv.get()!='— Sin expediente —' else None; client_id=clv.get().rsplit(' · ',1)[-1] if clv.get()!='— Sin cliente —' else None
            try:self.svc.create_agenda_item(d.pop('title'),d.pop('due_at'),item_type=d.pop('item_type'),priority=d.pop('priority'),case_id=cid,client_id=client_id,**d); win.destroy(); self.show_module('Agenda')
            except Exception as exc:messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar actividad',command=save).grid(row=len(specs)+2,column=1,sticky='e',padx=10,pady=12)
    def set_agenda_status(self,status):
        ident=self._selected(self.agenda_tree)
        if ident:
            try:self.svc.update_agenda_status(ident,status); self.show_module(self.active)
            except Exception as exc:messagebox.showerror('Error',str(exc))
    def fees_view(self):
        self.heading('Honorarios y pagos','Acuerdos vinculados a clientes y, cuando corresponda, a expedientes. Los abonos actualizan el saldo pendiente y quedan registrados para auditoría.')
        self.buttonbar(self.content,[('Nuevo acuerdo de honorarios',self.fee_dialog),('Registrar abono',self.fee_payment_dialog),('Ver pagos registrados',self.fee_payments_view),('Actualizar',lambda:self.show_module('Honorarios y Pagos'))])
        self.fee_tree=self.tree(self.content,('description','client','case','agreed','paid','balance','due','status'),('Concepto','Cliente','Expediente','Acordado','Pagado','Saldo','Vence','Estado'),[220,190,130,100,100,100,110,120])
        self._fill_fees()
        summary=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); summary.pack(fill='x',pady=8)
        rows=self.svc.list_fee_agreements(); agreed=sum(r['agreed_cents'] for r in rows); paid=sum(r['paid_cents'] for r in rows); balance=agreed-paid
        tk.Label(summary,text=f"Total acordado: ${agreed/100:,.2f}     ·     Total abonado: ${paid/100:,.2f}     ·     Saldo pendiente: ${balance/100:,.2f}",bg=WHITE,fg=DARK,font=('Helvetica',11,'bold'),padx=12,pady=10).pack(anchor='w')

    def _fill_fees(self):
        if not hasattr(self,'fee_tree') or not self.fee_tree.winfo_exists(): return
        self.fee_tree.delete(*self.fee_tree.get_children())
        for f in self.svc.list_fee_agreements():
            self.fee_tree.insert('','end',iid=f['id'],values=(f['description'],f['client_name'],f.get('case_code') or '—',f"${float(f['agreed_amount']):,.2f}",f"${float(f['paid_amount']):,.2f}",f"${float(f['balance_amount']):,.2f}",f['due_date'] or '—',f['payment_status']))

    def fee_dialog(self):
        clients=self.svc.list_clients(); cases=self.svc.list_cases()
        if not clients:
            messagebox.showinfo('Falta cliente','Primero registra un cliente.',parent=self); self.show_module('Clientes'); return
        win=tk.Toplevel(self); win.title('Nuevo acuerdo de honorarios'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        tk.Label(win,text='Cliente',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=12,pady=6)
        cv=tk.StringVar(value=f"{clients[0]['full_name']} · {clients[0]['id']}"); ttk.Combobox(win,textvariable=cv,values=[f"{c['full_name']} · {c['id']}" for c in clients],state='readonly',width=45).grid(row=0,column=1,padx=12,pady=6)
        tk.Label(win,text='Expediente (opcional)',bg=CREAM,fg=DARK).grid(row=1,column=0,sticky='w',padx=12,pady=6)
        case_options=['— Sin expediente —']+[f"{c['case_code']} · {c['matter']} · {c['id']}" for c in cases]; casev=tk.StringVar(value=case_options[0]); ttk.Combobox(win,textvariable=casev,values=case_options,state='readonly',width=45).grid(row=1,column=1,padx=12,pady=6)
        specs=[('Concepto / descripción','description'),('Importe total acordado','amount'),('Fecha de vencimiento AAAA-MM-DD (opcional)','due_date'),('Notas','notes')]; fields={}
        for r,(label,key) in enumerate(specs,2):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=6)
            if key=='due_date': frame,e=self._date_entry(win,'',width=38); frame.grid(row=r,column=1,padx=12,pady=6,sticky='w')
            else: e=tk.Entry(win,width=48); e.grid(row=r,column=1,padx=12,pady=6)
            fields[key]=e
        def save():
            client_id=cv.get().rsplit(' · ',1)[-1]; case_id=casev.get().rsplit(' · ',1)[-1] if casev.get()!='— Sin expediente —' else None
            try:
                self.svc.create_fee_agreement(client_id,fields['description'].get(),fields['amount'].get(),case_id=case_id,due_date=fields['due_date'].get().strip(),notes=fields['notes'].get())
                win.destroy(); self.show_module('Honorarios y Pagos')
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar acuerdo',command=save).grid(row=6,column=1,sticky='e',padx=12,pady=12)

    def fee_payment_dialog(self):
        selected=self._selected(self.fee_tree) if hasattr(self,'fee_tree') and self.fee_tree.winfo_exists() else None
        if not selected: return
        agreement=next((f for f in self.svc.list_fee_agreements() if f['id']==selected),None)
        if not agreement: messagebox.showerror('Acuerdo no disponible','No se encontró el acuerdo seleccionado.'); return
        if agreement['balance_cents'] <= 0: messagebox.showinfo('Sin saldo','Este acuerdo no tiene saldo pendiente.'); return
        win=tk.Toplevel(self); win.title('Registrar abono'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        tk.Label(win,text=f"{agreement['client_name']} · {agreement['description']}\nSaldo pendiente: ${float(agreement['balance_amount']):,.2f}",bg=CREAM,fg=DARK,justify='left').grid(row=0,column=0,columnspan=2,sticky='w',padx=12,pady=10)
        specs=[('Importe del abono','amount'),('Fecha de pago AAAA-MM-DD','paid_on'),('Referencia / comprobante','reference'),('Notas','notes')]
        for r,(label,key) in enumerate(specs,1):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=6)
            if key=='paid_on': frame,e=self._date_entry(win,datetime.now().date().isoformat(),width=30); frame.grid(row=r,column=1,padx=12,pady=6,sticky='w')
            else: e=tk.Entry(win,width=40); e.grid(row=r,column=1,padx=12,pady=6)
            fields[key]=e
        tk.Label(win,text='Medio de pago',bg=CREAM,fg=DARK).grid(row=5,column=0,sticky='w',padx=12,pady=6); method=ttk.Combobox(win,values=['Efectivo','Transferencia','Tarjeta','Cheque','Otro'],state='readonly',width=37); method.set('Transferencia'); method.grid(row=5,column=1,padx=12,pady=6)
        def save():
            try:
                self.svc.record_fee_payment(selected,fields['amount'].get(),paid_on=fields['paid_on'].get().strip(),method=method.get(),reference=fields['reference'].get(),notes=fields['notes'].get())
                win.destroy(); self.show_module('Honorarios y Pagos')
            except Exception as exc: messagebox.showerror('No se pudo registrar el pago',str(exc),parent=win)
        ttk.Button(win,text='Registrar abono',command=save).grid(row=6,column=1,sticky='e',padx=12,pady=12)

    def fee_payments_view(self):
        self.heading('Pagos de honorarios','Historial de abonos registrados. Los importes se guardan en centavos para evitar errores comunes de redondeo.')
        self.buttonbar(self.content,[('Volver a honorarios',lambda:self.show_module('Honorarios y Pagos')),('Actualizar',self.fee_payments_view)])
        tree=self.tree(self.content,('date','client','concept','amount','method','reference'),('Fecha','Cliente','Concepto','Importe','Medio','Referencia'),[130,220,260,120,140,200])
        for p in self.svc.list_fee_payments(): tree.insert('','end',iid=p['id'],values=(p['paid_on'],p['client_name'],p['agreement_description'],f"${float(p['paid_amount']):,.2f}",p['method'],p['reference'] or '—'))

    def third_party_funds_view(self):
        self.heading('Fondos de terceros','Control separado del dinero recibido para gastos de clientes: ingresos, pagos a beneficiarios, devoluciones y saldo disponible. No se mezcla con los honorarios de la firma.')
        self.buttonbar(self.content,[('Nuevo fondo',self.third_party_fund_dialog),('Registrar movimiento',self.third_party_transaction_dialog),('Ver movimientos',self.third_party_transactions_view),('Cerrar fondo seleccionado',self.close_third_party_fund),('Actualizar',lambda:self.show_module('Fondos de Terceros'))])
        self.fund_tree=self.tree(self.content,('client','case','purpose','beneficiary','received','spent','balance','status'),('Cliente','Expediente','Finalidad','Beneficiario','Recibido USD','Aplicado/devol. USD','Saldo USD','Estado'),[180,120,210,160,105,130,105,95])
        self._fill_third_party_funds()

    def _fill_third_party_funds(self):
        if not hasattr(self,'fund_tree') or not self.fund_tree.winfo_exists(): return
        self.fund_tree.delete(*self.fund_tree.get_children())
        for f in self.svc.list_third_party_funds():
            self.fund_tree.insert('','end',iid=f['id'],values=(f['client_name'],f.get('case_code') or '—',f['purpose'],f['beneficiary'] or '—',f['received_amount'],f['spent_amount'],f['balance_amount'],f['status']))

    def third_party_fund_dialog(self):
        clients=self.svc.list_clients(); cases=self.svc.list_cases()
        if not clients: messagebox.showinfo('Se necesita un cliente','Registre primero un cliente.'); return
        win=tk.Toplevel(self); win.title('Nuevo fondo de terceros'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        tk.Label(win,text='Cliente',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=12,pady=6)
        client_opts=[f"{c['full_name']} · {c['id']}" for c in clients]; cv=ttk.Combobox(win,values=client_opts,state='readonly',width=46); cv.set(client_opts[0]); cv.grid(row=0,column=1,padx=12,pady=6)
        tk.Label(win,text='Expediente opcional',bg=CREAM,fg=DARK).grid(row=1,column=0,sticky='w',padx=12,pady=6)
        case_opts=['— Sin expediente —']+[f"{c['case_code']} · {c['matter']} · {c['id']}" for c in cases]; casev=ttk.Combobox(win,values=case_opts,state='readonly',width=46); casev.set(case_opts[0]); casev.grid(row=1,column=1,padx=12,pady=6)
        fields={}
        for r,(label,key) in enumerate([('Finalidad del dinero','purpose'),('Beneficiario / institución','beneficiary'),('Notas','notes')],2):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=6); e=tk.Entry(win,width=49); e.grid(row=r,column=1,padx=12,pady=6); fields[key]=e
        def save():
            client_id=cv.get().rsplit(' · ',1)[-1]; case_id=casev.get().rsplit(' · ',1)[-1] if casev.get()!='— Sin expediente —' else None
            try:
                self.svc.create_third_party_fund(client_id,fields['purpose'].get(),case_id=case_id,beneficiary=fields['beneficiary'].get(),notes=fields['notes'].get())
                win.destroy(); self.show_module('Fondos de Terceros')
            except Exception as exc: messagebox.showerror('No se pudo crear el fondo',str(exc),parent=win)
        ttk.Button(win,text='Guardar fondo',command=save).grid(row=5,column=1,sticky='e',padx=12,pady=12)

    def _selected_fund(self):
        if not hasattr(self,'fund_tree') or not self.fund_tree.winfo_exists(): return None
        selected=self.fund_tree.selection()
        if not selected: messagebox.showinfo('Seleccione un fondo','Seleccione un fondo de la lista.'); return None
        return selected[0]

    def third_party_transaction_dialog(self):
        fund_id=self._selected_fund()
        if not fund_id: return
        fund=next((x for x in self.svc.list_third_party_funds() if x['id']==fund_id),None)
        if not fund: return
        win=tk.Toplevel(self); win.title('Registrar movimiento de fondos'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        tk.Label(win,text=f"{fund['client_name']} · {fund['purpose']}\nSaldo disponible: USD {fund['balance_amount']}",bg=CREAM,fg=DARK,justify='left').grid(row=0,column=0,columnspan=2,sticky='w',padx=12,pady=10)
        fields={}
        for r,(label,key) in enumerate([('Importe USD','amount'),('Fecha','date'),('Categoría / trámite','category'),('Beneficiario / contraparte','counterparty'),('Referencia / comprobante','reference'),('Notas','notes')],1):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=5)
            if key=='date': frame,e=self._date_entry(win,datetime.now().date().isoformat(),width=30);frame.grid(row=r,column=1,padx=12,pady=5,sticky='w')
            else:e=tk.Entry(win,width=42);e.grid(row=r,column=1,padx=12,pady=5)
            fields[key]=e
        tk.Label(win,text='Tipo de movimiento',bg=CREAM,fg=DARK).grid(row=7,column=0,sticky='w',padx=12,pady=5); direction=ttk.Combobox(win,values=['Ingreso','Egreso','Devolución'],state='readonly',width=39); direction.set('Ingreso'); direction.grid(row=7,column=1,padx=12,pady=5)
        def save():
            try:
                self.svc.record_third_party_transaction(fund_id,direction.get(),fields['amount'].get(),transaction_date=fields['date'].get().strip(),category=fields['category'].get(),counterparty=fields['counterparty'].get(),reference=fields['reference'].get(),notes=fields['notes'].get())
                win.destroy(); self.show_module('Fondos de Terceros')
            except Exception as exc: messagebox.showerror('No se pudo registrar el movimiento',str(exc),parent=win)
        ttk.Button(win,text='Guardar movimiento',command=save).grid(row=8,column=1,sticky='e',padx=12,pady=12)

    def third_party_transactions_view(self):
        self.heading('Movimientos de fondos de terceros','Registro histórico de ingresos, egresos y devoluciones. Los movimientos no se borran desde esta pantalla.')
        self.buttonbar(self.content,[('Volver a fondos',lambda:self.show_module('Fondos de Terceros')),('Actualizar',self.third_party_transactions_view)])
        tree=self.tree(self.content,('date','client','purpose','direction','amount','counterparty','category','reference'),('Fecha','Cliente','Finalidad','Tipo','USD','Beneficiario','Categoría','Referencia'),[110,160,190,100,95,160,140,150])
        for x in self.svc.list_third_party_transactions(): tree.insert('','end',iid=x['id'],values=(x['transaction_date'],x['client_name'],x['purpose'],x['direction'],x['amount'],x['counterparty'] or '—',x['category'] or '—',x['reference'] or '—'))

    def close_third_party_fund(self):
        fund_id=self._selected_fund()
        if not fund_id: return
        try:
            self.svc.close_third_party_fund(fund_id); self.show_module('Fondos de Terceros')
        except Exception as exc: messagebox.showerror('No se puede cerrar el fondo',str(exc))

    def accounting_view(self):
        self.heading('Contabilidad de la firma','Registro contable separado de los fondos de terceros. Los pagos de honorarios se contabilizan automáticamente una sola vez; los gastos y otros ingresos pueden registrarse aquí.')
        self.buttonbar(self.content,[('Nuevo ingreso/gasto',self.accounting_dialog),('Actualizar',lambda:self.show_module('Contabilidad')),('Ver todos los movimientos',lambda:self.accounting_view())])
        if self._has_permission('finance.summary'):
            summary=self.svc.accounting_summary()
            box=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); box.pack(fill='x',pady=(0,10))
            tk.Label(box,text=f"Ingresos registrados: ${float(summary['income']):,.2f}     ·     Gastos registrados: ${float(summary['expense']):,.2f}     ·     Neto contable: ${float(summary['net']):,.2f}",bg=WHITE,fg=DARK,font=('Helvetica',11,'bold'),padx=12,pady=10).pack(anchor='w')
            tk.Label(self.content,text='Nota: este resumen refleja únicamente movimientos contabilizados en ALTIOR; no sustituye conciliación bancaria, declaraciones tributarias ni estados financieros revisados por un profesional.',bg=CREAM,fg=MUTED,wraplength=1000,justify='left').pack(anchor='w',pady=(0,8))
        else:
            tk.Label(self.content,text='Resumen global de ingresos, gastos y resultado restringido al rol Administrador. Puedes registrar movimientos autorizados, pero no consultar los totales de la firma.',bg=CREAM,fg=BURGUNDY,wraplength=1000,justify='left',font=('Helvetica',10,'bold')).pack(anchor='w',pady=(0,8))
        tree=self.tree(self.content,('date','type','category','description','client','case','amount','method','reference'),('Fecha','Tipo','Categoría','Descripción','Cliente','Expediente','Importe USD','Medio','Referencia'),[105,90,140,220,160,120,105,120,160])
        for x in self.svc.list_accounting_transactions():
            tree.insert('','end',iid=x['id'],values=(x['transaction_date'],x['transaction_type'],x['category'],x['description'],x.get('client_name') or '—',x.get('case_code') or '—',f"${float(x['amount']):,.2f}",x['payment_method'],x['reference'] or '—'))

    def accounting_dialog(self):
        clients=self.svc.list_clients(); cases=self.svc.list_cases()
        win=tk.Toplevel(self); win.title('Registrar ingreso o gasto'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        specs=[('Fecha AAAA-MM-DD','date'),('Categoría','category'),('Descripción','description'),('Importe USD','amount'),('Referencia','reference'),('Notas','notes')]; fields={}
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=5)
            if key=='date': frame,e=self._date_entry(win,datetime.now().date().isoformat(),width=30); frame.grid(row=r,column=1,padx=12,pady=5,sticky='w')
            else: e=tk.Entry(win,width=43); e.grid(row=r,column=1,padx=12,pady=5)
            fields[key]=e
        tk.Label(win,text='Tipo',bg=CREAM,fg=DARK).grid(row=6,column=0,sticky='w',padx=12,pady=5); typ=ttk.Combobox(win,values=['Ingreso','Gasto'],state='readonly',width=40); typ.set('Gasto'); typ.grid(row=6,column=1,padx=12,pady=5)
        tk.Label(win,text='Medio de pago',bg=CREAM,fg=DARK).grid(row=7,column=0,sticky='w',padx=12,pady=5); method=ttk.Combobox(win,values=['Efectivo','Transferencia','Tarjeta','Cheque','Otro'],state='readonly',width=40); method.set('Transferencia'); method.grid(row=7,column=1,padx=12,pady=5)
        tk.Label(win,text='Cliente opcional',bg=CREAM,fg=DARK).grid(row=8,column=0,sticky='w',padx=12,pady=5); c_opts=['— Sin cliente —']+[f"{c['full_name']} · {c['id']}" for c in clients]; cv=ttk.Combobox(win,values=c_opts,state='readonly',width=40); cv.set(c_opts[0]); cv.grid(row=8,column=1,padx=12,pady=5)
        tk.Label(win,text='Expediente opcional',bg=CREAM,fg=DARK).grid(row=9,column=0,sticky='w',padx=12,pady=5); ca_opts=['— Sin expediente —']+[f"{c['case_code']} · {c['matter']} · {c['id']}" for c in cases]; cav=ttk.Combobox(win,values=ca_opts,state='readonly',width=40); cav.set(ca_opts[0]); cav.grid(row=9,column=1,padx=12,pady=5)
        def save():
            try:
                client_id=cv.get().rsplit(' · ',1)[-1] if cv.get()!='— Sin cliente —' else None
                case_id=cav.get().rsplit(' · ',1)[-1] if cav.get()!='— Sin expediente —' else None
                self.svc.create_accounting_transaction(typ.get(),fields['amount'].get(),transaction_date=fields['date'].get().strip(),category=fields['category'].get(),description=fields['description'].get(),client_id=client_id,case_id=case_id,payment_method=method.get(),reference=fields['reference'].get(),notes=fields['notes'].get())
                win.destroy(); self.show_module('Contabilidad')
            except Exception as exc: messagebox.showerror('No se pudo guardar el movimiento',str(exc),parent=win)
        ttk.Button(win,text='Guardar movimiento',command=save).grid(row=10,column=1,sticky='e',padx=12,pady=12)


    def users_view(self):
        self.heading('Usuarios y permisos','Crea cuentas individuales para esta firma, asigna roles y desactiva accesos cuando una persona deja el equipo. El acceso a la aplicación exige autenticación local; los permisos se verifican en la navegación y en las operaciones del servicio principal.')
        self.buttonbar(self.content,[('Crear usuario',self.user_dialog),('Activar seleccionado',lambda:self._set_user_active(True)),('Desactivar seleccionado',lambda:self._set_user_active(False)),('Actualizar',lambda:self.show_module('Usuarios'))])
        self.user_tree=self.tree(self.content,('name','email','role','active','change','locked'),('Nombre','Correo','Rol','Estado','Cambio de clave','Bloqueo temporal'),[220,240,150,90,150,170])
        for u in self.users.list_users():
            self.user_tree.insert('','end',iid=u['id'],values=(u['full_name'],u['email'],u['role'],'Activo' if u['active'] else 'Inactivo','Sí' if u['must_change_password'] else 'No','Sí' if u['locked_until'] else 'No'))
        tk.Label(self.content,text='Roles: Administrador, Abogado, Asistente, Contabilidad y Solo lectura. Los permisos se aplican en las acciones de la interfaz y en las operaciones principales del servicio; las integraciones externas aún requieren controles equivalentes antes de producción.',bg=CREAM,fg=MUTED,wraplength=1000,justify='left').pack(anchor='w',pady=8)

    def user_dialog(self):
        win=tk.Toplevel(self); win.title('Crear usuario de ALTIOR'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        fields={}
        specs=[('Nombre completo','name'),('Correo de acceso','email'),('Contraseña temporal','password')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=7)
            e=tk.Entry(win,width=42,show='•' if key=='password' else '')
            e.grid(row=r,column=1,padx=12,pady=7); fields[key]=e
        tk.Label(win,text='Rol',bg=CREAM,fg=DARK).grid(row=3,column=0,sticky='w',padx=12,pady=7)
        role=ttk.Combobox(win,values=ROLES,state='readonly',width=39); role.set('Abogado'); role.grid(row=3,column=1,padx=12,pady=7)
        tk.Label(win,text='La contraseña temporal debe tener al menos 12 caracteres e incluir mayúscula, minúscula y número.',bg=CREAM,fg=MUTED,wraplength=440,justify='left').grid(row=4,column=0,columnspan=2,padx=12,pady=7,sticky='w')
        def save():
            try:
                self.users.create_user(fields['name'].get(),fields['email'].get(),role.get(),fields['password'].get())
                win.destroy(); self.show_module('Usuarios')
                messagebox.showinfo('Usuario creado','La cuenta se guardó. Entrega la contraseña temporal por un canal seguro y exige un cambio antes del uso real.',parent=self)
            except Exception as exc: messagebox.showerror('No se pudo crear el usuario',str(exc),parent=win)
        ttk.Button(win,text='Crear cuenta',command=save).grid(row=5,column=1,sticky='e',padx=12,pady=12)

    def _set_user_active(self,active):
        ident=self._selected(self.user_tree)
        if not ident:return
        try:
            self.users.set_active(ident,active); self.show_module('Usuarios')
        except Exception as exc: messagebox.showerror('No se pudo actualizar',str(exc),parent=self)

    def _date_entry(self,parent,initial='',include_time=False,width=38):
        frame=tk.Frame(parent,bg=CREAM)
        entry=tk.Entry(frame,width=width)
        entry.pack(side='left')
        if initial: entry.insert(0,initial)
        ttk.Button(frame,text='▦',width=3,command=lambda e=entry,t=include_time:self._calendar_picker(e,include_time=t)).pack(side='left',padx=4)
        return frame,entry

    def _calendar_picker(self, entry, include_time=False):
        """Selector visual de fecha/hora integrado al formulario (sin dependencia externa)."""
        current = entry.get().strip()
        parsed = None
        for fmt in ('%Y-%m-%d %H:%M','%Y-%m-%d','%d/%m/%Y'):
            try:
                parsed = datetime.strptime(current, fmt); break
            except ValueError: pass
        parsed = parsed or datetime.now()
        win = tk.Toplevel(self); win.title('Seleccionar fecha' + (' y hora' if include_time else '')); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        state = {'year': parsed.year, 'month': parsed.month, 'day': parsed.day}
        head = tk.Frame(win, bg=CREAM); head.pack(fill='x', padx=8, pady=8)
        grid = tk.Frame(win, bg=CREAM); grid.pack(padx=8, pady=4)
        def render():
            for child in head.winfo_children(): child.destroy()
            for child in grid.winfo_children(): child.destroy()
            ttk.Button(head,text='‹',width=3,command=lambda:shift(-1)).pack(side='left')
            tk.Label(head,text=f"{pycalendar.month_name[state['month']]} {state['year']}",bg=CREAM,fg=DARK,font=('Helvetica',11,'bold')).pack(side='left',padx=12)
            ttk.Button(head,text='›',width=3,command=lambda:shift(1)).pack(side='left')
            for col,dayname in enumerate(('Lu','Ma','Mi','Ju','Vi','Sá','Do')): tk.Label(grid,text=dayname,bg=BEIGE,fg=DARK,width=4).grid(row=0,column=col,padx=1,pady=1)
            for rr,week in enumerate(pycalendar.monthcalendar(state['year'],state['month']),1):
                for cc,day in enumerate(week):
                    if day: ttk.Button(grid,text=str(day),width=3,command=lambda d=day:choose(d)).grid(row=rr,column=cc,padx=1,pady=1)
            if include_time:
                bottom=tk.Frame(win,bg=CREAM); bottom.pack(fill='x',padx=8,pady=8)
                tk.Label(bottom,text='Hora',bg=CREAM,fg=DARK).pack(side='left')
                hour=tk.Spinbox(bottom,from_=0,to=23,width=3,format='%02.0f'); hour.delete(0,'end'); hour.insert(0,parsed.strftime('%H')); hour.pack(side='left',padx=4)
                tk.Label(bottom,text=':',bg=CREAM,fg=DARK).pack(side='left')
                minute=tk.Spinbox(bottom,from_=0,to=59,width=3,format='%02.0f',increment=5); minute.delete(0,'end'); minute.insert(0,parsed.strftime('%M')); minute.pack(side='left',padx=4)
                win._time_widgets=(hour,minute)
        def shift(delta):
            month=state['month']+delta; year=state['year']
            if month<1: month=12; year-=1
            if month>12: month=1; year+=1
            state.update(year=year,month=month,day=1); render()
        def choose(day):
            state['day']=day
            try:
                if include_time:
                    hh,mm=win._time_widgets; value=f"{state['year']:04d}-{state['month']:02d}-{day:02d} {int(hh.get()):02d}:{int(mm.get()):02d}"
                else: value=f"{state['year']:04d}-{state['month']:02d}-{day:02d}"
                entry.delete(0,'end'); entry.insert(0,value); win.destroy()
            except Exception as exc: messagebox.showerror('Fecha/hora no válida',str(exc),parent=win)
        render()

    def config_view(self):
        self.heading('Configuración de la firma','Cambia la identidad visual, el logotipo y las preferencias. Los cambios se aplican al panel sin reiniciar.')
        values=self.settings.get_all(); outer=tk.Frame(self.content,bg=CREAM); outer.pack(fill='both',expand=True)
        canvas=tk.Canvas(outer,bg=CREAM,highlightthickness=0); scroll=ttk.Scrollbar(outer,orient='vertical',command=canvas.yview); canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y'); canvas.pack(side='left',fill='both',expand=True)
        form=tk.Frame(canvas,bg=CREAM); canvas.create_window((0,0),window=form,anchor='nw'); form.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        fields={}; color_keys={'primary_color':'Color principal','dark_color':'Color oscuro','accent_color':'Color de acento','background_color':'Fondo','text_color':'Texto'}; swatches={}; defaults={'primary_color':'#6D1F2B','dark_color':'#531720','accent_color':'#E8DDCB','background_color':'#F7F4EF','text_color':'#292929'}
        sections=[('Identidad de la firma',[('Nombre de la firma','firm_name'),('Dirección','firm_address'),('Teléfono','firm_phone'),('Correo','firm_email'),('Sitio web','firm_website')]),('Agenda y alertas',[('Zona horaria','timezone'),('Formato de fecha','date_format'),('Alerta urgente (horas)','alert_urgent_hours'),('Alerta próxima (días)','alert_soon_days'),('Recordatorios de audiencias (días separados por coma)','hearing_reminders')]),('Documentos y almacenamiento',[('Pie de documentos','document_footer'),('Categoría documental predeterminada','default_document_category'),('Carpeta de exportación','export_folder'),('Moneda','currency')]),('Tipografía',[('Familia de letra','font_family'),('Tamaño de letra','font_size')])]
        r=0
        for section,specs in sections:
            tk.Label(form,text=section,bg=CREAM,fg=DARK,font=('Helvetica',13,'bold')).grid(row=r,column=0,columnspan=4,sticky='w',padx=10,pady=(12,4)); r+=1
            for label,key in specs:
                tk.Label(form,text=label,bg=CREAM,fg=TEXT).grid(row=r,column=0,sticky='w',padx=10,pady=4)
                if key=='font_family':
                    ent=ttk.Combobox(form,values=('Helvetica','Arial','Times New Roman','Georgia','Verdana','Aptos'),state='readonly',width=47);ent.set(values.get(key,'Helvetica'))
                elif key=='font_size':
                    ent=ttk.Combobox(form,values=tuple(str(x) for x in (8,9,10,11,12,13,14,16,18)),state='readonly',width=47);ent.set(values.get(key,'10'))
                else:
                    ent=tk.Entry(form,width=50); ent.insert(0,values.get(key,'') or '')
                ent.grid(row=r,column=1,columnspan=3,sticky='ew',padx=8,pady=4); fields[key]=ent; r+=1
        # Logo picker with persistent app-owned copy and visible preview.
        tk.Label(form,text='Logotipo de la firma',bg=CREAM,fg=DARK,font=('Helvetica',13,'bold')).grid(row=r,column=0,columnspan=4,sticky='w',padx=10,pady=(12,4)); r+=1
        logo_var=tk.StringVar(value=values.get('logo_path','') or '')
        logo_label=tk.Label(form,text=(Path(logo_var.get()).name if logo_var.get() else 'No se ha seleccionado un logotipo'),bg=WHITE,fg=MUTED,anchor='w',padx=8)
        logo_label.grid(row=r,column=0,columnspan=2,sticky='ew',padx=8,pady=4)
        preview=tk.Label(form,text='Vista previa del logotipo',bg=WHITE,fg=MUTED,width=22,height=4,relief='groove'); preview.grid(row=r,column=2,rowspan=2,padx=8,pady=4,sticky='nsew')
        logo_img_ref={'img':None}
        def show_logo_preview(path):
            logo_img_ref['img']=None
            if not path or not os.path.isfile(path): preview.configure(image='',text='Vista previa del logotipo'); return
            try:
                if Image is not None:
                    im=Image.open(path).convert('RGBA'); im.thumbnail((190,70)); logo_img_ref['img']=ImageTk.PhotoImage(im)
                else: logo_img_ref['img']=tk.PhotoImage(file=path)
                preview.configure(image=logo_img_ref['img'],text='')
            except Exception: preview.configure(image='',text='Formato no previsualizable; se conservará el archivo')
        def choose_logo():
            path=filedialog.askopenfilename(title='Seleccionar logotipo',filetypes=[('Imágenes','*.png *.jpg *.jpeg *.webp *.gif')])
            if not path:return
            try:
                saved=self._copy_logo_to_app_data(path); logo_var.set(saved); logo_label.configure(text=Path(saved).name); show_logo_preview(saved)
            except Exception as exc: messagebox.showerror('No se pudo cargar el logotipo',str(exc),parent=self)
        ttk.Button(form,text='Subir / cambiar logotipo…',command=choose_logo).grid(row=r,column=1,sticky='w',padx=8,pady=4)
        ttk.Button(form,text='Quitar logotipo',command=lambda:(logo_var.set(''),logo_label.configure(text='No se ha seleccionado un logotipo'),show_logo_preview(''))).grid(row=r+1,column=1,sticky='w',padx=8,pady=4); r+=2
        show_logo_preview(logo_var.get())
        tk.Label(form,text='Colores de la firma',bg=CREAM,fg=DARK,font=('Helvetica',13,'bold')).grid(row=r,column=0,columnspan=4,sticky='w',padx=10,pady=(14,5));r+=1
        for key,label in color_keys.items():
            tk.Label(form,text=label,bg=CREAM,fg=TEXT).grid(row=r,column=0,sticky='w',padx=10,pady=5)
            color_value=values.get(key,defaults[key]) or defaults[key]
            sw=tk.Label(form,text='        ',bg=color_value,relief='groove',width=12); sw.grid(row=r,column=1,sticky='w',padx=8,pady=4)
            swatches[key]=sw; fields[key]=tk.StringVar(value=color_value)
            def pick(k=key,swatch=sw):
                current=fields[k].get()
                chosen=colorchooser.askcolor(color=current,parent=self,title='Selecciona '+color_keys[k])[1]
                if chosen: fields[k].set(chosen); swatch.configure(bg=chosen)
            ttk.Button(form,text='Elegir color…',command=pick).grid(row=r,column=2,sticky='w',padx=5,pady=4);r+=1
        def reset_colors():
            for key,value in defaults.items(): fields[key].set(value); swatches[key].configure(bg=value)
        actions=tk.Frame(form,bg=CREAM);actions.grid(row=r,column=0,columnspan=4,sticky='e',padx=8,pady=14)
        ttk.Button(actions,text='Restablecer colores originales',command=reset_colors).pack(side='left',padx=4)
        ttk.Button(actions,text='Vista previa',command=lambda:messagebox.showinfo('Vista previa','Los colores y el logotipo se mostrarán en el panel cuando pulses “Guardar y aplicar ahora”.',parent=self)).pack(side='left',padx=4)
        def save():
            data={}
            for k,w in fields.items(): data[k]=w.get().strip() if hasattr(w,'get') else ''
            data['logo_path']=logo_var.get().strip()
            try:
                self.settings.update(data)
                self._apply_theme_values(self.settings.get_all())
                messagebox.showinfo('Configuración actualizada','Se guardaron el nombre, los colores y el logotipo. Los cambios ya están aplicados al panel.',parent=self)
            except Exception as exc: messagebox.showerror('No se pudo guardar la configuración',str(exc),parent=self)
        ttk.Button(actions,text='Guardar y aplicar ahora',command=save).pack(side='left',padx=4)
        form.columnconfigure(1,weight=1); form.columnconfigure(3,weight=1)
        tk.Label(form,text='Los colores se seleccionan visualmente; no necesitas conocer ni escribir códigos. “Restablecer colores originales” recupera la paleta inicial de ALTIOR.',bg=WHITE,fg=MUTED,justify='left',padx=12,pady=12,wraplength=950).grid(row=r+1,column=0,columnspan=4,sticky='ew',padx=8,pady=8)
    def _choose_file_into(self, entry):
        path=filedialog.askopenfilename(title='Seleccionar logotipo',filetypes=[('Imágenes','*.png *.jpg *.jpeg *.webp'),('Todos los archivos','*.*')])
        if path: entry.delete(0,'end'); entry.insert(0,path)
    def _choose_dir_into(self, entry):
        path=filedialog.askdirectory(title='Seleccionar carpeta de exportación')
        if path: entry.delete(0,'end'); entry.insert(0,path)
    def _firm_name(self):
        with self.db.connect() as c:
            r=c.execute('SELECT name FROM firms WHERE id=?',(self.firm_id,)).fetchone(); return r['name'] if r else 'No definida'
    def legal_library_view(self):
        self.heading('Biblioteca Jurídica','Registra fuentes, datos de publicación, enlaces oficiales y artículos para búsqueda local. El estado de vigencia requiere comprobación humana; no se certifica automáticamente.')
        self.buttonbar(self.content,[('Registrar fuente normativa',self.legal_source_dialog),('Registrar artículo',self.legal_article_dialog),('Importar archivo',self.legal_import_dialog),('Actualizar',lambda:self.show_module('Biblioteca Jurídica'))])
        search=tk.Frame(self.content,bg=CREAM); search.pack(fill='x',pady=(0,8)); tk.Label(search,text='Buscar norma / materia / emisor:',bg=CREAM,fg=DARK).pack(side='left'); self.legal_search=tk.Entry(search,width=42); self.legal_search.pack(side='left',padx=8); ttk.Button(search,text='Buscar',command=self.fill_legal_sources).pack(side='left'); ttk.Button(search,text='Limpiar',command=lambda:(self.legal_search.delete(0,'end'),self.fill_legal_sources())).pack(side='left',padx=5)
        self.legal_tree=self.tree(self.content,('title','type','subject','issuer','version','status','url'),('Norma','Tipo','Materia','Emisor','Versión','Verificación','Fuente oficial'),[230,130,150,170,150,180,260]); self.fill_legal_sources()
        tk.Label(self.content,text='Consejo: registra primero los metadatos y el enlace oficial; importa el texto de cada artículo solo después de comprobar la fuente y la versión.',bg=CREAM,fg=MUTED,wraplength=1000,justify='left').pack(anchor='w',pady=8)
    def fill_legal_sources(self):
        if not hasattr(self,'legal_tree') or not self.legal_tree.winfo_exists(): return
        self.legal_tree.delete(*self.legal_tree.get_children()); q=self.legal_search.get() if hasattr(self,'legal_search') else ''
        for row in self.svc.list_legal_sources(q): self.legal_tree.insert('','end',iid=row['id'],values=(row['title'],row['norm_type'],row['subject'],row['issuing_body'],row['version_label'],row['verified_status'],row['official_url']))
    def legal_source_dialog(self):
        win=tk.Toplevel(self); win.title('Registrar fuente normativa'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        specs=[('Nombre oficial *','title'),('Tipo de norma *','norm_type'),('Materia','subject'),('Emisor','issuing_body'),('Número Registro Oficial','official_number'),('Fecha publicación','publication_date'),('URL oficial','official_url'),('Versión / reforma','version_label'),('Fecha verificación','verified_on'),('Notas','notes')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=10,pady=4)
            if key in ('publication_date','verified_on'): frame,e=self._date_entry(win,'',width=48); frame.grid(row=r,column=1,padx=10,pady=4,sticky='w')
            else: e=tk.Entry(win,width=58); e.grid(row=r,column=1,padx=10,pady=4)
            fields[key]=e
        status=tk.StringVar(value='Pendiente de verificación'); tk.Label(win,text='Estado',bg=CREAM,fg=DARK).grid(row=len(specs),column=0,sticky='w',padx=10,pady=4); ttk.Combobox(win,textvariable=status,values=['Pendiente de verificación','En revisión','Contrastada','Requiere actualización'],state='readonly',width=55).grid(row=len(specs),column=1,padx=10,pady=4)
        def save():
            try: self.svc.create_legal_source(**{k:e.get() for k,e in fields.items()},verified_status=status.get()); win.destroy(); self.show_module('Biblioteca Jurídica')
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar fuente',command=save).grid(row=len(specs)+1,column=1,sticky='e',padx=10,pady=12)
    def legal_import_dialog(self):
        sources=self.svc.list_legal_sources()
        if not sources:
            messagebox.showinfo('Primero registra una fuente','Registra primero la fuente normativa a la que se asociará el documento.')
            return
        win=tk.Toplevel(self); win.title('Importar documento a la Biblioteca Jurídica'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        tk.Label(win,text='Fuente normativa',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=10,pady=7)
        source_var=tk.StringVar(value=sources[0]['title'])
        ttk.Combobox(win,textvariable=source_var,values=[x['title'] for x in sources],state='readonly',width=54).grid(row=0,column=1,padx=10,pady=7)
        tk.Label(win,text='Archivo',bg=CREAM,fg=DARK).grid(row=1,column=0,sticky='w',padx=10,pady=7)
        path_var=tk.StringVar()
        ocr_var=tk.BooleanVar(value=False)
        tk.Entry(win,textvariable=path_var,width=48,state='readonly').grid(row=1,column=1,sticky='w',padx=10,pady=7)
        def choose():
            path=filedialog.askopenfilename(parent=win,title='Seleccionar documento jurídico',filetypes=[('Documentos compatibles','*.pdf *.txt *.md *.html *.htm *.docx'),('Todos los archivos','*.*')])
            if path:path_var.set(path)
        ttk.Button(win,text='Elegir archivo…',command=choose).grid(row=1,column=2,padx=6,pady=7)
        tk.Checkbutton(win,text='Intentar OCR en PDF escaneado (máximo 20 páginas; requiere Tesseract, Poppler y dependencias opcionales)',variable=ocr_var,bg=CREAM,fg=DARK,activebackground=CREAM,selectcolor=CREAM,wraplength=650,justify='left').grid(row=2,column=0,columnspan=3,sticky='w',padx=10,pady=4)
        tk.Label(win,text='Se admiten PDF con texto, TXT, Markdown, HTML y DOCX. El OCR puede cometer errores en números, nombres, artículos y tildes; revisa siempre el resultado contra la fuente oficial. No se certifican vigencia ni autenticidad.',bg=CREAM,fg=MUTED,wraplength=650,justify='left').grid(row=3,column=0,columnspan=3,sticky='w',padx=10,pady=6)
        def import_file():
            from altior.legal_import import extract_text, split_articles, file_provenance
            from pathlib import Path
            try:
                if not path_var.get(): raise ValueError('Selecciona un archivo.')
                path=Path(path_var.get()); provenance=file_provenance(path); extracted=extract_text(path, ocr=ocr_var.get())
                source=next(x for x in sources if x['title']==source_var.get())
                previous=self.svc.find_legal_import_by_hash(provenance['sha256'])
                if previous:
                    preview='\n'.join(f"• {row['source_title']} — {row['article_number']}" for row in previous[:8])
                    more=f"\n… y {len(previous)-8} registro(s) adicional(es)." if len(previous)>8 else ''
                    proceed=messagebox.askyesno('Posible importación duplicada',
                        f"Este archivo ya aparece en la biblioteca por su misma huella SHA-256.\n\n{preview}{more}\n\n¿Deseas importarlo de todas formas?",parent=win)
                    if not proceed: return
                trace=(f'Archivo local: {provenance["file_name"]}; tamaño={provenance["size_bytes"]} bytes; SHA-256={provenance["sha256"]}; importado_UTC={provenance["imported_at_utc"]}. El hash identifica el archivo, no acredita autenticidad ni vigencia. ')
                sections=split_articles(extracted)
                if sections:
                    for number, heading, body in sections:
                        self.svc.create_legal_article(source['id'],number,body,heading=heading,source_reference=trace+'División automática heurística.',effective_status='Pendiente de verificación')
                    result=f'Se detectaron y guardaron {len(sections)} posibles artículos.'
                else:
                    self.svc.create_legal_article(source['id'],'Documento importado',extracted,heading=path.stem,source_reference=trace,effective_status='Pendiente de verificación')
                    result='No se detectó una estructura clara de artículos; se guardó el documento completo en un registro.'
                win.destroy(); self.show_module('Biblioteca Jurídica')
                messagebox.showinfo('Importación completada',result+' El reconocimiento es automático y puede equivocarse. Revisa números, encabezados, texto completo, fuente, versión y vigencia antes de citar.')
            except Exception as exc: messagebox.showerror('No se pudo importar',str(exc),parent=win)
        ttk.Button(win,text='Importar documento',command=import_file).grid(row=4,column=1,sticky='e',padx=10,pady=12)

    def legal_article_dialog(self):
        sources=self.svc.list_legal_sources()
        if not sources: messagebox.showinfo('Primero registra una fuente','Registra el cuerpo normativo y su fuente antes de añadir artículos.'); return
        win=tk.Toplevel(self); win.title('Registrar artículo normativo'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        tk.Label(win,text='Fuente normativa',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=10,pady=5); source_var=tk.StringVar(value=sources[0]['title']); combo=ttk.Combobox(win,textvariable=source_var,values=[x['title'] for x in sources],state='readonly',width=52); combo.grid(row=0,column=1,padx=10,pady=5)
        fields={}; specs=[('Artículo / numeral','article_number'),('Título','heading'),('Referencia de origen','source_reference')]
        for r,(label,key) in enumerate(specs,1): tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=10,pady=5); e=tk.Entry(win,width=56); e.grid(row=r,column=1,padx=10,pady=5); fields[key]=e
        tk.Label(win,text='Texto del artículo',bg=CREAM,fg=DARK).grid(row=4,column=0,sticky='nw',padx=10,pady=5); body=tk.Text(win,width=56,height=12,wrap='word'); body.grid(row=4,column=1,padx=10,pady=5)
        status=tk.StringVar(value='Pendiente de verificación'); ttk.Combobox(win,textvariable=status,values=['Pendiente de verificación','Vigente verificado','Reformado o derogado','En revisión'],state='readonly',width=53).grid(row=5,column=1,padx=10,pady=5)
        def save():
            try:
                src=next(x for x in sources if x['title']==source_var.get()); self.svc.create_legal_article(src['id'],fields['article_number'].get(),body.get('1.0','end').strip(),heading=fields['heading'].get(),source_reference=fields['source_reference'].get(),effective_status=status.get()); win.destroy(); self.show_module('Biblioteca Jurídica')
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar artículo',command=save).grid(row=6,column=1,sticky='e',padx=10,pady=12)
    def deadline_calculator_view(self):
        self.heading('Calculadora de Plazos y Términos','Esta etapa crea borradores auditables y los conecta con la agenda. No computa días hábiles ni certifica plazos legales; verifica la norma, el evento procesal, el calendario oficial y las reglas especiales antes de usar una fecha.')
        self.buttonbar(self.content,[('Nuevo cálculo borrador',self.deadline_dialog),('Actualizar historial',lambda:self.show_module('Calculadora de Plazos'))])
        self.deadline_tree=self.tree(self.content,('title','event','start','duration','unit','due','status','source','case'),('Actuación','Evento inicial','Fecha inicial','Duración','Unidad','Fecha estimada','Estado','Norma','Expediente'),[210,170,115,75,125,145,170,180,120])
        for row in self.svc.list_deadline_calculations(): self.deadline_tree.insert('','end',iid=row['id'],values=(row['title'],row['trigger_event'],row['start_date'],row['duration_value'],row['unit'],row['computed_due'] or 'Sin cálculo automático',row['computation_status'],row.get('source_title') or 'Pendiente',row.get('case_code') or '—'))
    def deadline_dialog(self):
        win=tk.Toplevel(self); win.title('Nuevo cálculo preliminar'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        specs=[('Nombre de actuación *','title'),('Evento inicial *','trigger_event'),('Fecha inicial AAAA-MM-DD *','start_date'),('Duración entera *','duration_value'),('Referencia artículo','article_reference'),('Supuestos y regla confirmada','assumptions'),('Notas','notes')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=10,pady=4)
            if key=='start_date': frame,e=self._date_entry(win,datetime.now().strftime('%Y-%m-%d'),width=34); frame.grid(row=r,column=1,padx=10,pady=4,sticky='w')
            else: e=tk.Entry(win,width=48); e.grid(row=r,column=1,padx=10,pady=4)
            fields[key]=e
        fields['duration_value'].insert(0,'5')
        unit=tk.StringVar(value='Días calendario'); ttk.Combobox(win,textvariable=unit,values=['Días calendario','Días hábiles','Horas','Meses','Años'],state='readonly',width=45).grid(row=len(specs),column=1,padx=10,pady=4)
        srcs=self.svc.list_legal_sources(); sourcevar=tk.StringVar(value='(sin fuente seleccionada)'); ttk.Combobox(win,textvariable=sourcevar,values=['(sin fuente seleccionada)']+[x['title'] for x in srcs],state='readonly',width=45).grid(row=len(specs)+1,column=1,padx=10,pady=4); tk.Label(win,text='Fuente normativa (opcional)',bg=CREAM,fg=DARK).grid(row=len(specs)+1,column=0,sticky='w',padx=10,pady=4)
        cases=self.svc.list_cases(); casevar=tk.StringVar(value='(sin expediente)'); ttk.Combobox(win,textvariable=casevar,values=['(sin expediente)']+[f"{x['case_code']} · {x['matter']}" for x in cases],state='readonly',width=45).grid(row=len(specs)+2,column=1,padx=10,pady=4); tk.Label(win,text='Expediente (opcional)',bg=CREAM,fg=DARK).grid(row=len(specs)+2,column=0,sticky='w',padx=10,pady=4)
        tk.Label(win,text='Los días hábiles se guardan sin fecha automática. Las demás fechas son orientativas, no vencimientos jurídicos validados.',bg=CREAM,fg=BURGUNDY,wraplength=600,justify='left').grid(row=len(specs)+3,column=0,columnspan=2,padx=10,pady=8)
        def save():
            try:
                source_id=next((x['id'] for x in srcs if x['title']==sourcevar.get()),None); case_id=next((x['id'] for x in cases if f"{x['case_code']} · {x['matter']}"==casevar.get()),None)
                cid=self.svc.calculate_deadline_draft(fields['title'].get(),fields['trigger_event'].get(),fields['start_date'].get(),int(fields['duration_value'].get()),unit.get(),case_id=case_id,norm_source_id=source_id,article_reference=fields['article_reference'].get(),assumptions=fields['assumptions'].get(),notes=fields['notes'].get())
                messagebox.showinfo('Borrador guardado','Se guardó el cálculo como BORRADOR NO VALIDADO. Revísalo jurídicamente antes de confiar en una fecha. Si existe una fecha estimada, se creó una actividad marcada para revisión en Agenda.',parent=win); win.destroy(); self.show_module('Calculadora de Plazos')
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar borrador',command=save).grid(row=len(specs)+4,column=1,sticky='e',padx=10,pady=12)

    def documents_view(self):
        self.heading('Gestión Documental','Archivos vinculados a clientes y expedientes. Los archivos se copian al almacenamiento privado local de la firma; el prototipo no cifra todavía los archivos en reposo.')
        search=tk.StringVar(); bar=tk.Frame(self.content,bg=CREAM); bar.pack(fill='x',pady=(0,8)); tk.Label(bar,text='Buscar',bg=CREAM,fg=TEXT).pack(side='left'); ent=ttk.Entry(bar,textvariable=search,width=35); ent.pack(side='left',padx=6)
        self.buttonbar(self.content,[('Adjuntar archivo',lambda:self.add_document_dialog()),('Verificar seleccionado',self.verify_selected_document),('Verificar todos',self.verify_all_documents),('Archivar seleccionado',self.archive_document),('Restaurar seleccionado',self.restore_document),('Abrir archivo',self.open_document)])
        self.doc_tree=self.tree(self.content,('title','category','client','case','authority','attorney','filename','date','state'),('Título','Categoría','Cliente','Expediente','Autoridad','Responsable','Archivo','Fecha','Estado'),[200,110,170,130,150,150,160,120,90])
        def refresh(*_):
            self.doc_tree.delete(*self.doc_tree.get_children())
            for d in self.docs.list_files(search.get(),include_archived=True): self.doc_tree.insert('','end',iid=d['id'],values=(d['title'],d['category'],d.get('client_name') or '—',d.get('case_code') or '—',d.get('authority') or '—',d.get('responsible_attorney') or '—',d['original_name'],d['created_at'][:10], 'Archivado' if d['archived_at'] else 'Activo'))
        search.trace_add('write',refresh); self._refresh_documents=refresh; refresh()
    def verify_selected_document(self):
        if not hasattr(self, 'doc_tree') or not self.doc_tree.selection():
            messagebox.showwarning('Seleccionar documento', 'Selecciona un documento para verificar.', parent=self); return
        try:
            result = self.docs.verify_file(self.doc_tree.selection()[0])
            if result['integrity'] == 'ok':
                messagebox.showinfo('Integridad verificada', f"El archivo coincide con su huella registrada.\nSHA-256: {result['actual_sha256']}", parent=self)
            else:
                messagebox.showerror('Advertencia de integridad', f"El archivo no coincide con la huella registrada. No se ha modificado ni sustituido.\nEsperado: {result['expected_sha256']}\nActual: {result['actual_sha256']}", parent=self)
        except Exception as exc: messagebox.showerror('No se pudo verificar', str(exc), parent=self)

    def verify_all_documents(self):
        try:
            results = self.docs.verify_all_files(include_archived=True)
            ok = sum(x['integrity'] == 'ok' for x in results)
            issues = [x for x in results if x['integrity'] != 'ok']
            detail = '\n'.join(f"{x['original_name']}: {x['integrity']}" for x in issues[:20]) or 'No se detectaron discrepancias.'
            messagebox.showinfo('Resultado de verificación', f"Archivos revisados: {len(results)}\nCorrectos: {ok}\nIncidencias: {len(issues)}\n\n{detail}", parent=self)
        except Exception as exc: messagebox.showerror('No se pudo verificar', str(exc), parent=self)

    def add_document_dialog(self):
        win=tk.Toplevel(self); win.title('Adjuntar documento'); win.geometry('760x600'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        clients=self.svc.list_clients();cases=self.svc.list_cases();fields={}
        specs=[('Título','title'),('Categoría','category'),('Cliente (opcional)','client'),('Expediente (opcional)','case'),('Autoridad / unidad judicial','authority'),('Abogado responsable','responsible'),('Descripción','description')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=5)
            if key=='category':v=tk.StringVar(value='Otro');w=ttk.Combobox(win,textvariable=v,values=ALLOWED_CATEGORIES,state='readonly',width=46)
            elif key=='client':
                opts=['— Sin cliente —']+[f"{c['full_name']} · {c['id']}" for c in clients];v=tk.StringVar(value=opts[0]);w=ttk.Combobox(win,textvariable=v,values=opts,state='readonly',width=46)
            elif key=='case':
                opts=['— Sin expediente —']+[f"{c['case_code']} · {c['matter']} · {c['id']}" for c in cases];v=tk.StringVar(value=opts[0]);w=ttk.Combobox(win,textvariable=v,values=opts,state='readonly',width=46)
            elif key=='authority':v=tk.StringVar();w=ttk.Combobox(win,textvariable=v,values=['Unidad Judicial','Tribunal','Corte Provincial','Corte Nacional','Fiscalía','Autoridad administrativa','Otra'],width=46)
            else:v=tk.StringVar();w=ttk.Entry(win,textvariable=v,width=49)
            w.grid(row=r,column=1,padx=12,pady=5,sticky='ew');fields[key]=v
        chosen={'path':''}
        def pick():
            path=filedialog.askopenfilename(parent=win,title='Seleccionar archivo')
            if path:chosen['path']=path;file_label.configure(text=Path(path).name)
        ttk.Button(win,text='Seleccionar archivo…',command=pick).grid(row=len(specs),column=1,sticky='w',padx=12,pady=5)
        file_label=tk.Label(win,text='Ningún archivo seleccionado',bg=CREAM,fg=MUTED);file_label.grid(row=len(specs)+1,column=1,sticky='w',padx=12)
        def filter_cases(*_):
            selected=fields['client'].get();cid=selected.rsplit(' · ',1)[-1] if selected!='— Sin cliente —' else None
            opts=['— Sin expediente —']+[f"{c['case_code']} · {c['matter']} · {c['id']}" for c in cases if not cid or c['client_id']==cid]
            case_widget=win.grid_slaves(row=3,column=1)
            if case_widget and isinstance(case_widget[0],ttk.Combobox):case_widget[0]['values']=opts
            if fields['case'].get() not in opts:fields['case'].set(opts[0])
        fields['client'].trace_add('write',filter_cases)
        def save():
            if not chosen['path']:messagebox.showwarning('Falta archivo','Selecciona un archivo.',parent=win);return
            try:
                client_value=fields['client'].get();client_id=client_value.rsplit(' · ',1)[-1] if client_value!='— Sin cliente —' else None
                case_value=fields['case'].get();case_id=case_value.rsplit(' · ',1)[-1] if case_value!='— Sin expediente —' else None
                if case_id:
                    selected_case=next(c for c in cases if c['id']==case_id)
                    if client_id and selected_case['client_id']!=client_id:raise ValueError('El cliente no corresponde al expediente seleccionado.')
                    client_id=client_id or selected_case['client_id']
                self.docs.add_file(chosen['path'],fields['title'].get(),fields['category'].get(),case_id=case_id,client_id=client_id,description=fields['description'].get(),authority=fields['authority'].get(),responsible_attorney=fields['responsible'].get())
                win.destroy();self.show_module('Documentos')
            except Exception as e:messagebox.showerror('No se pudo guardar',str(e),parent=win)
        ttk.Button(win,text='Guardar documento',command=save).grid(row=len(specs)+2,column=1,sticky='e',padx=12,pady=12)
        win.columnconfigure(1,weight=1)
    def _selected_doc(self):
        sel=self.doc_tree.selection()
        if not sel: messagebox.showwarning('Seleccionar documento','Selecciona un documento de la tabla.'); return None
        return sel[0]
    def archive_document(self):
        doc=self._selected_doc()
        if not doc:return
        try:self.docs.archive_file(doc); self._refresh_documents()
        except Exception as e:messagebox.showerror('Error',str(e))
    def restore_document(self):
        doc=self._selected_doc()
        if not doc:return
        try:self.docs.restore_file(doc); self._refresh_documents()
        except Exception as e:messagebox.showerror('Error',str(e))
    def open_document(self):
        import os,sys,subprocess
        doc=self._selected_doc()
        if not doc:return
        try:
            path=self.docs.file_path(doc)
            if sys.platform=='darwin': subprocess.Popen(['open',str(path)])
            elif os.name=='nt': os.startfile(str(path))
            else: subprocess.Popen(['xdg-open',str(path)])
        except Exception as e:messagebox.showerror('No se pudo abrir',str(e))
    def writings_view(self):
        self.heading('Escritos y Plantillas','Redacción de escritos vinculados a clientes y expedientes, con historial de versiones. No es asesoría automática ni presenta documentos ante autoridades.')
        self.buttonbar(self.content,[('Nuevo escrito',self.writing_dialog),('Editar seleccionado',self.edit_writing),('Gestionar plantillas',self.template_manager),('Ver versiones',self.view_writing_versions),('Exportar HTML imprimible',self.export_writing)])
        self.writing_tree=self.tree(self.content,('title','type','status','client','case','version','updated'),('Título','Tipo','Estado','Cliente','Expediente','Versión','Última actualización'),[250,120,120,180,130,70,170]); self._refresh_writings()
    def template_manager(self):
        win=tk.Toplevel(self); win.title('Plantillas jurídicas'); win.geometry('880x560'); win.configure(bg=CREAM); win.transient(self)
        tk.Label(win,text='Plantillas de esta firma',bg=CREAM,fg=DARK,font=('Helvetica',16,'bold')).pack(anchor='w',padx=12,pady=10)
        tree=ttk.Treeview(win,columns=('title','type','updated'),show='headings');
        for col,label,width in [('title','Plantilla',350),('type','Tipo documental',180),('updated','Actualizada',180)]: tree.heading(col,text=label);tree.column(col,width=width)
        tree.pack(fill='both',expand=True,padx=12,pady=6)
        def refresh():
            tree.delete(*tree.get_children())
            for t in self.templates.list(): tree.insert('','end',iid=t['id'],values=(t['title'],t['document_type'],t['updated_at'][:16]))
        def edit(template=None):
            dlg=tk.Toplevel(win);dlg.title('Editar plantilla' if template else 'Nueva plantilla');dlg.geometry('760x570');dlg.configure(bg=CREAM);f={}
            for r,(label,key,default) in enumerate([('Título','title',template['title'] if template else ''),('Tipo documental','document_type',template['document_type'] if template else 'Escrito')]):
                tk.Label(dlg,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=10,pady=5);e=ttk.Entry(dlg,width=62);e.insert(0,default);e.grid(row=r,column=1,sticky='ew',padx=10,pady=5);f[key]=e
            tk.Label(dlg,text='Contenido base',bg=CREAM,fg=DARK).grid(row=2,column=0,sticky='nw',padx=10,pady=5);body=tk.Text(dlg,width=75,height=23,wrap='word');body.grid(row=2,column=1,sticky='nsew',padx=10,pady=5);body.insert('1.0',template['body'] if template else 'SEÑOR/A JUEZ/A DE [UNIDAD JUDICIAL]\n\n[Compareciente], dentro del proceso [NÚMERO DE PROCESO], comparezco y expongo:')
            dlg.rowconfigure(2,weight=1);dlg.columnconfigure(1,weight=1)
            def save():
                try:
                    if template:self.templates.update(template['id'],f['title'].get(),body.get('1.0','end').strip(),f['document_type'].get())
                    else:self.templates.create(f['title'].get(),body.get('1.0','end').strip(),f['document_type'].get())
                    dlg.destroy();refresh()
                except Exception as exc:messagebox.showerror('No se pudo guardar plantilla',str(exc),parent=dlg)
            ttk.Button(dlg,text='Guardar plantilla',command=save).grid(row=3,column=1,sticky='e',padx=10,pady=10)
        def edit_selected():
            sel=tree.selection()
            if not sel:messagebox.showinfo('Selecciona una plantilla','Selecciona una plantilla para editar.',parent=win);return
            edit(self.templates.get(sel[0]))
        def archive_selected():
            sel=tree.selection()
            if not sel:return
            if messagebox.askyesno('Archivar plantilla','La plantilla dejará de aparecer en la lista activa. ¿Continuar?',parent=win):
                try:self.templates.archive(sel[0]);refresh()
                except Exception as exc:messagebox.showerror('No se pudo archivar',str(exc),parent=win)
        actions=tk.Frame(win,bg=CREAM);actions.pack(fill='x',padx=12,pady=8)
        ttk.Button(actions,text='Nueva plantilla',command=lambda:edit()).pack(side='left',padx=3);ttk.Button(actions,text='Editar',command=edit_selected).pack(side='left',padx=3);ttk.Button(actions,text='Archivar',command=archive_selected).pack(side='left',padx=3);refresh()

    def ai_legal_view(self):
        self.heading('IA Jurídica y búsqueda','Consulta el contenido jurídico cargado localmente o abre búsquedas externas. La IA externa requiere configurar un proveedor; este panel no presenta como respuesta jurídica verificada contenido generado automáticamente.')
        top=tk.Frame(self.content,bg=CREAM);top.pack(fill='x',pady=(0,8));query=tk.StringVar()
        tk.Label(top,text='Artículo, frase o asunto:',bg=CREAM,fg=DARK).pack(side='left');entry=ttk.Entry(top,textvariable=query,width=52);entry.pack(side='left',padx=8);entry.bind('<Return>',lambda e:local_search())
        cols=('source','article','heading','status','excerpt');tree=self.tree(self.content,cols,('Fuente','Artículo','Título','Verificación','Fragmento'),[220,100,190,180,420])
        def local_search():
            tree.delete(*tree.get_children());q=query.get().strip()
            if not q:return
            try:rows=self.svc.search_legal_articles(q,include_unverified=True)
            except Exception as exc:messagebox.showerror('Error de búsqueda',str(exc),parent=self);return
            for r in rows:
                body=' '.join((r.get('body') or '').split());idx=body.casefold().find(q.casefold());snippet=('…'+body[max(0,idx-70):idx+len(q)+130]+'…') if idx>=0 else body[:210]
                tree.insert('','end',iid=r['id'],values=(r.get('source_title',''),r.get('article_number',''),r.get('heading',''),r.get('effective_status',''),snippet))
            if not rows:messagebox.showinfo('Sin coincidencias','No hay coincidencias en la biblioteca local. Puedes buscar en Internet o cargar la fuente oficial.',parent=self)
        def open_web(kind):
            q=query.get().strip()
            if not q:messagebox.showinfo('Escribe una consulta','Introduce una frase o asunto para buscar.',parent=self);return
            import urllib.parse
            if kind=='internet':url='https://www.google.com/search?q='+urllib.parse.quote(q+' Ecuador derecho normativa oficial')
            elif kind=='official':url='https://www.google.com/search?q='+urllib.parse.quote(q+' site:asambleanacional.gob.ec OR site:funcionjudicial.gob.ec OR site:registroficial.gob.ec')
            else:
                messagebox.showinfo('IA jurídica no vinculada','Para habilitar respuestas de IA debes vincular un proveedor en Integraciones. No se enviará información del cliente sin una configuración y autorización explícitas.',parent=self);self.show_module('Integraciones');return
            webbrowser.open(url)
        actions=tk.Frame(self.content,bg=CREAM);actions.pack(fill='x',pady=8)
        ttk.Button(actions,text='Buscar en biblioteca local',command=local_search).pack(side='left',padx=3);ttk.Button(actions,text='Buscar en Internet',command=lambda:open_web('internet')).pack(side='left',padx=3);ttk.Button(actions,text='Verificar en fuentes oficiales',command=lambda:open_web('official')).pack(side='left',padx=3);ttk.Button(actions,text='Consultar IA Jurídica',command=lambda:open_web('ai')).pack(side='left',padx=3)
        tk.Label(self.content,text='Aviso: la búsqueda web abre el navegador. La biblioteca local solo incluye fuentes que la firma haya cargado; la vigencia y aplicabilidad deben verificarse con fuentes oficiales.',bg=WHITE,fg=BURGUNDY,wraplength=1000,justify='left',padx=10,pady=10).pack(fill='x',pady=8)

    def _refresh_writings(self):
        if not hasattr(self,'writing_tree') or not self.writing_tree.winfo_exists():return
        self.writing_tree.delete(*self.writing_tree.get_children())
        for w in self.docs.list_writings():self.writing_tree.insert('','end',iid=w['id'],values=(w['title'],w['document_type'],w['status'],w.get('client_name') or '—',w.get('case_code') or '—',w['version'],w['updated_at'][:16]))
    def writing_dialog(self, writing=None):
        win=tk.Toplevel(self); win.title('Editar escrito' if writing else 'Nuevo escrito'); win.geometry('1050x790'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        vals=writing or {}; fields={}; saved_clients=self.svc.list_clients(); saved_cases=self.svc.list_cases(); templates=self.templates.list()
        specs=[('Título','title'),('Tipo documental','document_type'),('Estado','status'),('Cliente (opcional)','client_name'),('Expediente (opcional)','case_code'),('Autoridad / unidad judicial','authority'),('Abogado responsable','responsible_attorney')]
        for r,(label,key) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=10,pady=4)
            if key=='status':v=tk.StringVar(value=vals.get(key,'Borrador'));w=ttk.Combobox(win,textvariable=v,values=('Borrador','En revisión','Aprobado','Presentado'),state='readonly',width=48)
            elif key=='document_type':v=tk.StringVar(value=vals.get(key,'Escrito'));w=ttk.Combobox(win,textvariable=v,values=sorted(set(['Escrito','Demanda','Contestación','Recurso','Solicitud','Contrato','Informe','Oficio']+[t['document_type'] for t in templates])),width=48)
            elif key=='client_name':v=tk.StringVar(value=vals.get(key,''));w=ttk.Combobox(win,textvariable=v,values=['']+[c['full_name'] for c in saved_clients],state='readonly',width=48)
            elif key=='case_code':v=tk.StringVar(value=vals.get(key,''));w=ttk.Combobox(win,textvariable=v,values=['']+[c['case_code'] for c in saved_cases],state='readonly',width=48)
            else:v=tk.StringVar(value=vals.get(key,'') or '');w=ttk.Entry(win,textvariable=v,width=51)
            w.grid(row=r,column=1,sticky='ew',padx=10,pady=4);fields[key]=v
        row=len(specs)
        tk.Label(win,text='Plantilla base',bg=CREAM,fg=DARK).grid(row=row,column=0,sticky='w',padx=10,pady=4)
        template_names=['— Sin plantilla —']+[t['title'] for t in templates];template_var=tk.StringVar(value='— Sin plantilla —');template_combo=ttk.Combobox(win,textvariable=template_var,values=template_names,state='readonly',width=48);template_combo.grid(row=row,column=1,sticky='w',padx=10,pady=4)
        toolbar=tk.Frame(win,bg=BEIGE);toolbar.grid(row=row+1,column=0,columnspan=2,sticky='ew',padx=10,pady=(8,0))
        tk.Label(toolbar,text='Fuente',bg=BEIGE,fg=DARK).pack(side='left',padx=(6,2));font_var=tk.StringVar(value='Times New Roman');fontbox=ttk.Combobox(toolbar,textvariable=font_var,values=('Times New Roman','Arial','Helvetica','Georgia','Courier New'),width=17,state='readonly');fontbox.pack(side='left',padx=2)
        tk.Label(toolbar,text='Tamaño',bg=BEIGE,fg=DARK).pack(side='left',padx=(6,2));size_var=tk.StringVar(value='12');sizebox=ttk.Combobox(toolbar,textvariable=size_var,values=('9','10','11','12','13','14','16','18','20','24'),width=4,state='readonly');sizebox.pack(side='left',padx=2)
        body=tk.Text(win,width=100,height=25,wrap='word',undo=True);body.grid(row=row+2,column=0,columnspan=2,sticky='nsew',padx=10,pady=5)
        body.insert('1.0',vals.get('body',''))
        def apply_tag(tag,config):
            try:
                start_i,end_i=body.index('sel.first'),body.index('sel.last')
            except tk.TclError:return
            body.tag_configure(tag,**config);body.tag_add(tag,start_i,end_i)
        def toggle_style(tag,config):apply_tag(tag,config)
        ttk.Button(toolbar,text='B',command=lambda:toggle_style('bold',{'font':('Helvetica',12,'bold')})).pack(side='left',padx=2)
        ttk.Button(toolbar,text='I',command=lambda:toggle_style('italic',{'font':('Helvetica',12,'italic')})).pack(side='left',padx=2)
        ttk.Button(toolbar,text='U',command=lambda:toggle_style('underline',{'underline':True})).pack(side='left',padx=2)
        def apply_font(*_):
            try:a,b=body.index('sel.first'),body.index('sel.last')
            except tk.TclError:return
            tag='font_'+str(len(body.tag_names()))+'_'+font_var.get().replace(' ','_')+'_'+size_var.get();body.tag_configure(tag,font=(font_var.get(),int(size_var.get())));body.tag_add(tag,a,b)
        ttk.Button(toolbar,text='Aplicar fuente/tamaño',command=apply_font).pack(side='left',padx=4)
        ttk.Button(toolbar,text='Justificar',command=lambda:apply_tag('justify',{'justify':'left'})).pack(side='left',padx=2)
        def load_template(*_):
            title=template_var.get()
            if title=='— Sin plantilla —':return
            temp=next((t for t in templates if t['title']==title),None)
            if temp and (not body.get('1.0','end').strip() or messagebox.askyesno('Usar plantilla','¿Reemplazar el contenido actual por la plantilla seleccionada?',parent=win)):
                body.delete('1.0','end');body.insert('1.0',temp['body']);fields['document_type'].set(temp['document_type'])
        template_combo.bind('<<ComboboxSelected>>',load_template)
        def filter_cases(*_):
            cname=fields['client_name'].get().strip();client=next((c for c in saved_clients if c['full_name'].casefold()==cname.casefold()),None)
            codes=[c['case_code'] for c in saved_cases if not client or c['client_id']==client['id']]
            case_widget=win.grid_slaves(row=4,column=1)
            if case_widget and isinstance(case_widget[0],ttk.Combobox):case_widget[0]['values']=['']+codes
        fields['client_name'].trace_add('write',filter_cases)
        def save():
            try:
                client_id=None;case_id=None
                if fields['client_name'].get().strip():
                    matches=[c for c in saved_clients if c['full_name'].casefold()==fields['client_name'].get().strip().casefold()]
                    if len(matches)!=1:raise ValueError('Selecciona un cliente registrado válido.')
                    client_id=matches[0]['id']
                if fields['case_code'].get().strip():
                    matches=[c for c in saved_cases if c['case_code']==fields['case_code'].get().strip()]
                    if len(matches)!=1:raise ValueError('Selecciona un expediente registrado válido.')
                    case_id=matches[0]['id']
                    if client_id and matches[0]['client_id']!=client_id:raise ValueError('El cliente no corresponde al expediente seleccionado.')
                    client_id=client_id or matches[0]['client_id']
                plain=body.get('1.0','end').strip()
                if not plain:raise ValueError('El contenido del escrito no puede estar vacío.')
                import html
                # Preserve basic inline formatting for HTML export/printing; plain text remains searchable.
                chunks=[]; idx='1.0'; end=body.index('end-1c')
                while body.compare(idx,'<',end):
                    ch=body.get(idx,idx+'+1c');tags=body.tag_names(idx);styles=[]
                    if 'bold' in tags:styles.append('font-weight:bold')
                    if 'italic' in tags:styles.append('font-style:italic')
                    if 'underline' in tags:styles.append('text-decoration:underline')
                    for tag in tags:
                        if tag.startswith('font_'):
                            bits=tag.split('_');
                            if len(bits)>=3:
                                try:styles.extend([f'font-family:{bits[-2].replace("_"," ")}',f'font-size:{int(bits[-1])}pt'])
                                except Exception:pass
                    esc=html.escape(ch).replace('\n','<br>')
                    chunks.append(f'<span style="{";".join(styles)}">{esc}</span>' if styles else esc)
                    idx=body.index(idx+'+1c')
                body_html='<html><head><meta charset="utf-8"><style>body{font-family:Times New Roman;font-size:12pt;margin:2.5cm;line-height:1.5}</style></head><body>'+''.join(chunks)+'</body></html>'
                common=dict(case_id=case_id,client_id=client_id,body_html=body_html,authority=fields['authority'].get(),responsible_attorney=fields['responsible_attorney'].get())
                if writing:self.docs.update_writing(writing['id'],fields['title'].get(),plain,fields['status'].get(),**common)
                else:self.docs.create_writing(fields['title'].get(),plain,document_type=fields['document_type'].get(),status=fields['status'].get(),**common)
                win.destroy();self.show_module('Escritos')
            except Exception as exc:messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        actions=tk.Frame(win,bg=CREAM);actions.grid(row=row+3,column=0,columnspan=2,sticky='e',padx=10,pady=8)
        ttk.Button(actions,text='Guardar nueva versión' if writing else 'Guardar escrito',command=save).pack(side='left',padx=4)
        ttk.Button(actions,text='Guardar como plantilla…',command=lambda:self._save_current_as_template(fields['title'].get(),body.get('1.0','end').strip(),fields['document_type'].get(),win)).pack(side='left',padx=4)
        win.rowconfigure(row+2,weight=1);win.columnconfigure(1,weight=1)

    def _save_current_as_template(self,title,body,document_type,parent):
        from tkinter import simpledialog
        name=simpledialog.askstring('Guardar plantilla','Nombre de la plantilla:',initialvalue=title,parent=parent)
        if not name:return
        try:self.templates.create(name,body,document_type);messagebox.showinfo('Plantilla guardada','La plantilla ya está disponible para nuevos escritos.',parent=parent)
        except Exception as exc:messagebox.showerror('No se pudo guardar plantilla',str(exc),parent=parent)

    def _selected_writing(self):
        sel=self.writing_tree.selection()
        if not sel:messagebox.showwarning('Seleccionar escrito','Selecciona un escrito.');return None
        return sel[0]
    def edit_writing(self):
        wid=self._selected_writing()
        if wid:
            try:self.writing_dialog(self.docs.get_writing(wid))
            except Exception as e:messagebox.showerror('Error',str(e))
    def view_writing_versions(self):
        wid=self._selected_writing()
        if not wid:return
        versions=self.docs.versions(wid);win=tk.Toplevel(self);win.title('Historial de versiones');win.geometry('650x350');t=ttk.Treeview(win,columns=('version','title','date'),show='headings');
        for col,label in [('version','Versión'),('title','Título'),('date','Fecha')]:t.heading(col,text=label)
        t.pack(fill='both',expand=True)
        for v in versions:t.insert('','end',values=(v['version'],v['title'],v['created_at']))
    def export_writing(self):
        wid=self._selected_writing()
        if not wid:return
        try:
            import html
            w=self.docs.get_writing(wid)
            path=filedialog.asksaveasfilename(parent=self,defaultextension='.html',filetypes=[('Documento HTML imprimible','*.html'),('Texto plano','*.txt')],initialfile=w['title']+'.html')
            if not path:return
            if Path(path).suffix.lower()=='.txt':Path(path).write_text(w['title']+'\n\n'+w['body'],encoding='utf-8')
            else:
                body_html=w.get('body_html') or '<html><head><meta charset="utf-8"></head><body><pre>'+html.escape(w['body'])+'</pre></body></html>'
                Path(path).write_text(body_html,encoding='utf-8')
            messagebox.showinfo('Exportado','Documento exportado. Abre el HTML en el navegador para imprimir o guardar como PDF.',parent=self)
        except Exception as e:messagebox.showerror('Error',str(e))

    def reports_view(self):
        self.heading('Reportes e indicadores','Informes construidos desde los registros reales de esta firma. Los filtros de fecha se aplican según el tipo de reporte; los fondos de terceros se muestran separados de la contabilidad propia.')
        controls=tk.Frame(self.content,bg=CREAM); controls.pack(fill='x',pady=(0,8))
        tk.Label(controls,text='Reporte',bg=CREAM,fg=TEXT).grid(row=0,column=0,sticky='w',padx=(0,5))
        report_var=tk.StringVar(value='Expedientes')
        report_box=ttk.Combobox(controls,textvariable=report_var,values=list(REPORTS),state='readonly',width=25); report_box.grid(row=0,column=1,padx=(0,12))
        tk.Label(controls,text='Desde (AAAA-MM-DD)',bg=CREAM,fg=TEXT).grid(row=0,column=2,sticky='w',padx=(0,5))
        start_var=tk.StringVar(); start_frame=tk.Frame(controls,bg=CREAM);start_frame.grid(row=0,column=3,padx=(0,12));start_entry=ttk.Entry(start_frame,textvariable=start_var,width=14);start_entry.pack(side='left');ttk.Button(start_frame,text='▦',width=2,command=lambda:self._calendar_picker(start_entry)).pack(side='left')
        tk.Label(controls,text='Hasta (AAAA-MM-DD)',bg=CREAM,fg=TEXT).grid(row=0,column=4,sticky='w',padx=(0,5))
        end_var=tk.StringVar(); end_frame=tk.Frame(controls,bg=CREAM);end_frame.grid(row=0,column=5,padx=(0,12));end_entry=ttk.Entry(end_frame,textvariable=end_var,width=14);end_entry.pack(side='left');ttk.Button(end_frame,text='▦',width=2,command=lambda:self._calendar_picker(end_entry)).pack(side='left')
        summary=tk.Label(self.content,text='',bg=CREAM,fg=DARK,font=('Helvetica',10,'bold')); summary.pack(anchor='w',pady=(0,6))
        table_holder=tk.Frame(self.content,bg=CREAM); table_holder.pack(fill='both',expand=True)
        state={'tree':None,'headers':[],'rows':[]}
        def refresh():
            if report_var.get() in ('Honorarios','Fondos de terceros','Contabilidad') and not self._has_permission('finance.summary'):
                for child in table_holder.winfo_children(): child.destroy()
                summary.configure(text='Acceso restringido: este reporte contiene importes o saldos globales y está reservado al rol Administrador.')
                return
            try:
                headers,rows=self.reports.build(report_var.get(),start_var.get().strip() or None,end_var.get().strip() or None)
            except Exception as exc:
                messagebox.showerror('No se pudo generar el reporte',str(exc),parent=self); return
            for child in table_holder.winfo_children(): child.destroy()
            cols=[f'c{i}' for i in range(len(headers))]
            tree=ttk.Treeview(table_holder,columns=cols,show='headings')
            for col,title in zip(cols,headers): tree.heading(col,text=title); tree.column(col,width=max(110,min(220,len(title)*10+30)),anchor='w')
            ys=ttk.Scrollbar(table_holder,orient='vertical',command=tree.yview); xs=ttk.Scrollbar(table_holder,orient='horizontal',command=tree.xview); tree.configure(yscrollcommand=ys.set,xscrollcommand=xs.set)
            tree.grid(row=0,column=0,sticky='nsew'); ys.grid(row=0,column=1,sticky='ns'); xs.grid(row=1,column=0,sticky='ew'); table_holder.rowconfigure(0,weight=1); table_holder.columnconfigure(0,weight=1)
            for row in rows: tree.insert('', 'end', values=[('' if x is None else str(x)) for x in row])
            state.update(tree=tree,headers=headers,rows=rows)
            summary.configure(text=f'{report_var.get()}: {len(rows)} registro(s) · Fuente: base local de esta firma')
        def export(kind):
            if report_var.get() in ('Honorarios','Fondos de terceros','Contabilidad') and not self._has_permission('finance.summary'):
                messagebox.showwarning('Reporte restringido','Este reporte contiene importes o saldos globales y está reservado al rol Administrador.',parent=self); return
            ext={'CSV':'.csv','Excel':'.xlsx','PDF':'.pdf'}[kind]
            path=filedialog.asksaveasfilename(parent=self,title='Guardar reporte '+kind,defaultextension=ext,filetypes=[(kind+' (*'+ext+')','*'+ext)])
            if not path: return
            try:
                fn={'CSV':self.reports.export_csv,'Excel':self.reports.export_xlsx,'PDF':self.reports.export_pdf}[kind]
                count=fn(report_var.get(),path,start_var.get().strip() or None,end_var.get().strip() or None)
                messagebox.showinfo('Reporte exportado',f'Se exportaron {count} registro(s).',parent=self)
            except Exception as exc: messagebox.showerror('Error al exportar',str(exc),parent=self)
        self.buttonbar(self.content,[('Generar / actualizar',refresh),('Exportar CSV',lambda:export('CSV')),('Exportar Excel',lambda:export('Excel')),('Exportar PDF',lambda:export('PDF'))])
        report_box.bind('<<ComboboxSelected>>',lambda _e:refresh())
        refresh()

    def invoices_view(self):
        self.heading('Facturación electrónica','Gestión de borradores y estados de comprobantes. Crear un registro aquí NO significa que el SRI lo haya autorizado; la autorización solo se reflejará con datos verificables de un proveedor conectado.')
        self.buttonbar(self.content,[('Nuevo borrador',self.invoice_dialog),('Marcar pendiente de envío',lambda:self.invoice_transition('Pendiente de envío')),('Registrar envío a proveedor',lambda:self.invoice_transition('Enviado al proveedor')),('Registrar respuesta autorizada',lambda:self.invoice_transition('Autorizada')),('Registrar rechazo',lambda:self.invoice_transition('Rechazada')),('Actualizar',self.invoices_view)])
        self.invoice_tree=self.tree(self.content,('date','client','description','subtotal','tax','total','status','authorization'),('Fecha','Cliente','Concepto','Subtotal USD','Impuesto USD','Total USD','Estado','N.º autorización'),[110,180,220,105,105,105,160,190])
        for inv in self.billing.list_invoices():
            self.invoice_tree.insert('','end',iid=inv['id'],values=(inv['issue_date'],inv['client_name'],inv['description'],f"{inv['subtotal_cents']/100:.2f}",f"{inv['tax_cents']/100:.2f}",f"{inv['total_cents']/100:.2f}",inv['status'],inv['authorization_number'] or '—'))
        note=tk.Label(self.content,text='Aviso: no hay conexión real con el SRI en este prototipo. No ingreses credenciales ni certificados de firma electrónica aquí.',bg=CREAM,fg=BURGUNDY,wraplength=1000,justify='left',font=('Helvetica',10,'bold')); note.pack(anchor='w',pady=8)

    def _selected_invoice(self):
        sel=self.invoice_tree.selection()
        if not sel: messagebox.showwarning('Seleccionar factura','Selecciona un registro de la tabla.'); return None
        return sel[0]

    def invoice_dialog(self):
        clients=self.svc.list_clients()
        if not clients: messagebox.showwarning('Falta cliente','Primero registra un cliente.'); return
        win=tk.Toplevel(self); win.title('Nuevo borrador de factura'); win.configure(bg=CREAM); win.transient(self); win.grab_set(); fields={}
        tk.Label(win,text='Cliente',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=12,pady=6)
        options={f"{c['full_name']} · {c['id'][:8]}":c['id'] for c in clients}; client=ttk.Combobox(win,values=list(options),state='readonly',width=38); client.current(0); client.grid(row=0,column=1,padx=12,pady=6)
        specs=[('Fecha (AAAA-MM-DD)','issue_date',datetime.now().date().isoformat()),('Concepto / descripción','description','Honorarios profesionales'),('Subtotal USD','subtotal','100.00'),('Impuesto (%)','tax_rate','0'),('Identificación cliente (opcional)','identification',''),('Correo cliente (opcional)','email',''),('Notas internas','notes','')]
        for r,(label,key,default) in enumerate(specs,1):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=5)
            if key=='issue_date': frame,e=self._date_entry(win,default,width=34);frame.grid(row=r,column=1,padx=12,pady=5,sticky='w')
            else:e=tk.Entry(win,width=41);e.insert(0,default);e.grid(row=r,column=1,padx=12,pady=5)
            fields[key]=e
        tk.Label(win,text='Se guardará como BORRADOR, no como factura autorizada.',bg=CREAM,fg=BURGUNDY,wraplength=420).grid(row=8,column=0,columnspan=2,padx=12,pady=8)
        def save():
            try:
                iid=self.billing.create_draft(options[client.get()],fields['description'].get(),fields['subtotal'].get(),issue_date=fields['issue_date'].get(),customer_identification=fields['identification'].get(),customer_email=fields['email'].get(),tax_rate_percent=fields['tax_rate'].get(),notes=fields['notes'].get())
                win.destroy(); self.show_module('Facturación Electrónica'); messagebox.showinfo('Borrador guardado','Se guardó el borrador local. No se transmitió al SRI.',parent=self)
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar borrador',command=save).grid(row=9,column=1,sticky='e',padx=12,pady=12)

    def invoice_transition(self,new_status):
        iid=self._selected_invoice()
        if not iid:return
        try:
            if new_status=='Autorizada':
                win=tk.Toplevel(self); win.title('Datos verificables de autorización'); win.configure(bg=CREAM); fields={}
                tk.Label(win,text='Usa solo datos reales devueltos por un proveedor; esta pantalla no consulta al SRI.',bg=CREAM,fg=BURGUNDY,wraplength=450).grid(row=0,column=0,columnspan=2,padx=12,pady=8)
                for r,(label,key) in enumerate([('Proveedor','provider'),('Referencia verificable','reference'),('Número de autorización','authorization'),('Fecha/hora autorización','authorized_at'),('Ruta XML (opcional)','xml'),('Ruta comprobante (opcional)','receipt')],1):
                    tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=5); e=tk.Entry(win,width=38); e.grid(row=r,column=1,padx=12,pady=5); fields[key]=e
                def save_auth():
                    try:
                        self.billing.transition(iid,new_status,provider_name=fields['provider'].get(),provider_reference=fields['reference'].get(),authorization_number=fields['authorization'].get(),authorized_at=fields['authorized_at'].get(),xml_path=fields['xml'].get(),receipt_path=fields['receipt'].get(),note='Datos de autorización ingresados por usuario; requieren verificación externa.')
                        win.destroy(); self.show_module('Facturación Electrónica')
                    except Exception as exc: messagebox.showerror('No se pudo actualizar',str(exc),parent=win)
                ttk.Button(win,text='Guardar estado',command=save_auth).grid(row=7,column=1,sticky='e',padx=12,pady=12); return
            self.billing.transition(iid,new_status,note='Cambio de estado registrado localmente; no implica transmisión real al SRI.')
            self.show_module('Facturación Electrónica')
        except Exception as exc: messagebox.showerror('No se pudo actualizar',str(exc),parent=self)

    def signatures_view(self):
        self.heading('Firma Electrónica','Control de solicitudes de firma vinculadas a escritos. ALTIOR no firma por sí mismo ni almacena certificados o claves privadas; la firma debe realizarse con un proveedor o mecanismo válido.')
        self.buttonbar(self.content,[('Nueva solicitud desde escrito seleccionado',self.create_signature_request),('Marcar pendiente de proveedor',lambda:self.transition_signature('Pendiente de proveedor')),('Registrar firma verificada',self.verify_signature_request),('Actualizar',self.refresh_signatures)])
        self.signature_tree=self.tree(self.content,('title','signer','provider','status','ref','created'),('Documento','Firmante','Proveedor','Estado','Referencia','Creada'),[230,170,160,160,180,170])
        self.refresh_signatures()
        note=tk.Label(self.content,text='Para marcar una firma como verificada se requiere referencia del proveedor y el archivo firmado recibido. Esta acción registra evidencia y huella SHA-256, pero no sustituye la validación criptográfica independiente del certificado y la firma.',bg=CREAM,fg=BURGUNDY,wraplength=950,justify='left')
        note.pack(anchor='w',pady=8)
    def refresh_signatures(self):
        if not hasattr(self,'signature_tree') or not self.signature_tree.winfo_exists(): return
        self.signature_tree.delete(*self.signature_tree.get_children())
        for row in self.signatures.list_requests():
            self.signature_tree.insert('','end',iid=row['id'],values=(row['title'],row['signer_name'],row['provider_name'] or '—',row['status'],row['provider_reference'] or '—',row['created_at'][:16]))
    def create_signature_request(self):
        from tkinter import simpledialog
        if not hasattr(self,'writing_tree') or not self.writing_tree.winfo_exists():
            messagebox.showinfo('Seleccionar escrito','Abre primero Escritos, selecciona un escrito y vuelve a Firma Electrónica.')
            self.show_module('Escritos'); return
        wid=self._selected_writing()
        if not wid:return
        try: writing=self.docs.get_writing(wid)
        except Exception as exc: messagebox.showerror('Error',str(exc));return
        signer=simpledialog.askstring('Firmante','Nombre de la persona que debe firmar:',parent=self)
        if not signer:return
        email=simpledialog.askstring('Correo','Correo del firmante (opcional):',parent=self) or ''
        provider=simpledialog.askstring('Proveedor','Proveedor o mecanismo previsto (opcional):',parent=self) or ''
        try:
            self.signatures.create_request('writing',wid,signer,email,provider)
            self.show_module('Firma Electrónica')
        except Exception as exc:messagebox.showerror('No se pudo crear la solicitud',str(exc))
    def _selected_signature(self):
        sel=self.signature_tree.selection()
        if not sel:messagebox.showwarning('Seleccionar solicitud','Selecciona una solicitud de firma.');return None
        return sel[0]
    def transition_signature(self,status):
        rid=self._selected_signature()
        if not rid:return
        try:self.signatures.transition(rid,status);self.refresh_signatures()
        except Exception as exc:messagebox.showerror('No se pudo actualizar',str(exc))
    def verify_signature_request(self):
        from tkinter import simpledialog, filedialog
        rid=self._selected_signature()
        if not rid:return
        ref=simpledialog.askstring('Referencia verificable','Referencia de la operación en el proveedor:',parent=self)
        if not ref:return
        path=filedialog.askopenfilename(parent=self,title='Selecciona el archivo firmado recibido')
        if not path:return
        evidence=filedialog.askopenfilename(parent=self,title='Selecciona evidencia del proveedor (opcional)') or ''
        try:
            self.signatures.transition(rid,'Firmado verificado',provider_reference=ref,signed_file_path=path,evidence_path=evidence,note='Archivo recibido y huella SHA-256 calculada; verificar validez criptográfica del documento por el mecanismo competente.')
            messagebox.showinfo('Registro guardado','Se guardó el archivo, la referencia y la huella del archivo recibido. Esto no certifica por sí solo la validez jurídica de la firma.')
            self.refresh_signatures()
        except Exception as exc:messagebox.showerror('No se pudo verificar',str(exc))


    def email_view(self):
        self.heading('Correo electrónico','Bandeja local y borradores vinculables con clientes y expedientes. El prototipo permite preparar y encolar mensajes; la sincronización IMAP/OAuth y la conexión administrada con Gmail/Outlook requieren configuración adicional.')
        bar=tk.Frame(self.content,bg=CREAM);bar.pack(fill='x',pady=(0,8))
        ttk.Button(bar,text='Vincular correo',command=self.email_link_wizard).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Nuevo correo',command=self.email_compose).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Poner en cola',command=self.email_queue_selected).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Enviar por SMTP…',command=self.email_send_selected).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Archivar',command=self.email_archive_selected).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Actualizar',command=self.refresh_emails).pack(side='left',padx=(0,6))
        tk.Label(bar,text='Buscar:',bg=CREAM,fg=DARK).pack(side='left',padx=(12,4))
        self.email_search=tk.StringVar(); ent=ttk.Entry(bar,textvariable=self.email_search,width=24);ent.pack(side='left');ent.bind('<Return>',lambda e:self.refresh_emails())
        self.email_tree=self.tree(self.content,('direction','subject','sender','recipients','status','client','case','date'),('Tipo','Asunto','Remitente','Destinatario','Estado','Cliente','Expediente','Fecha'),[90,230,190,200,120,180,130,160])
        self.refresh_emails()
        note=tk.Label(self.content,text='No se almacenan contraseñas. Para enviar se exige conexión TLS y credenciales introducidas para esa operación; no se ha configurado todavía sincronización automática de bandeja.',bg=CREAM,fg=MUTED,justify='left',wraplength=1000)
        note.pack(anchor='w',pady=8)
    def email_link_wizard(self):
        """Asistente local de configuración SMTP. No afirma sincronización de bandeja OAuth/IMAP."""
        from tkinter import simpledialog
        win=tk.Toplevel(self); win.title('Vincular correo'); win.geometry('690x510'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        tk.Label(win,text='Vincular una cuenta de correo',font=('Helvetica',16,'bold'),bg=CREAM,fg=DARK).pack(anchor='w',padx=18,pady=(16,6))
        tk.Label(win,text='Configura el envío seguro de correo. Este asistente comprueba SMTP; la sincronización automática de bandeja y OAuth requiere una integración adicional.',wraplength=640,justify='left',bg=CREAM,fg=TEXT).pack(anchor='w',padx=18,pady=5)
        provider=tk.StringVar(value='Gmail / Google Workspace')
        row=tk.Frame(win,bg=CREAM);row.pack(fill='x',padx=18,pady=8)
        tk.Label(row,text='Proveedor',bg=CREAM,fg=DARK).pack(side='left')
        cb=ttk.Combobox(row,textvariable=provider,state='readonly',values=['Gmail / Google Workspace','Outlook / Microsoft 365','Servidor SMTP personalizado'],width=34);cb.pack(side='left',padx=12)
        host=tk.StringVar(value='smtp.gmail.com');port=tk.StringVar(value='587')
        fields=tk.Frame(win,bg=CREAM);fields.pack(fill='x',padx=18,pady=5)
        tk.Label(fields,text='Servidor SMTP',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',pady=5)
        ttk.Entry(fields,textvariable=host,width=42).grid(row=0,column=1,sticky='ew',pady=5)
        tk.Label(fields,text='Puerto STARTTLS',bg=CREAM,fg=DARK).grid(row=1,column=0,sticky='w',pady=5)
        ttk.Entry(fields,textvariable=port,width=12).grid(row=1,column=1,sticky='w',pady=5)
        fields.columnconfigure(1,weight=1)
        def provider_changed(*_):
            if provider.get()=='Gmail / Google Workspace': host.set('smtp.gmail.com');port.set('587')
            elif provider.get()=='Outlook / Microsoft 365': host.set('smtp.office365.com');port.set('587')
            else: host.set('');port.set('587')
        cb.bind('<<ComboboxSelected>>',provider_changed)
        def open_provider():
            url='https://support.google.com/mail/answer/7126229' if provider.get().startswith('Gmail') else ('https://support.microsoft.com/account-billing' if provider.get().startswith('Outlook') else 'https://www.rfc-editor.org/rfc/rfc3207')
            webbrowser.open(url)
        ttk.Button(win,text='Abrir instrucciones oficiales del proveedor',command=open_provider).pack(anchor='w',padx=18,pady=8)
        tk.Label(win,text='Por seguridad, la contraseña/contraseña de aplicación se solicita solo para la prueba y no se guarda. No introduzcas aquí la contraseña habitual de tu cuenta si el proveedor exige OAuth o una contraseña de aplicación.',wraplength=640,justify='left',bg=CREAM,fg=MUTED).pack(anchor='w',padx=18,pady=8)
        def test_connection():
            username=simpledialog.askstring('Probar conexión SMTP','Correo/usuario:',parent=win)
            if not username:return
            password=simpledialog.askstring('Probar conexión SMTP','Contraseña de aplicación o credencial SMTP autorizada:',show='*',parent=win)
            if password is None:return
            try:
                import smtplib, ssl
                h=host.get().strip();pnum=int(port.get().strip())
                if not h or not 1<=pnum<=65535: raise ValueError('Servidor o puerto no válido.')
                with smtplib.SMTP(h,pnum,timeout=12) as server:
                    server.ehlo();server.starttls(context=ssl.create_default_context());server.ehlo();server.login(username,password)
                messagebox.showinfo('Conexión comprobada','La autenticación SMTP se completó. ALTIOR no guardó las credenciales. Esto verifica envío SMTP, no sincronización de la bandeja de entrada.',parent=win)
            except Exception as exc: messagebox.showerror('No se pudo conectar',f'No se pudo verificar SMTP. Revisa servidor, puerto, permisos y credenciales.\n\nDetalle: {exc}',parent=win)
        ttk.Button(win,text='Probar conexión SMTP',command=test_connection).pack(anchor='w',padx=18,pady=5)
        ttk.Button(win,text='Cerrar',command=win.destroy).pack(anchor='e',padx=18,pady=12)

    def refresh_emails(self):
        if not hasattr(self,'email_tree') or not self.email_tree.winfo_exists():return
        self.email_tree.delete(*self.email_tree.get_children())
        for row in self.email.list_messages(search=self.email_search.get() if hasattr(self,'email_search') else ''):
            dateval=(row.get('received_at') or row.get('sent_at') or row.get('created_at') or '')[:16]
            self.email_tree.insert('','end',iid=row['id'],values=(row['direction'],row['subject'],row['sender'],row['recipients'],row['status'],row.get('client_name') or '—',row.get('case_code') or '—',dateval))
    def email_compose(self):
        win=tk.Toplevel(self);win.title('Nuevo correo');win.geometry('760x620');win.configure(bg=CREAM);win.transient(self);win.grab_set()
        fields={}; saved_clients=self.svc.list_clients(); saved_cases=self.svc.list_cases()
        for r,(label,key) in enumerate([('Para (correo electrónico)','recipients'),('CC (opcional)','cc'),('Asunto','subject'),('Cliente (opcional)','client'),('Expediente (opcional)','case')]):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=r,column=0,sticky='w',padx=12,pady=5)
            if key=='client': e=ttk.Combobox(win,values=['']+[c['full_name'] for c in saved_clients],width=56)
            elif key=='case': e=ttk.Combobox(win,values=['']+[c['case_code'] for c in saved_cases],width=56)
            else: e=ttk.Entry(win,width=58)
            e.grid(row=r,column=1,sticky='ew',padx=12,pady=5);fields[key]=e
        def filter_email_cases(*_):
            cname=fields['client'].get().strip(); client=next((c for c in saved_clients if c['full_name'].casefold()==cname.casefold()),None)
            fields['case']['values']=['']+[c['case_code'] for c in saved_cases if not client or c['client_id']==client['id']]
        fields['client'].bind('<<ComboboxSelected>>',filter_email_cases)
        tk.Label(win,text='Mensaje',bg=CREAM,fg=DARK).grid(row=5,column=0,sticky='nw',padx=12,pady=5)
        body=tk.Text(win,width=70,height=18,wrap='word');body.grid(row=5,column=1,sticky='nsew',padx=12,pady=5)
        win.columnconfigure(1,weight=1);win.rowconfigure(5,weight=1)
        def save():
            try:
                client_id=None;case_id=None
                cname=fields['client'].get().strip();ccode=fields['case'].get().strip()
                if cname:
                    found=[c for c in self.svc.list_clients() if c['full_name'].casefold()==cname.casefold()]
                    if len(found)!=1:raise ValueError('No se encontró un único cliente con ese nombre.')
                    client_id=found[0]['id']
                if ccode:
                    found=[c for c in self.svc.list_cases(search=ccode) if c['case_code'].casefold()==ccode.casefold()]
                    if len(found)!=1:raise ValueError('No se encontró un expediente activo con ese código.')
                    case_id=found[0]['id']
                    if client_id and client_id!=found[0]['client_id']:raise ValueError('El cliente no corresponde al expediente.')
                    client_id=client_id or found[0]['client_id']
                self.email.create_draft(fields['recipients'].get(),fields['subject'].get(),body.get('1.0','end').strip(),cc=fields['cc'].get(),client_id=client_id,case_id=case_id)
                win.destroy();self.show_module('Correo')
            except Exception as exc:messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar borrador',command=save).grid(row=6,column=1,sticky='e',padx=12,pady=10)
    def _selected_email(self):
        sel=self.email_tree.selection()
        if not sel:messagebox.showwarning('Seleccionar correo','Selecciona un correo de la tabla.');return None
        return sel[0]
    def email_queue_selected(self):
        mid=self._selected_email()
        if not mid:return
        try:self.email.queue(mid);self.refresh_emails()
        except Exception as exc:messagebox.showerror('No se pudo encolar',str(exc))
    def email_archive_selected(self):
        mid=self._selected_email()
        if not mid:return
        try:self.email.archive(mid);self.refresh_emails()
        except Exception as exc:messagebox.showerror('No se pudo archivar',str(exc))
    def email_send_selected(self):
        from tkinter import simpledialog
        mid=self._selected_email()
        if not mid:return
        vals=self.email.list_messages()
        row=next((x for x in vals if x['id']==mid),None)
        if not row:messagebox.showerror('Correo','No se encontró el mensaje.');return
        if row['status']!='En cola':messagebox.showinfo('Enviar correo','Primero guarda el borrador y pulsa “Poner en cola”.');return
        host=simpledialog.askstring('Servidor SMTP','Servidor SMTP (ej. smtp.gmail.com):',parent=self)
        if not host:return
        port=simpledialog.askinteger('Puerto SMTP','Puerto SMTP con STARTTLS (normalmente 587):',initialvalue=587,parent=self)
        if not port:return
        username=simpledialog.askstring('Cuenta SMTP','Usuario o correo de la cuenta:',parent=self)
        if not username:return
        password=simpledialog.askstring('Credencial SMTP','Contraseña de aplicación o credencial autorizada (no se guardará):',show='*',parent=self)
        if password is None:return
        sender=simpledialog.askstring('Remitente','Dirección de correo remitente:',initialvalue=username,parent=self)
        if not sender:return
        try:
            self.email.send_queued_smtp(mid,host=host,port=port,username=username,password=password,sender=sender)
            messagebox.showinfo('Correo enviado','El servidor SMTP aceptó el mensaje. Esto no garantiza que el destinatario lo haya leído ni que no rebote.')
            self.refresh_emails()
        except Exception as exc:messagebox.showerror('No se pudo enviar',str(exc))

    def whatsapp_view(self):
        self.heading('WhatsApp','Prepara mensajes vinculados con clientes y expedientes. ALTIOR abre WhatsApp para que la persona usuaria revise y envíe manualmente; no hay envío automático ni conexión a la API Business en esta versión.')
        bar=tk.Frame(self.content,bg=CREAM);bar.pack(fill='x',pady=(0,8))
        ttk.Button(bar,text='Registrar teléfono y autorización',command=self.whatsapp_contact_dialog).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Preparar mensaje',command=self.whatsapp_compose).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Abrir en WhatsApp…',command=self.whatsapp_open_selected).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Registrar envío manual',command=self.whatsapp_record_sent).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Archivar',command=self.whatsapp_archive_selected).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Actualizar',command=self.refresh_whatsapp).pack(side='left',padx=(0,6))
        tk.Label(bar,text='Buscar:',bg=CREAM,fg=DARK).pack(side='left',padx=(12,4))
        self.wa_search=tk.StringVar(); ent=ttk.Entry(bar,textvariable=self.wa_search,width=22);ent.pack(side='left');ent.bind('<Return>',lambda e:self.refresh_whatsapp())
        self.wa_tree=self.tree(self.content,('client','case','phone','channel','message','status','date'),('Cliente','Expediente','Teléfono','Canal','Mensaje','Estado','Fecha'),[180,140,140,160,320,220,160])
        self.refresh_whatsapp()
        tk.Label(self.content,text='Protección: se exige registrar autorización del cliente antes de preparar mensajes. El estado “registrado como enviado” es una declaración manual y no prueba entrega ni lectura.',bg=CREAM,fg=MUTED,justify='left',wraplength=1000).pack(anchor='w',pady=8)
    def refresh_whatsapp(self):
        if not hasattr(self,'wa_tree') or not self.wa_tree.winfo_exists(): return
        self.wa_tree.delete(*self.wa_tree.get_children())
        for r in self.whatsapp.list_messages(self.wa_search.get() if hasattr(self,'wa_search') else ''):
            self.wa_tree.insert('','end',iid=r['id'],values=(r.get('client_name') or '—',r.get('case_code') or '—',r['phone_digits'],r.get('channel','WhatsApp personal'),r['message_text'][:90],r['status'],r['created_at'][:16]))
    def whatsapp_contact_dialog(self):
        win=tk.Toplevel(self);win.title('Teléfono y autorización WhatsApp');win.geometry('560x300');win.configure(bg=CREAM);win.transient(self);win.grab_set()
        fields={}
        saved_clients=self.svc.list_clients()
        for i,(label,key) in enumerate([('Cliente registrado','client'),('Teléfono (con código de país si no es Ecuador)','phone'),('Motivo / evidencia de autorización','note')]):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=i,column=0,sticky='w',padx=12,pady=8)
            if key=='client': e=ttk.Combobox(win,values=[c['full_name'] for c in saved_clients],state='readonly',width=42); e.set(saved_clients[0]['full_name'] if saved_clients else '')
            else: e=ttk.Entry(win,width=44)
            e.grid(row=i,column=1,sticky='ew',padx=12,pady=8);fields[key]=e
        tk.Label(win,text='Estado de autorización',bg=CREAM,fg=DARK).grid(row=3,column=0,sticky='w',padx=12,pady=8)
        consent=ttk.Combobox(win,values=('Autorizado','No autorizado','Revocado','No registrado'),state='readonly');consent.set('No registrado');consent.grid(row=3,column=1,sticky='ew',padx=12,pady=8)
        def save():
            try:
                found=[c for c in self.svc.list_clients() if c['full_name'].casefold()==fields['client'].get().strip().casefold()]
                if len(found)!=1: raise ValueError('No se encontró un único cliente activo con ese nombre.')
                self.whatsapp.set_contact(found[0]['id'],fields['phone'].get(),consent.get(),fields['note'].get())
                win.destroy();messagebox.showinfo('WhatsApp','Se guardó el teléfono y el estado de autorización.');self.refresh_whatsapp()
            except Exception as exc: messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar',command=save).grid(row=4,column=1,sticky='e',padx=12,pady=12);win.columnconfigure(1,weight=1)
    def whatsapp_compose(self):
        win=tk.Toplevel(self);win.title('Preparar mensaje WhatsApp');win.geometry('700x520');win.configure(bg=CREAM);win.transient(self);win.grab_set()
        saved_clients=self.svc.list_clients(); saved_cases=self.svc.list_cases()
        tk.Label(win,text='Cliente registrado',bg=CREAM,fg=DARK).grid(row=0,column=0,sticky='w',padx=12,pady=6);client=ttk.Combobox(win,values=[c['full_name'] for c in saved_clients],state='readonly',width=46);client.grid(row=0,column=1,sticky='ew',padx=12,pady=6)
        if saved_clients: client.set(saved_clients[0]['full_name'])
        tk.Label(win,text='Expediente (opcional)',bg=CREAM,fg=DARK).grid(row=1,column=0,sticky='w',padx=12,pady=6);case=ttk.Combobox(win,values=['']+[c['case_code'] for c in saved_cases],width=46);case.grid(row=1,column=1,sticky='ew',padx=12,pady=6)
        tk.Label(win,text='Canal de WhatsApp',bg=CREAM,fg=DARK).grid(row=2,column=0,sticky='w',padx=12,pady=6);channel=ttk.Combobox(win,values=['WhatsApp personal','WhatsApp Business'],state='readonly',width=46);channel.set('WhatsApp personal');channel.grid(row=2,column=1,sticky='ew',padx=12,pady=6)
        tk.Label(win,text='Mensaje',bg=CREAM,fg=DARK).grid(row=3,column=0,sticky='nw',padx=12,pady=6);body=tk.Text(win,width=55,height=15,wrap='word');body.grid(row=3,column=1,sticky='nsew',padx=12,pady=6)
        win.columnconfigure(1,weight=1);win.rowconfigure(3,weight=1)
        def filter_wa_cases(*_):
            selected=next((c for c in saved_clients if c['full_name']==client.get()),None)
            case['values']=['']+[c['case_code'] for c in saved_cases if not selected or c['client_id']==selected['id']]
        client.bind('<<ComboboxSelected>>',filter_wa_cases)
        def save():
            try:
                found=[c for c in self.svc.list_clients() if c['full_name'].casefold()==client.get().strip().casefold()]
                if len(found)!=1: raise ValueError('No se encontró un único cliente activo con ese nombre.')
                case_id=None;code=case.get().strip()
                if code:
                    rows=[r for r in self.svc.list_cases(search=code) if r['case_code'].casefold()==code.casefold()]
                    if len(rows)!=1: raise ValueError('No se encontró un expediente activo con ese código.')
                    if rows[0]['client_id']!=found[0]['id']: raise ValueError('El expediente no corresponde al cliente.')
                    case_id=rows[0]['id']
                self.whatsapp.prepare_message(found[0]['id'],body.get('1.0','end').strip(),case_id=case_id,channel=channel.get())
                win.destroy();self.show_module('WhatsApp')
            except Exception as exc: messagebox.showerror('No se pudo preparar',str(exc),parent=win)
        ttk.Button(win,text='Guardar borrador',command=save).grid(row=4,column=1,sticky='e',padx=12,pady=10)
    def _selected_whatsapp(self):
        sel=self.wa_tree.selection()
        if not sel: messagebox.showwarning('Seleccionar mensaje','Selecciona un mensaje.');return None
        return sel[0]
    def whatsapp_open_selected(self):
        import webbrowser
        mid=self._selected_whatsapp()
        if not mid:return
        try:
            url=self.whatsapp.wa_url(mid)
            if not webbrowser.open(url): messagebox.showinfo('Abrir WhatsApp','Copia este enlace y ábrelo en tu navegador:\n'+url)
            else: messagebox.showinfo('WhatsApp','Se abrió WhatsApp para revisar el mensaje. Debes pulsar Enviar manualmente; ALTIOR no confirma entrega ni lectura.')
            self.refresh_whatsapp()
        except Exception as exc: messagebox.showerror('No se pudo abrir',str(exc))
    def whatsapp_record_sent(self):
        mid=self._selected_whatsapp()
        if not mid:return
        ref=simpledialog.askstring('Registro manual','Referencia o nota (opcional):',parent=self) or ''
        try:self.whatsapp.record_user_sent(mid,external_reference=ref,notes='Registrado manualmente por el usuario');self.refresh_whatsapp()
        except Exception as exc:messagebox.showerror('No se pudo registrar',str(exc))
    def whatsapp_archive_selected(self):
        mid=self._selected_whatsapp()
        if not mid:return
        try:self.whatsapp.archive(mid);self.refresh_whatsapp()
        except Exception as exc:messagebox.showerror('No se pudo archivar',str(exc))


    def judicial_view(self):
        self.heading('SATJE / Función Judicial','Espacio de trabajo asistido para registrar consultas, providencias y notificaciones obtenidas por canales autorizados. La conexión automática queda preparada mediante un servicio aislado; no se presupone API pública ni se automatiza inicio de sesión, CAPTCHA o controles de acceso.')
        bar=tk.Frame(self.content,bg=CREAM); bar.pack(fill='x',pady=(0,8))
        ttk.Button(bar,text='Abrir portal judicial',command=lambda:webbrowser.open('https://www.funcionjudicial.gob.ec/')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Registrar actuación / importar documento',command=self.judicial_record_dialog).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Marcar revisado',command=lambda:self.judicial_transition('Revisado')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Marcar vinculado',command=lambda:self.judicial_transition('Vinculado')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Archivar registro',command=lambda:self.judicial_transition('Archivado')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Actualizar',command=self.refresh_judicial).pack(side='left',padx=(0,6))
        tk.Label(bar,text='Buscar:',bg=CREAM,fg=DARK).pack(side='left',padx=(10,4))
        self.judicial_search=tk.StringVar(); ent=ttk.Entry(bar,textvariable=self.judicial_search,width=22);ent.pack(side='left');ent.bind('<Return>',lambda e:self.refresh_judicial())
        self.judicial_tree=self.tree(self.content,('date','source','type','title','case','process','client','reference','status','document'),('Fecha actuación','Fuente','Tipo','Título','Expediente','N.º proceso','Cliente','Referencia externa','Estado','Documento'),[130,220,140,260,145,180,180,180,170,190])
        self.refresh_judicial()
        tk.Label(self.content,text='Flujo previsto para integración oficial: confirmar con la entidad si existe API o convenio autorizado; configurar credenciales OAuth/certificados en un gestor seguro; implementar adaptador de consulta; validar respuestas; conservar referencia, fecha, fuente y huella SHA-256. Mientras tanto, los archivos se importan manualmente y se conservan en Documentos con su hash.',bg=CREAM,fg=MUTED,justify='left',wraplength=1050).pack(anchor='w',pady=8)
    def refresh_judicial(self):
        if not hasattr(self,'judicial_tree') or not self.judicial_tree.winfo_exists(): return
        self.judicial_tree.delete(*self.judicial_tree.get_children())
        for r in self.judicial.list_records(self.judicial_search.get() if hasattr(self,'judicial_search') else ''):
            self.judicial_tree.insert('','end',iid=r['id'],values=(r.get('event_date') or r.get('received_at') or '—',r['source_name'],r['record_type'],r['title'],r['case_code'],r['process_number'] or '—',r['client_name'],r['external_reference'] or '—',r['status'],r.get('document_title') or '—'))
    def judicial_transition(self,status):
        sel=self.judicial_tree.selection()
        if not sel: messagebox.showwarning('Seleccionar actuación','Selecciona un registro de la tabla.'); return
        try: self.judicial.transition(sel[0],status); self.refresh_judicial()
        except Exception as exc: messagebox.showerror('No se pudo actualizar',str(exc))
    def judicial_record_dialog(self):
        cases=self.svc.list_cases()
        if not cases: messagebox.showinfo('Sin expedientes','Primero crea un expediente para vincular la actuación.'); return
        win=tk.Toplevel(self); win.title('Registrar actuación judicial'); win.geometry('760x650'); win.configure(bg=CREAM); win.transient(self); win.grab_set()
        labels=[('Expediente (código · cliente)','case'),('Fuente','source'),('Tipo de actuación','type'),('Título / descripción','title'),('Referencia externa (opcional)','reference'),('Número de proceso (opcional)','process'),('Fecha de actuación YYYY-MM-DD (opcional)','event_date'),('Fecha de recepción YYYY-MM-DD (opcional)','received_at'),('URL oficial de consulta (opcional)','url'),('Notas','notes')]
        fields={}
        for i,(label,key) in enumerate(labels):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=i,column=0,sticky='w',padx=10,pady=5)
            if key=='case':
                w=ttk.Combobox(win,values=[f"{c['case_code']} · {c['client_name']} · {c.get('process_number') or 'sin N.º proceso'}" for c in cases],state='readonly',width=52); w.current(0)
            elif key=='source':
                w=ttk.Combobox(win,values=JUDICIAL_SOURCES,state='readonly',width=52); w.current(0)
            elif key in ('event_date','received_at'):
                frame,w=self._date_entry(win,'',width=46); frame.grid(row=i,column=1,padx=10,pady=5,sticky='w')
            elif key=='notes': w=tk.Text(win,width=52,height=4,wrap='word')
            else: w=ttk.Entry(win,width=56)
            if key not in ('event_date','received_at'): w.grid(row=i,column=1,sticky='ew',padx=10,pady=5)
            fields[key]=w
        def save():
            try:
                case=self.svc.list_cases(search=fields['case'].get().split(' · ')[0]); case=next((x for x in case if x['case_code']==fields['case'].get().split(' · ')[0]),None)
                if not case: raise ValueError('No se pudo resolver el expediente seleccionado.')
                filepath=filedialog.askopenfilename(parent=win,title='Importar providencia/notificación (opcional)')
                notes=fields['notes'].get('1.0','end').strip() if isinstance(fields['notes'],tk.Text) else ''
                self.judicial.create_record(case_id=case['id'],source_name=fields['source'].get(),record_type=fields['type'].get(),title=fields['title'].get(),external_reference=fields['reference'].get(),process_number=fields['process'].get(),event_date=fields['event_date'].get(),received_at=fields['received_at'].get(),official_url=fields['url'].get(),notes=notes,file_path=filepath or '')
                win.destroy(); self.show_module('SATJE'); messagebox.showinfo('Actuación registrada','Se vinculó el registro al expediente. Revisa los datos y cualquier plazo antes de incorporarlos a la agenda.')
            except Exception as exc: messagebox.showerror('No se pudo registrar',str(exc),parent=win)
        ttk.Button(win,text='Guardar actuación',command=save).grid(row=len(labels),column=1,sticky='e',padx=10,pady=12); win.columnconfigure(1,weight=1)


    def sync_view(self):
        counts=self.sync.counts()
        self.heading('Sincronización offline-first','Los cambios locales se registran en una cola idempotente para futura sincronización con un servidor autorizado. Esta versión captura cambios locales, detecta conflictos registrados y permite resolverlos con trazabilidad; no transmite datos a la nube porque el backend aún debe desplegarse y configurarse.')
        summary=tk.Frame(self.content,bg=CREAM);summary.pack(fill='x',pady=(0,10))
        for label,key in [('Pendientes','Pendiente'),('En proceso','En proceso'),('Sincronizados','Sincronizado'),('Errores','Error'),('Conflictos','Conflicto'),('Conflictos abiertos','conflictos_abiertos')]:
            card=tk.Frame(summary,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);card.pack(side='left',fill='x',expand=True,padx=3)
            tk.Label(card,text=label,bg=WHITE,fg=MUTED,font=('Helvetica',9)).pack(padx=7,pady=(7,0))
            tk.Label(card,text=str(counts[key]),bg=WHITE,fg=DARK,font=('Helvetica',18,'bold')).pack(padx=7,pady=(0,7))
        bar=tk.Frame(self.content,bg=CREAM);bar.pack(fill='x',pady=(0,8))
        ttk.Button(bar,text='Actualizar cola',command=self.refresh_sync).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Registrar conflicto de prueba',command=self.sync_demo_conflict).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Resolver conflicto seleccionado',command=self.sync_resolve_dialog).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Ver conflictos',command=self.refresh_sync_conflicts).pack(side='left',padx=(0,6))
        self.sync_tree=self.tree(self.content,('date','entity','id','operation','status','attempts','error'),('Creado','Entidad','ID de registro','Operación','Estado','Intentos','Último error'),[180,170,280,100,150,80,280])
        self.refresh_sync()
        tk.Label(self.content,text='No pulses “sincronizar” esperando una nube activa: no hay servidor remoto conectado todavía. El siguiente hito debe implementar API, autenticación, TLS, almacenamiento privado, control de versiones, resolución remota y pruebas de recuperación. SQLite no debe copiarse ni compartirse directamente entre dispositivos.',bg=CREAM,fg=MUTED,justify='left',wraplength=1050).pack(anchor='w',pady=8)
    def refresh_sync(self):
        if not hasattr(self,'sync_tree') or not self.sync_tree.winfo_exists(): return
        self.sync_tree.delete(*self.sync_tree.get_children())
        for r in self.sync.list_outbox(limit=1000):
            self.sync_tree.insert('','end',iid=r['event_id'],values=(r['created_at'][:19],r['entity_type'],r['entity_id'],r['operation'],r['status'],r['attempts'],r['last_error'][:100]))
    def refresh_sync_conflicts(self):
        rows=self.sync.list_conflicts()
        if not rows: messagebox.showinfo('Conflictos','No hay conflictos pendientes de resolución.'); return
        win=tk.Toplevel(self);win.title('Conflictos de sincronización');win.geometry('850x400')
        tree=ttk.Treeview(win,columns=('entity','id','remote','created'),show='headings',selectmode='browse')
        for col,label,width in [('entity','Entidad',170),('id','ID',280),('remote','Revisión remota',180),('created','Fecha',170)]: tree.heading(col,text=label);tree.column(col,width=width)
        tree.pack(fill='both',expand=True,padx=10,pady=10)
        for r in rows: tree.insert('','end',iid=r['id'],values=(r['entity_type'],r['entity_id'],r['remote_revision'],r['created_at']))
        ttk.Button(win,text='Resolver seleccionado…',command=lambda:self._resolve_sync_conflict_from_tree(tree,win)).pack(anchor='e',padx=10,pady=(0,10))
    def _resolve_sync_conflict_from_tree(self,tree,win):
        sel=tree.selection()
        if not sel: messagebox.showwarning('Seleccionar conflicto','Selecciona un conflicto.');return
        self._resolve_sync_conflict_id(sel[0]);win.destroy()
    def sync_resolve_dialog(self):
        conflicts=self.sync.list_conflicts()
        if not conflicts: messagebox.showinfo('Conflictos','No hay conflictos pendientes.');return
        self._resolve_sync_conflict_id(conflicts[0]['id'])
    def _resolve_sync_conflict_id(self,cid):
        from tkinter import simpledialog
        resolution=simpledialog.askstring('Resolución','Escribe exactamente una opción: Resuelto conservando local | Resuelto conservando remoto | Resuelto manualmente',parent=self)
        if not resolution:return
        note=simpledialog.askstring('Motivo','Explica por qué se eligió esta resolución:',parent=self) or ''
        try:self.sync.resolve_conflict(cid,resolution.strip(),note);self.show_module('Sincronización')
        except Exception as exc:messagebox.showerror('No se pudo resolver',str(exc))
    def sync_demo_conflict(self):
        sel=self.sync_tree.selection()
        if not sel:messagebox.showwarning('Seleccionar evento','Selecciona un evento local para simular el registro de un conflicto de prueba.');return
        try:self.sync.register_conflict(sel[0],remote_revision='DEMO-REVISION',remote_payload={'notice':'Conflicto de demostración; no proviene de un servidor real.'},local_payload={'notice':'Evento local seleccionado'});self.refresh_sync();messagebox.showinfo('Conflicto registrado','Se creó un conflicto de demostración, no una respuesta de un servidor remoto.')
        except Exception as exc:messagebox.showerror('No se pudo registrar',str(exc))


    def _mark_sync_inbox_reviewed(self,event_id,status,note):
        if status not in ('Revisado','Rechazado') or len((note or '').strip()) < 8:
            raise ValueError('Selecciona un estado válido y registra una justificación de al menos 8 caracteres.')
        with self.db.connect() as c:
            cur=c.execute("UPDATE sync_inbox SET status=? WHERE firm_id=? AND event_id=? AND status='Pendiente de revisión'",(status,self.firm_id,event_id))
            if cur.rowcount != 1: raise ValueError('Evento no encontrado, ya revisado o perteneciente a otra firma.')
            c.execute("CREATE TABLE IF NOT EXISTS sync_inbox_review_audit(firm_id TEXT NOT NULL,event_id TEXT NOT NULL,status TEXT NOT NULL,note TEXT NOT NULL,reviewed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))) ")
            c.execute('INSERT INTO sync_inbox_review_audit(firm_id,event_id,status,note) VALUES(?,?,?,?)',(self.firm_id,event_id,status,note.strip()[:1000]))

    def sync_inbox_view(self):
        """Bandeja de eventos remotos: revisión explícita antes de aplicar cambios."""
        from tkinter import simpledialog
        win=tk.Toplevel(self); win.title('Eventos recibidos — revisión obligatoria'); win.geometry('1050x470')
        ttk.Label(win,text='Los eventos no modifican expedientes hasta que se revisan y se aplica una entidad compatible.',wraplength=980).pack(anchor='w',padx=12,pady=8)
        tree=ttk.Treeview(win,columns=('entity','id','operation','status','created'),show='headings',selectmode='browse')
        for col,label,width in [('entity','Entidad',160),('id','ID',240),('operation','Operación',100),('status','Estado',180),('created','Recibido',220)]: tree.heading(col,text=label);tree.column(col,width=width)
        tree.pack(fill='both',expand=True,padx=10,pady=8)
        def reload_rows():
            tree.delete(*tree.get_children())
            for status in ('Pendiente de revisión','Revisado'):
                for row in self._sync_inbox_rows(status):
                    tree.insert('','end',iid=row['event_id'],values=(row['entity_type'],row['entity_id'],row['operation'],row['status'],row['created_at']))
        def selected():
            ids=tree.selection()
            if not ids: messagebox.showwarning('Selecciona un evento','Selecciona un evento de la lista.',parent=win); return None
            return ids[0]
        def review(status):
            event_id=selected()
            if not event_id:return
            note=simpledialog.askstring('Justificación de revisión','Explica la revisión (mínimo 8 caracteres):',parent=win) or ''
            try:
                self._mark_sync_inbox_reviewed(event_id,status,note)
                reload_rows()
            except Exception as exc: messagebox.showerror('No se pudo revisar',str(exc),parent=win)
        def apply_reviewed():
            event_id=selected()
            if not event_id:return
            try:
                result=self.sync_reconciler.apply_reviewed(event_id)
                reload_rows()
                if result.get('status')=='Conflicto':
                    messagebox.showwarning('Conflicto detectado','El registro local y el remoto difieren. Se guardó un conflicto; no se sobrescribieron datos.',parent=win)
                else: messagebox.showinfo('Reconciliación',f"Estado: {result.get('status')}\nAcción: {result.get('action','')}",parent=win)
            except Exception as exc: messagebox.showerror('No se pudo aplicar',str(exc),parent=win)
        actions=ttk.Frame(win);actions.pack(fill='x',padx=10,pady=(0,10))
        ttk.Button(actions,text='Marcar revisado',command=lambda:review('Revisado')).pack(side='left',padx=4)
        ttk.Button(actions,text='Rechazar',command=lambda:review('Rechazado')).pack(side='left',padx=4)
        ttk.Button(actions,text='Aplicar evento revisado',command=apply_reviewed).pack(side='left',padx=4)
        ttk.Button(actions,text='Actualizar',command=reload_rows).pack(side='right',padx=4)
        reload_rows()

    def _sync_inbox_rows(self,status):
        with self.db.connect() as c:
            rows=c.execute('SELECT event_id,entity_type,entity_id,operation,status,created_at FROM sync_inbox WHERE firm_id=? AND status=? ORDER BY created_at,event_id',(self.firm_id,status)).fetchall()
        return [dict(row) for row in rows]

    def sync_reconcile_conflicts_view(self):
        from tkinter import simpledialog
        rows=self.sync_reconciler.list_conflicts()
        if not rows:
            messagebox.showinfo('Conflictos de datos','No hay conflictos de reconciliación pendientes.'); return
        win=tk.Toplevel(self);win.title('Conflictos de datos remotos');win.geometry('1000x420')
        tree=ttk.Treeview(win,columns=('entity','id','reason','created'),show='headings',selectmode='browse')
        for col,label,width in [('entity','Entidad',150),('id','ID de registro',250),('reason','Motivo',400),('created','Fecha',180)]:tree.heading(col,text=label);tree.column(col,width=width)
        tree.pack(fill='both',expand=True,padx=10,pady=10)
        for row in rows:tree.insert('','end',iid=row['id'],values=(row['entity_type'],row['entity_id'],row['reason'][:180],row['created_at']))
        def resolve():
            ids=tree.selection()
            if not ids:messagebox.showwarning('Selecciona conflicto','Selecciona un conflicto.',parent=win);return
            decision=simpledialog.askstring('Decisión','Escribe LOCAL para conservar lo local o REMOTO para aceptar los campos remotos permitidos.',parent=win)
            if not decision:return
            decision=decision.strip().lower()
            if decision not in ('local','remoto'):
                messagebox.showwarning('Decisión no válida','Escribe exactamente LOCAL o REMOTO.',parent=win);return
            note=simpledialog.askstring('Justificación','Explica la razón de la decisión (mínimo 8 caracteres):',parent=win) or ''
            try:
                self.sync_reconciler.resolve_conflict(ids[0],decision,note)
                win.destroy();self.sync_reconcile_conflicts_view()
            except Exception as exc:messagebox.showerror('No se pudo resolver',str(exc),parent=win)
        ttk.Button(win,text='Resolver seleccionado…',command=resolve).pack(anchor='e',padx=10,pady=(0,10))

    def integrations_view(self):
        self.heading('Integraciones externas','Catálogo de conectores por firma. Aquí se guardan parámetros no secretos y referencias a almacenes seguros; nunca se almacenan contraseñas, tokens, claves privadas ni datos de tarjeta. “Activa verificada” exige evidencia de una prueba técnica real.')
        bar=tk.Frame(self.content,bg=CREAM);bar.pack(fill='x',pady=(0,8))
        ttk.Button(bar,text='Configurar seleccionado',command=self.integration_config_dialog).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Marcar preparada',command=lambda:self.integration_quick_status('Preparada para implementar')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Requiere autorización',command=lambda:self.integration_quick_status('Requiere autorización')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Deshabilitar',command=lambda:self.integration_quick_status('Deshabilitada')).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Actualizar',command=self.refresh_integrations).pack(side='left',padx=(0,6))
        self.integrations_tree=self.tree(self.content,('name','status','environment','account','last_check','reference','error'),('Proveedor','Estado','Entorno','Cuenta externa','Última prueba','Evidencia','Último error'),[250,190,130,210,180,240,250])
        self.refresh_integrations()
        tk.Label(self.content,text='Las integraciones no están conectadas sólo por registrar su configuración. Cada proveedor requiere habilitar la cuenta, validar permisos, conectar el adaptador correspondiente y probar con un entorno sandbox. Nunca pegues secretos en notas ni en este formulario.',bg=CREAM,fg=MUTED,justify='left',wraplength=1050).pack(anchor='w',pady=8)
    def refresh_integrations(self):
        if not hasattr(self,'integrations_tree') or not self.integrations_tree.winfo_exists():return
        self.integrations_tree.delete(*self.integrations_tree.get_children())
        for r in self.integrations.list_all():self.integrations_tree.insert('','end',iid=r['provider_key'],values=(r['display_name'],r['status'],r['environment'],r['external_account'] or '—',r['last_check_at'][:19] or '—',r['verification_reference'] or '—',r['last_error'][:100] or '—'))
    def _selected_integration(self):
        sel=self.integrations_tree.selection()
        if not sel:messagebox.showwarning('Seleccionar proveedor','Selecciona una integración de la tabla.');return None
        return sel[0]
    def integration_quick_status(self,status):
        key=self._selected_integration()
        if not key:return
        try:self.integrations.configure(key,status=status);self.refresh_integrations()
        except Exception as exc:messagebox.showerror('No se pudo actualizar',str(exc))
    def integration_config_dialog(self):
        key=self._selected_integration()
        if not key:return
        current=self.integrations.get(key);win=tk.Toplevel(self);win.title('Configurar integración · '+current['display_name']);win.geometry('680x560');win.configure(bg=CREAM);win.transient(self);win.grab_set()
        specs=[('Estado','status'),('Entorno','environment'),('URL base del proveedor','base_url'),('Client ID / identificador público','client_id'),('Scopes / permisos mínimos','scopes'),('Referencia al almacén seguro (no secreto)','secret_reference'),('Cuenta externa / tenant','external_account'),('Notas no sensibles','notes')]; fields={}
        for i,(label,keyfield) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=i,column=0,sticky='w',padx=12,pady=6)
            if keyfield=='status':w=ttk.Combobox(win,values=INTEGRATION_STATUSES,state='readonly',width=46);w.set(current['status'])
            elif keyfield=='environment':w=ttk.Combobox(win,values=('development','sandbox','production'),state='readonly',width=46);w.set(current['environment'])
            else:w=ttk.Entry(win,width=50);w.insert(0,current.get(keyfield,'') or '')
            w.grid(row=i,column=1,sticky='ew',padx=12,pady=6);fields[keyfield]=w
        def save():
            try:
                self.integrations.configure(key,status=fields['status'].get(),environment=fields['environment'].get(),**{k:fields[k].get() for k in ('base_url','client_id','scopes','secret_reference','external_account','notes')})
                win.destroy();self.refresh_integrations()
            except Exception as exc:messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar configuración',command=save).grid(row=len(specs),column=1,sticky='e',padx=12,pady=14);win.columnconfigure(1,weight=1)


    def licensing_view(self):
        lic=self.licensing.get_license(); payments=self.licensing.list_payments()
        self.heading('Licencia y suscripción','Planes mensuales y anuales, estado de licencia y pagos. La pasarela solo quedará activa cuando se configure una URL de checkout HTTPS y se valide el webhook del proveedor.')
        try:
            days=(datetime.fromisoformat(lic['expires_on']).date()-datetime.now().date()).days
            if 0 <= days <= 5:
                alert=tk.Frame(self.content,bg='#FFF2CC',highlightbackground='#D6A500',highlightthickness=1);alert.pack(fill='x',pady=(0,8))
                tk.Label(alert,text=f'⚠ Tu suscripción vence en {days} día(s), el {lic["expires_on"]}. Renueva para mantener el servicio activo.',bg='#FFF2CC',fg='#6B4E00',font=('Helvetica',10,'bold'),padx=12,pady=8).pack(anchor='w')
            elif days < 0:
                alert=tk.Frame(self.content,bg='#FDE8E7',highlightbackground='#B42318',highlightthickness=1);alert.pack(fill='x',pady=(0,8))
                tk.Label(alert,text='La suscripción está vencida. Los datos locales no se eliminan. Comprueba el estado del pago con el proveedor.',bg='#FDE8E7',fg='#8A1C13',font=('Helvetica',10,'bold'),padx=12,pady=8).pack(anchor='w')
        except Exception: pass
        purchase=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);purchase.pack(fill='x',pady=(0,10))
        tk.Label(purchase,text='Contratar o renovar ALTIOR',bg=WHITE,fg=DARK,font=('Helvetica',12,'bold')).pack(side='left',padx=12,pady=10)
        ttk.Button(purchase,text='Comprar mensual',command=lambda:self.open_subscription_checkout('monthly')).pack(side='right',padx=8,pady=8)
        ttk.Button(purchase,text='Comprar anual',command=lambda:self.open_subscription_checkout('annual')).pack(side='right',padx=8,pady=8)
        box=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1);box.pack(fill='x',pady=(0,10))
        for label,value in [('Plan',lic['plan_name']),('Estado efectivo',lic['effective_status']),('Vigencia',f"{lic['starts_on']} → {lic['expires_on']}"),('Puestos incluidos',str(lic['seat_limit'])),('Renovación automática','Sí' if lic['auto_renew'] else 'No'),('Proveedor',lic['provider'] or 'No configurado')]:
            row=tk.Frame(box,bg=WHITE);row.pack(fill='x',padx=12,pady=4);tk.Label(row,text=label+':',bg=WHITE,fg=MUTED,width=23,anchor='w').pack(side='left');tk.Label(row,text=value,bg=WHITE,fg=DARK,font=('Helvetica',10,'bold')).pack(side='left')
        self.buttonbar(self.content,[('Configurar licencia (administración)',self.license_config_dialog),('Registrar pago / comprobante',self.license_payment_dialog),('Revisar pago seleccionado',self.license_review_dialog),('Actualizar',lambda:self.show_module('Pago Suscripción'))])
        self.license_tree=self.tree(self.content,('date','amount','method','reference','status','reviewer'),('Fecha','Importe USD','Método','Referencia','Estado','Revisado por'),[170,120,220,220,190,180])
        for r in payments:self.license_tree.insert('','end',iid=r['id'],values=(r['created_at'][:16],f"{r['amount_cents']/100:.2f}",r['payment_method'],r['provider_reference'] or '—',r['status'],r['verified_by'] or '—'))
        tk.Label(self.content,text='Seguridad: nunca registres datos completos de tarjeta, CVV, claves, tokens o contraseñas. Los cobros en línea requerirán una pasarela autorizada y validación de sus webhooks; las transferencias requieren conciliación humana.',bg=CREAM,fg=BURGUNDY,wraplength=1000,justify='left').pack(anchor='w',pady=8)

    def open_subscription_checkout(self, period):
        # Hosted checkout is deliberately delegated to a PCI-compliant provider; never collect card/CVV in ALTIOR.
        key='ALTIOR_CHECKOUT_URL_MONTHLY' if period=='monthly' else 'ALTIOR_CHECKOUT_URL_ANNUAL'
        url=os.environ.get(key,'').strip()
        from urllib.parse import urlparse
        parsed=urlparse(url)
        if parsed.scheme!='https' or not parsed.netloc:
            messagebox.showinfo('Pasarela pendiente de vinculación',
                f'El botón de compra para el plan {"mensual" if period=="monthly" else "anual"} ya está preparado, pero falta configurar un enlace de checkout HTTPS del proveedor de pagos.\n\nConfigura {key} en el entorno del servidor y verifica los webhooks de pago antes de habilitar la activación automática. No introduzcas datos de tarjeta en ALTIOR.',parent=self)
            return
        webbrowser.open(url)

    def license_config_dialog(self):
        lic=self.licensing.get_license(); win=tk.Toplevel(self);win.title('Configuración administrativa de licencia');win.configure(bg=CREAM);win.transient(self);win.grab_set();fields={}
        specs=[('Plan','plan_name',tuple(LICENSE_PLANS)),('Estado','status',('Prueba','Activa','Suspendida','Cancelada')),('Inicio (AAAA-MM-DD)','starts_on',None),('Expira (AAAA-MM-DD)','expires_on',None),('Proveedor','provider',None),('Referencia cliente externa','provider_customer_ref',None)]
        for i,(label,key,options) in enumerate(specs):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=i,column=0,sticky='w',padx=12,pady=6)
            if options:
                w=ttk.Combobox(win,values=options,state='readonly',width=36);w.set(lic[key] if lic[key] in options else options[0]);w.grid(row=i,column=1,padx=12,pady=6,sticky='ew')
            elif key in ('starts_on','expires_on'):
                frame,w=self._date_entry(win,lic.get(key,''),width=34);frame.grid(row=i,column=1,padx=12,pady=6,sticky='w')
            else:w=ttk.Entry(win,width=39);w.insert(0,lic.get(key,''));w.grid(row=i,column=1,padx=12,pady=6,sticky='ew')
            fields[key]=w
        renew=tk.BooleanVar(value=bool(lic['auto_renew']));ttk.Checkbutton(win,text='Renovación automática (sólo preferencia; no cobra)',variable=renew).grid(row=len(specs),column=1,sticky='w',padx=12,pady=6)
        tk.Label(win,text='Sólo personal autorizado debe usar este formulario. En producción requiere permisos de administrador.',bg=CREAM,fg=BURGUNDY,wraplength=440).grid(row=7,column=0,columnspan=2,padx=12,pady=8)
        def save():
            try:self.licensing.set_license(fields['plan_name'].get(),fields['starts_on'].get(),fields['expires_on'].get(),status=fields['status'].get(),provider=fields['provider'].get(),provider_customer_ref=fields['provider_customer_ref'].get(),auto_renew=renew.get(),evidence_note='Configuración local de prototipo');win.destroy();self.show_module('Pago Suscripción')
            except Exception as exc:messagebox.showerror('No se pudo guardar',str(exc),parent=win)
        ttk.Button(win,text='Guardar licencia',command=save).grid(row=8,column=1,sticky='e',padx=12,pady=12)

    def license_payment_dialog(self):
        win=tk.Toplevel(self);win.title('Registrar pago de suscripción');win.configure(bg=CREAM);win.transient(self);win.grab_set();fields={}
        for i,(label,key,default) in enumerate([('Importe USD','amount','29.00'),('Referencia / número de comprobante','reference',''),('Evidencia de conciliación o nota','evidence','')]):
            tk.Label(win,text=label,bg=CREAM,fg=DARK).grid(row=i,column=0,sticky='w',padx=12,pady=7)
            if key=='evidence':w=tk.Text(win,width=42,height=4);w.grid(row=i,column=1,padx=12,pady=7);fields[key]=w
            else:w=ttk.Entry(win,width=42);w.insert(0,default);w.grid(row=i,column=1,padx=12,pady=7);fields[key]=w
        tk.Label(win,text='Método',bg=CREAM,fg=DARK).grid(row=3,column=0,sticky='w',padx=12,pady=7);method=ttk.Combobox(win,values=LICENSE_PAYMENT_METHODS,state='readonly',width=39);method.set(LICENSE_PAYMENT_METHODS[0]);method.grid(row=3,column=1,padx=12,pady=7)
        def save():
            try:self.licensing.record_payment(fields['amount'].get(),method.get(),provider_reference=fields['reference'].get(),evidence_note=fields['evidence'].get('1.0','end').strip() if isinstance(fields['evidence'],tk.Text) else '');win.destroy();self.show_module('Pago Suscripción');messagebox.showinfo('Pago registrado','Quedó pendiente de revisión. ALTIOR no ha confirmado que el banco o proveedor recibió el dinero.')
            except Exception as exc:messagebox.showerror('No se pudo registrar',str(exc),parent=win)
        ttk.Button(win,text='Registrar pago pendiente',command=save).grid(row=4,column=1,sticky='e',padx=12,pady=12)

    def license_review_dialog(self):
        from tkinter import simpledialog
        if not hasattr(self,'license_tree') or not self.license_tree.selection():messagebox.showwarning('Seleccionar pago','Selecciona un pago pendiente.');return
        pid=self.license_tree.selection()[0]; status=simpledialog.askstring('Revisión de pago','Escribe: Verificado manualmente o Rechazado',parent=self)
        if not status:return
        reviewer=simpledialog.askstring('Responsable','Nombre/identificador del responsable de la revisión:',parent=self) or ''
        evidence=simpledialog.askstring('Evidencia','Referencia de conciliación bancaria/proveedor (no incluyas secretos):',parent=self) or ''
        try:self.licensing.review_payment(pid,status.strip(),reviewer=reviewer,evidence_note=evidence);self.show_module('Pago Suscripción')
        except Exception as exc:messagebox.showerror('No se pudo revisar',str(exc))

    def backups_view(self):
        self.heading('Respaldos cifrados','Crea copias cifradas de la base y, en el respaldo integral, de los documentos administrados. Guarda la contraseña por un canal seguro: ALTIOR no la almacena ni puede recuperarla.')
        self.buttonbar(self.content,[('Respaldo de base',self.create_encrypted_backup_dialog),('Respaldo integral + documentos',self.create_full_backup_dialog),('Restaurar base a archivo nuevo',self.restore_backup_dialog),('Restaurar respaldo integral a carpeta nueva',self.restore_full_backup_dialog)])
        tk.Label(self.content,text='El respaldo integral incluye la base SQLite y los archivos bajo la carpeta documental administrada. La restauración crea una carpeta nueva y verifica hashes; no reemplaza la instalación activa. Guarda el respaldo como información altamente sensible.',bg=CREAM,fg=BURGUNDY,wraplength=900,justify='left').pack(anchor='w',pady=12)
    def create_encrypted_backup_dialog(self):
        from tkinter import simpledialog
        target=filedialog.asksaveasfilename(parent=self,title='Guardar respaldo cifrado',defaultextension='.altiorbak',filetypes=[('Respaldo ALTIOR cifrado','*.altiorbak')])
        if not target:return
        password=simpledialog.askstring('Cifrar respaldo','Contraseña del respaldo (mínimo 12 caracteres):',show='*',parent=self)
        if not password:return
        confirm=simpledialog.askstring('Confirmar contraseña','Repite la contraseña del respaldo:',show='*',parent=self)
        if confirm!=password:
            messagebox.showerror('No se creó','Las contraseñas no coinciden.',parent=self);return
        try:
            result=self.backups.create_encrypted_backup(target,password)
            messagebox.showinfo('Respaldo creado',f"Copia cifrada creada.\nTamaño: {result['bytes']} bytes\nSHA-256: {result['sha256']}",parent=self)
        except Exception as exc:messagebox.showerror('Error de respaldo',str(exc),parent=self)
    def create_full_backup_dialog(self):
        from tkinter import simpledialog
        target = filedialog.asksaveasfilename(parent=self, title='Guardar respaldo integral', defaultextension='.altiorfull', filetypes=[('Respaldo integral ALTIOR', '*.altiorfull')])
        if not target: return
        password = simpledialog.askstring('Cifrar respaldo integral', 'Contraseña (mínimo 12 caracteres):', show='*', parent=self)
        if not password: return
        confirm = simpledialog.askstring('Confirmar contraseña', 'Repite la contraseña:', show='*', parent=self)
        if confirm != password:
            messagebox.showerror('No se creó', 'Las contraseñas no coinciden.', parent=self); return
        try:
            result = self.full_backups.create(target, password)
            messagebox.showinfo('Respaldo integral creado', f"Base y documentos incluidos. Archivos: {result['file_count']}\nTamaño: {result['bytes']} bytes\nSHA-256: {result['sha256']}", parent=self)
        except Exception as exc: messagebox.showerror('Error de respaldo integral', str(exc), parent=self)

    def restore_full_backup_dialog(self):
        from tkinter import simpledialog
        source = filedialog.askopenfilename(parent=self, title='Seleccionar respaldo integral', filetypes=[('Respaldo integral ALTIOR', '*.altiorfull'), ('Todos los archivos', '*.*')])
        if not source: return
        password = simpledialog.askstring('Descifrar respaldo integral', 'Contraseña del respaldo:', show='*', parent=self)
        if not password: return
        target = filedialog.askdirectory(parent=self, title='Selecciona una carpeta nueva para restaurar')
        if not target: return
        # Require a not-yet-existing child directory to prevent merging with arbitrary content.
        folder_name = simpledialog.askstring('Nombre de carpeta nueva', 'Nombre para la carpeta de recuperación:', initialvalue='ALTIOR_recuperado', parent=self)
        if not folder_name or folder_name in ('.', '..') or '/' in folder_name or '\\' in folder_name:
            messagebox.showerror('Destino inválido', 'Escribe un nombre de carpeta sencillo.', parent=self); return
        try:
            result = self.full_backups.restore_to_new_directory(source, password, Path(target) / folder_name)
            messagebox.showinfo('Restauración integral validada', f"Base y archivos restaurados en una carpeta nueva.\nIntegridad: {result['integrity']}\nArchivos verificados: {result['file_count']}\nRuta: {result['path']}", parent=self)
        except Exception as exc: messagebox.showerror('No se pudo restaurar', str(exc), parent=self)

    def restore_backup_dialog(self):
        from tkinter import simpledialog
        source=filedialog.askopenfilename(parent=self,title='Seleccionar respaldo cifrado',filetypes=[('Respaldo ALTIOR cifrado','*.altiorbak'),('Todos los archivos','*.*')])
        if not source:return
        password=simpledialog.askstring('Descifrar respaldo','Contraseña del respaldo:',show='*',parent=self)
        if not password:return
        target=filedialog.asksaveasfilename(parent=self,title='Restaurar como base nueva',defaultextension='.sqlite3',filetypes=[('Base SQLite','*.sqlite3')])
        if not target:return
        try:
            result=self.backups.restore_to_new_database(source,password,target)
            messagebox.showinfo('Restauración validada',f"Se restauró a un archivo nuevo y pasó la prueba de integridad.\nRuta: {result['path']}\nSHA-256: {result['sha256']}\n\nNo se ha sustituido la base activa. Para usar esta copia, sigue el procedimiento de recuperación documentado.",parent=self)
        except Exception as exc:messagebox.showerror('No se pudo restaurar',str(exc),parent=self)

    def placeholder(self,name):
        item=next(m for m in MODULES if m[0]==name); self.heading(item[2],f'Módulo planificado: {name}. Se implementará conectado con clientes, expedientes, agenda, permisos y auditoría según corresponda.')
        box=tk.Frame(self.content,bg=WHITE,highlightbackground=BORDER,highlightthickness=1); box.pack(fill='x',pady=8)
        tk.Label(box,text='ESTADO: PENDIENTE DE IMPLEMENTACIÓN FUNCIONAL',bg=WHITE,fg=BURGUNDY,font=('Helvetica',11,'bold')).pack(anchor='w',padx=14,pady=(14,6))
        tk.Label(box,text=item[2]+'\n\nEsta pantalla no simula operaciones que aún no están construidas. Los módulos se activarán a medida que se implementen, conecten y superen sus pruebas.',bg=WHITE,fg=TEXT,justify='left',wraplength=850).pack(anchor='w',padx=14,pady=(0,14))
        ttk.Button(self.content,text='Volver al Inicio',command=lambda:self.show_module('Inicio')).pack(anchor='w',pady=8)

if __name__=='__main__': AltiorApp().mainloop()

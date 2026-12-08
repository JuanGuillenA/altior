from pathlib import Path
p=Path(__file__).parent
# Extend document schema for rich-text HTML + legal metadata on writings, with additive migrations.
f=p/'altior/documents.py'; s=f.read_text()
s=s.replace("body TEXT NOT NULL DEFAULT '', version INTEGER NOT NULL DEFAULT 1, archived_at TEXT,", "body TEXT NOT NULL DEFAULT '', body_html TEXT NOT NULL DEFAULT '', authority TEXT NOT NULL DEFAULT '', responsible_attorney TEXT NOT NULL DEFAULT '', version INTEGER NOT NULL DEFAULT 1, archived_at TEXT,")
s=s.replace("version INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),", "version INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, body_html TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),")
needle="""            CREATE INDEX IF NOT EXISTS idx_writings ON writing_documents(firm_id,case_id,status);
            ''')"""
replace="""            CREATE INDEX IF NOT EXISTS idx_writings ON writing_documents(firm_id,case_id,status);
            ''')
            # Additive, backward-compatible migrations for prior local databases.
            for table, column, definition in (
                ('writing_documents','body_html',\"TEXT NOT NULL DEFAULT ''\"),
                ('writing_documents','authority',\"TEXT NOT NULL DEFAULT ''\"),
                ('writing_documents','responsible_attorney',\"TEXT NOT NULL DEFAULT ''\"),
                ('writing_versions','body_html',\"TEXT NOT NULL DEFAULT ''\"),
            ):
                cols={r['name'] for r in c.execute(f'PRAGMA table_info({table})').fetchall()}
                if column not in cols: c.execute(f'ALTER TABLE {table} ADD COLUMN {column} {definition}')"""
if needle not in s: raise SystemExit('schema needle missing')
s=s.replace(needle,replace)
start=s.index('    def create_writing(')
end=s.index('    def list_writings(',start)
new='''    def create_writing(self, title: str, body: str, *, case_id=None, client_id=None, document_type='Escrito', status='Borrador', body_html='', authority='', responsible_attorney='') -> str:
        if not title.strip() or not body.strip(): raise ValueError('El título y el contenido del escrito son obligatorios.')
        if status not in ('Borrador','En revisión','Aprobado','Presentado','Archivado'): raise ValueError('Estado no válido.')
        wid=_id()
        with self.db.connect() as c:
            self._check_links(c,case_id,client_id)
            c.execute('INSERT INTO writing_documents(id,firm_id,case_id,client_id,title,document_type,status,body,body_html,authority,responsible_attorney) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(wid,self.firm_id,case_id,client_id,title.strip(),document_type.strip() or 'Escrito',status,body,body_html or '',authority.strip(),responsible_attorney.strip()))
            c.execute('INSERT INTO writing_versions(id,firm_id,writing_id,version,title,body,body_html) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,wid,1,title.strip(),body,body_html or ''))
            self._audit(c,'writing',wid,'create',title.strip())
        return wid
'''
s=s[:start]+new+s[end:]
start=s.index('    def update_writing(')
end=s.index('    def versions(',start)
new='''    def update_writing(self, writing_id: str, title: str, body: str, status: str, *, case_id=None, client_id=None, body_html=None, authority=None, responsible_attorney=None):
        if not title.strip() or not body.strip(): raise ValueError('El título y el contenido son obligatorios.')
        if status not in ('Borrador','En revisión','Aprobado','Presentado'): raise ValueError('Estado no válido.')
        with self.db.connect() as c:
            row=c.execute('SELECT version,case_id,client_id,body_html,authority,responsible_attorney FROM writing_documents WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,writing_id)).fetchone()
            if not row: raise ValueError('Escrito no encontrado.')
            new_case = row['case_id'] if case_id is None else case_id
            new_client = row['client_id'] if client_id is None else client_id
            self._check_links(c,new_case,new_client)
            html_value = row['body_html'] if body_html is None else body_html
            authority_value = row['authority'] if authority is None else authority.strip()
            attorney_value = row['responsible_attorney'] if responsible_attorney is None else responsible_attorney.strip()
            version=row['version']+1
            c.execute("UPDATE writing_documents SET title=?,body=?,body_html=?,status=?,case_id=?,client_id=?,authority=?,responsible_attorney=?,version=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=?",(title.strip(),body,html_value,status,new_case,new_client,authority_value,attorney_value,version,self.firm_id,writing_id))
            c.execute('INSERT INTO writing_versions(id,firm_id,writing_id,version,title,body,body_html) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,writing_id,version,title.strip(),body,html_value))
            self._audit(c,'writing',writing_id,'update',f'version={version}')
'''
s=s[:start]+new+s[end:]
f.write_text(s)
# Update UI import/initialization/dispatch, rich-text template manager, and IA module.
f=p/'app.py'; s=f.read_text()
s=s.replace('from altior.full_backups import FullBackupService', 'from altior.full_backups import FullBackupService\nfrom altior.templates import TemplateService')
s=s.replace("self.full_backups=FullBackupService(self.db)", "self.full_backups=FullBackupService(self.db); self.templates=TemplateService(self.db,self.firm_id,actor_id='usuario-local-prototipo')")
s=s.replace("('svc','docs','users','settings','billing','signatures','email','whatsapp','judicial','sync','integrations','licensing')", "('svc','docs','users','settings','billing','signatures','email','whatsapp','judicial','sync','integrations','licensing','templates')")
s=s.replace("elif name=='Biblioteca Jurídica': self.legal_library_view()", "elif name=='Biblioteca Jurídica': self.legal_library_view()\n        elif name=='IA Jurídica': self.ai_legal_view()")
s=s.replace("self.buttonbar(self.content,[('Nuevo escrito',self.writing_dialog),('Editar seleccionado',self.edit_writing),('Ver versiones',self.view_writing_versions),('Exportar TXT',self.export_writing)])", "self.buttonbar(self.content,[('Nuevo escrito',self.writing_dialog),('Editar seleccionado',self.edit_writing),('Gestionar plantillas',self.template_manager),('Ver versiones',self.view_writing_versions),('Exportar HTML imprimible',self.export_writing)])")
# Add template manager and local/web legal research before _refresh_writings
anchor='    def _refresh_writings(self):\n'
insert='''    def template_manager(self):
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
            tk.Label(dlg,text='Contenido base',bg=CREAM,fg=DARK).grid(row=2,column=0,sticky='nw',padx=10,pady=5);body=tk.Text(dlg,width=75,height=23,wrap='word');body.grid(row=2,column=1,sticky='nsew',padx=10,pady=5);body.insert('1.0',template['body'] if template else 'SEÑOR/A JUEZ/A DE [UNIDAD JUDICIAL]\\n\\n[Compareciente], dentro del proceso [NÚMERO DE PROCESO], comparezco y expongo:')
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

'''
if anchor not in s: raise SystemExit('writings anchor missing')
s=s.replace(anchor,insert+anchor)
# Replace writing dialog with template-aware rich-text editor and linked metadata.
start=s.index('    def writing_dialog(self, writing=None):')
end=s.index('    def _selected_writing(self):',start)
new='''    def writing_dialog(self, writing=None):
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
                    esc=html.escape(ch).replace('\\n','<br>')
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

'''
s=s[:start]+new+s[end:]
# HTML export: choose HTML and prefer saved rich HTML.
start=s.index('    def export_writing(self):')
end=s.index('    def reports_view(self):',start)
new='''    def export_writing(self):
        wid=self._selected_writing()
        if not wid:return
        try:
            import html
            w=self.docs.get_writing(wid)
            path=filedialog.asksaveasfilename(parent=self,defaultextension='.html',filetypes=[('Documento HTML imprimible','*.html'),('Texto plano','*.txt')],initialfile=w['title']+'.html')
            if not path:return
            if Path(path).suffix.lower()=='.txt':Path(path).write_text(w['title']+'\\n\\n'+w['body'],encoding='utf-8')
            else:
                body_html=w.get('body_html') or '<html><head><meta charset="utf-8"></head><body><pre>'+html.escape(w['body'])+'</pre></body></html>'
                Path(path).write_text(body_html,encoding='utf-8')
            messagebox.showinfo('Exportado','Documento exportado. Abre el HTML en el navegador para imprimir o guardar como PDF.',parent=self)
        except Exception as e:messagebox.showerror('Error',str(e))

'''
s=s[:start]+new+s[end:]
f.write_text(s)

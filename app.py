import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import threading
import queue
import time
import cv2
from PIL import Image, ImageTk
from reconhecimento import AgentePercepcao, AgenteDescricao
from voz import AgenteVoz

BASE = Path(__file__).resolve().parent
TITULO = 'AlémDoOlhar: Sistema de Assistência Visual Inteligente para Pessoas com Deficiência Visual utilizando Redes Neurais YOLO.'

class Aplicacao:
    def __init__(self, raiz):
        self.raiz = raiz
        raiz.title(TITULO)
        raiz.geometry('1100x740')
        raiz.minsize(850, 620)
        raiz.configure(bg='#edf3f5')
        self.eventos = queue.Queue()
        self.frames = queue.Queue(maxsize=1)
        self.parar = threading.Event()
        self.worker = None
        self.modelo = None
        self.objetos = []
        self.ultima_leitura = 0
        self.ultima_fala = 0
        self.assinatura_falada = None
        self.candidata = None
        self.estabilidade = 0
        self.ativo = False
        self.foto = None
        self.status = tk.StringVar(value='Câmera desligada')
        self.audio_status = tk.StringVar(value='Verificando voz do Windows...')
        self.descricao = tk.StringVar(value='Ative a câmera para começar.')
        self.audio = tk.BooleanVar(value=True)
        self.automatico = tk.BooleanVar(value=True)
        self.camera = tk.StringVar(value='0')
        self.voz = AgenteVoz(lambda msg: self.eventos.put(('voz', msg)))
        self.voz.habilitado.set()
        self.interface()
        raiz.protocol('WM_DELETE_WINDOW', self.fechar)
        raiz.after(40, self.atualizar)

    def interface(self):
        estilo = ttk.Style()
        estilo.theme_use('clam')
        estilo.configure('TButton', font=('Segoe UI', 11), padding=10)
        estilo.configure('TCheckbutton', font=('Segoe UI', 11), background='#edf3f5')
        cab = tk.Frame(self.raiz, bg='#123544', padx=24, pady=15)
        cab.pack(fill='x')
        tk.Label(cab, text='AlémDoOlhar', font=('Segoe UI', 28, 'bold'), fg='white', bg='#123544').pack(anchor='w')
        tk.Label(cab, text='Porque perceber o mundo vai além de enxergá-lo.', font=('Segoe UI', 12), fg='#c9e8e5', bg='#123544').pack(anchor='w')
        barra = tk.Frame(self.raiz, bg='#edf3f5', padx=18, pady=12)
        barra.pack(fill='x')
        self.botao = ttk.Button(barra, text='Ativar câmera', command=self.alternar)
        self.botao.pack(side='left', padx=(0,8))
        ttk.Label(barra, text='Câmera:').pack(side='left')
        self.seletor = ttk.Combobox(barra, textvariable=self.camera, values=('0','1','2','3'), state='readonly', width=3)
        self.seletor.pack(side='left', padx=8)
        ttk.Checkbutton(barra, text='Voz ativada', variable=self.audio, command=self.alternar_audio).pack(side='left', padx=8)
        ttk.Checkbutton(barra, text='Descrição automática', variable=self.automatico).pack(side='left', padx=8)
        ttk.Button(barra, text='Testar voz', command=self.testar_voz).pack(side='right')
        corpo = tk.Frame(self.raiz, bg='#edf3f5', padx=18)
        corpo.pack(fill='both', expand=True)
        corpo.columnconfigure(0, weight=3, minsize=400)
        corpo.columnconfigure(1, weight=2, minsize=290)
        corpo.rowconfigure(0, weight=1)
        self.video = tk.Label(corpo, bg='#16232d', fg='white', text='Câmera desligada', font=('Segoe UI', 18))
        self.video.grid(row=0,column=0,sticky='nsew',padx=(0,12))
        painel = tk.Frame(corpo, bg='white', padx=14, pady=12)
        painel.grid(row=0,column=1,sticky='nsew')
        tk.Label(painel, text='O que estou vendo?', font=('Segoe UI', 16,'bold'), bg='white', fg='#123544').pack(anchor='w')
        tk.Label(painel, textvariable=self.descricao, wraplength=290, justify='left', bg='white', fg='#123544', font=('Segoe UI',12)).pack(fill='x', pady=12)
        ttk.Button(painel, text='Descrever agora (Espaço)', command=self.descrever).pack(fill='x', pady=(0,10))
        self.lista = ttk.Treeview(painel, columns=('objeto','conf'), show='headings', height=7)
        self.lista.heading('objeto', text='Objeto / posição')
        self.lista.heading('conf', text='Conf.')
        self.lista.column('objeto',width=210)
        self.lista.column('conf',width=65,anchor='center')
        self.lista.pack(fill='both',expand=True)
        rodape = tk.Frame(self.raiz,bg='#edf3f5',padx=18,pady=10)
        rodape.pack(fill='x')
        tk.Label(rodape,textvariable=self.status,bg='#edf3f5',fg='#123544',font=('Segoe UI',11,'bold')).pack(anchor='w')
        tk.Label(rodape,textvariable=self.audio_status,bg='#edf3f5',wraplength=800,justify='left').pack(anchor='w')
        tk.Label(rodape,text='Protótipo acadêmico • YOLO11n / COCO • Não substitui recursos de mobilidade ou segurança.',bg='#edf3f5',fg='#415766').pack(anchor='w')
        self.raiz.bind('<F2>',lambda e:self.alternar())
        self.raiz.bind('<space>',self.atalho_descrever)

    def atalho_descrever(self, evento):
        if evento.widget in (self.raiz, self.video, self.lista):
            self.descrever()
            return 'break'

    def alternar_audio(self):
        if self.audio.get(): self.voz.habilitado.set()
        else:
            self.voz.habilitado.clear()
            self.voz.limpar()

    def testar_voz(self):
        if not self.voz.pronto:
            messagebox.showinfo('Voz',self.audio_status.get())
        elif self.audio.get(): self.voz.falar('Olá! Eu sou a voz do Além do Olhar.')
        else: messagebox.showinfo('Voz','Ative a voz primeiro.')

    def alternar(self):
        if self.ativo:
            self.parar.set()
            self.ativo = False
            self.voz.cancelar()
            self.botao.configure(state='disabled',text='Desligando...')
            self.limpar_tela()
            return
        if self.worker and self.worker.is_alive(): return
        self.parar.clear()
        try: self.frames.get_nowait()
        except queue.Empty: pass
        self.ativo = True
        self.botao.configure(text='Desativar câmera')
        self.seletor.configure(state='disabled')
        self.status.set('Carregando YOLO e abrindo câmera...')
        self.worker = threading.Thread(target=self.reconhecer,args=(int(self.camera.get()),),daemon=True)
        self.worker.start()

    def reconhecer(self, indice):
        captura = None
        try:
            if self.modelo is None: self.modelo = AgentePercepcao(BASE/'yolo11n.pt')
            if self.parar.is_set(): return
            captura = cv2.VideoCapture(indice)
            if not captura.isOpened(): raise RuntimeError('Não consegui abrir a câmera. Verifique as permissões ou escolha outro índice.')
            captura.set(cv2.CAP_PROP_FRAME_WIDTH,640)
            captura.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            self.eventos.put(('status','Câmera ativa • reconhecimento em tempo real'))
            while not self.parar.is_set():
                ok, quadro = captura.read()
                if not ok: raise RuntimeError('A câmera deixou de fornecer imagens.')
                objetos = self.modelo.reconhecer(quadro)
                for o in objetos:
                    x1,y1,x2,y2 = o.caixa
                    cv2.rectangle(quadro,(x1,y1),(x2,y2),(80,230,170),2)
                    # OpenCV usa fonte ASCII; a lista lateral mantém os acentos.
                    import unicodedata
                    rotulo = unicodedata.normalize('NFKD',o.nome).encode('ascii','ignore').decode()
                    cv2.putText(quadro,f'{rotulo} {o.confianca:.0%}',(x1,max(18,y1-6)),cv2.FONT_HERSHEY_SIMPLEX,.55,(80,230,170),2)
                try: self.frames.get_nowait()
                except queue.Empty: pass
                self.frames.put_nowait((quadro,objetos,time.monotonic()))
        except Exception as erro: self.eventos.put(('erro',str(erro)))
        finally:
            if captura is not None: captura.release()
            self.eventos.put(('fim',None))

    def limpar_tela(self):
        self.objetos=[]
        self.ultima_leitura=0
        self.candidata=None
        self.estabilidade=0
        self.assinatura_falada=None
        self.ultima_fala=0
        self.video.configure(image='',text='Câmera desligada')
        self.foto=None
        self.descricao.set('Ative a câmera para começar.')
        self.lista.delete(*self.lista.get_children())

    def descrever(self):
        if not self.ativo or time.monotonic()-self.ultima_leitura>3:
            self.descricao.set('Aguarde uma imagem atual da câmera.')
            return
        texto=AgenteDescricao.descrever(self.objetos)
        self.descricao.set(texto)
        self.voz.falar(texto)
        self.ultima_fala=time.monotonic()
        self.assinatura_falada=AgenteDescricao.assinatura(self.objetos)

    def atualizar(self):
        try:
            while True:
                tipo,valor=self.eventos.get_nowait()
                if tipo=='voz': self.audio_status.set(valor)
                elif tipo=='status' and self.ativo: self.status.set(valor)
                elif tipo=='erro': messagebox.showerror('Reconhecimento',valor)
                elif tipo=='fim':
                    self.voz.cancelar()
                    self.ativo=False
                    self.limpar_tela()
                    self.status.set('Câmera desligada')
                    self.botao.configure(state='normal',text='Ativar câmera')
                    self.seletor.configure(state='readonly')
        except queue.Empty: pass
        try:
            quadro,objetos,instante=self.frames.get_nowait()
            if self.ativo:
                self.objetos=objetos
                self.ultima_leitura=instante
                imagem=Image.fromarray(cv2.cvtColor(quadro,cv2.COLOR_BGR2RGB))
                imagem.thumbnail((max(100,self.video.winfo_width()),max(100,self.video.winfo_height())))
                self.foto=ImageTk.PhotoImage(imagem)
                self.video.configure(image=self.foto,text='')
                self.lista.delete(*self.lista.get_children())
                for o in objetos: self.lista.insert('', 'end',values=(f'{o.nome} / {o.posicao}',f'{o.confianca:.0%}'))
                assinatura=AgenteDescricao.assinatura(objetos)
                if assinatura==self.candidata: self.estabilidade+=1
                else: self.candidata=assinatura; self.estabilidade=1
                if self.estabilidade>=3:
                    self.descricao.set(AgenteDescricao.descrever(objetos))
                    if self.automatico.get() and self.audio.get() and self.voz.pronto and assinatura!=self.assinatura_falada and time.monotonic()-self.ultima_fala>=6:
                        self.descrever()
        except queue.Empty: pass
        self.raiz.after(40,self.atualizar)

    def fechar(self):
        self.parar.set()
        self.voz.habilitado.clear()
        self.voz.encerrar.set()
        self.raiz.destroy()

if __name__=='__main__':
    raiz=tk.Tk()
    Aplicacao(raiz)
    raiz.mainloop()

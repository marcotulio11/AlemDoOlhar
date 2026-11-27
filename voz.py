import queue
import threading
import platform

class AgenteVoz:
    """Voz local do Windows. Não usa a internet nem troca para voz masculina."""
    def __init__(self, avisar):
        self.avisar = avisar
        self.fila = queue.Queue(maxsize=1)
        self.habilitado = threading.Event()
        self.encerrar = threading.Event()
        self.interromper = threading.Event()
        self.pronto = False
        self.thread = threading.Thread(target=self._executar, daemon=True)
        self.thread.start()

    def limpar(self):
        try:
            while True: self.fila.get_nowait()
        except queue.Empty: pass

    def cancelar(self):
        self.limpar()
        self.interromper.set()

    def falar(self, texto):
        if self.pronto and self.habilitado.is_set():
            self.limpar()
            self.fila.put_nowait(texto)

    def _executar(self):
        if platform.system() != 'Windows':
            self.avisar('Voz local disponível nesta versão apenas no Windows.')
            return
        try:
            import win32com.client
            import pythoncom
            pythoncom.CoInitialize()
            try:
                voz = win32com.client.Dispatch('SAPI.SpVoice')
                candidatas = list(voz.GetVoices('Language=416;Gender=Female'))
                if not candidatas:
                    self.avisar('Instale uma voz feminina pt-BR compatível com SAPI (ex.: Maria).')
                    return
                voz.Voice = candidatas[0]
                voz.Rate = -1
                self.pronto = True
                self.avisar('Voz feminina em português pronta.')
                while not self.encerrar.is_set():
                    try: texto = self.fila.get(timeout=.1)
                    except queue.Empty: continue
                    if not self.habilitado.is_set(): continue
                    self.interromper.clear()
                    voz.Speak(texto, 1)
                    while not voz.WaitUntilDone(100):
                        if not self.habilitado.is_set() or self.encerrar.is_set() or self.interromper.is_set():
                            voz.Speak('', 3)
                            break
            finally:
                pythoncom.CoUninitialize()
        except Exception as erro:
            self.avisar(f'Áudio indisponível: {erro}')
        finally:
            self.pronto = False

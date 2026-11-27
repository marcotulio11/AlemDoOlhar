from collections import Counter
from dataclasses import dataclass

# Classes do conjunto COCO, com nomes em português.
NOMES = {'person':'pessoa','bicycle':'bicicleta','car':'carro','motorcycle':'motocicleta','airplane':'avião','bus':'ônibus','train':'trem','truck':'caminhão','boat':'barco','traffic light':'semáforo','fire hydrant':'hidrante','stop sign':'placa de pare','parking meter':'parquímetro','bench':'banco','bird':'pássaro','cat':'gato','dog':'cachorro','horse':'cavalo','sheep':'ovelha','cow':'vaca','elephant':'elefante','bear':'urso','zebra':'zebra','giraffe':'girafa','backpack':'mochila','umbrella':'guarda-chuva','handbag':'bolsa','tie':'gravata','suitcase':'mala','frisbee':'disco','skis':'esquis','snowboard':'prancha de neve','sports ball':'bola','kite':'pipa','baseball bat':'taco','baseball glove':'luva de beisebol','skateboard':'skate','surfboard':'prancha de surfe','tennis racket':'raquete','bottle':'garrafa','wine glass':'taça','cup':'copo ou xícara','fork':'garfo','knife':'faca','spoon':'colher','bowl':'tigela','banana':'banana','apple':'maçã','sandwich':'sanduíche','orange':'laranja','broccoli':'brócolis','carrot':'cenoura','hot dog':'cachorro-quente','pizza':'pizza','donut':'rosquinha','cake':'bolo','chair':'cadeira','couch':'sofá','potted plant':'vaso de planta','bed':'cama','dining table':'mesa','toilet':'vaso sanitário','tv':'televisão','laptop':'notebook','mouse':'mouse','remote':'controle remoto','keyboard':'teclado','cell phone':'celular','microwave':'micro-ondas','oven':'forno','toaster':'torradeira','sink':'pia','refrigerator':'geladeira','book':'livro','clock':'relógio','vase':'vaso','scissors':'tesoura','teddy bear':'urso de pelúcia','hair drier':'secador de cabelo','toothbrush':'escova de dentes'}

@dataclass(frozen=True)
class Deteccao:
    nome: str
    confianca: float
    caixa: tuple
    posicao: str

def posicao(caixa, largura):
    centro = (caixa[0] + caixa[2]) / 2 / largura
    return 'à esquerda' if centro < 1/3 else 'à direita' if centro > 2/3 else 'ao centro'

class AgentePercepcao:
    def __init__(self, caminho):
        from ultralytics import YOLO
        self.modelo = YOLO(str(caminho))

    def reconhecer(self, quadro):
        resultado = self.modelo.predict(quadro, imgsz=640, conf=0.55, iou=0.5, device='cpu', verbose=False)[0]
        objetos = []
        for caixa in resultado.boxes:
            nome = resultado.names[int(caixa.cls.item())]
            if nome not in NOMES:
                continue
            coordenadas = tuple(int(v) for v in caixa.xyxy[0].tolist())
            objetos.append(Deteccao(NOMES[nome], float(caixa.conf.item()), coordenadas, posicao(coordenadas, quadro.shape[1])))
        return objetos

class AgenteDescricao:
    @staticmethod
    def assinatura(objetos):
        return tuple(sorted(Counter((o.nome, o.posicao) for o in objetos).items()))

    @staticmethod
    def descrever(objetos):
        if not objetos:
            return 'Não identifiquei objetos com confiança suficiente neste momento.'
        grupos = Counter((o.nome, o.posicao) for o in objetos)
        partes = [f'{nome}, {local}' if n == 1 else f'{n} objetos do tipo {nome}, {local}' for (nome, local), n in grupos.items()]
        return 'Na imagem, identifiquei: ' + '; '.join(partes) + '.'

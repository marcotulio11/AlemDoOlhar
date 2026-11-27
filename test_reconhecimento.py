import unittest
from reconhecimento import Deteccao, AgenteDescricao, posicao, NOMES

class Testes(unittest.TestCase):
    def test_posicoes(self):
        self.assertEqual(posicao((0,0,100,100),600),'à esquerda')
        self.assertEqual(posicao((250,0,350,100),600),'ao centro')
        self.assertEqual(posicao((500,0,600,100),600),'à direita')
    def test_vazio(self):
        self.assertIn('Não identifiquei',AgenteDescricao.descrever([]))
    def test_contagem(self):
        o=Deteccao('garrafa',.9,(0,0,20,20),'à esquerda')
        self.assertIn('2 objetos do tipo garrafa',AgenteDescricao.descrever([o,o]))
    def test_ordem(self):
        a=Deteccao('copo',.8,(0,0,20,20),'à esquerda')
        b=Deteccao('livro',.9,(0,0,20,20),'à direita')
        self.assertEqual(AgenteDescricao.assinatura([a,b]),AgenteDescricao.assinatura([b,a]))
    def test_classes(self):
        self.assertEqual(len(NOMES),80)

if __name__=='__main__': unittest.main()

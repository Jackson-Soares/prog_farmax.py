from PySide6.QtWidgets import QWidget, QVBoxLayout, QTabWidget
from aba_produtos import AbaProdutos
from lista_produtos import ListaProdutos
 
 
class TelaProdutos(QWidget):
    def __init__(self):
        super().__init__()
 
        self.cadastro = AbaProdutos()
        self.consulta = ListaProdutos()
 
        self.abas = QTabWidget()
        self.abas.addTab(self.cadastro, "Cadastrar")
        self.abas.addTab(self.consulta, "Consultar / Excluir")
        self.abas.currentChanged.connect(self.ao_trocar_aba)
 
        self.consulta.editar_solicitado.connect(self.iniciar_edicao)
        self.cadastro.edicao_encerrada.connect(self.voltar_para_lista)
 
        layout = QVBoxLayout(self)
        layout.addWidget(self.abas)
 
    def ao_trocar_aba(self, indice):
        if self.abas.widget(indice) is self.consulta:
            self.consulta.carregar()
 
    def iniciar_edicao(self, codigo):
        if self.cadastro.carregar_para_edicao(codigo):
            self.abas.setCurrentWidget(self.cadastro)
 
    def voltar_para_lista(self):
        self.abas.setCurrentWidget(self.consulta)

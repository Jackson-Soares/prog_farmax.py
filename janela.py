import sys
from tela_produtos import TelaProdutos
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QLabel, QVBoxLayout
)
 
 
class JanelaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FarmaX - Sistema de Vendas")
        self.resize(900, 600)
 
        abas = QTabWidget()
        abas.addTab(self.criar_aba_vazia("Painel"), "Painel")
        abas.addTab(TelaProdutos(), "Produtos")
        abas.addTab(self.criar_aba_vazia("Clientes"), "Clientes")
        abas.addTab(self.criar_aba_vazia("Vendas"), "Vendas")
        abas.addTab(self.criar_aba_vazia("Contas"), "Contas")
 
        self.setCentralWidget(abas)
 
    def criar_aba_vazia(self, nome):
        aba = QWidget()
        layout = QVBoxLayout(aba)
        layout.addWidget(QLabel(f"Aqui ficará a aba {nome}"))
        return aba
 
 
app = QApplication(sys.argv)
janela = JanelaPrincipal()
janela.showMaximized()
sys.exit(app.exec())

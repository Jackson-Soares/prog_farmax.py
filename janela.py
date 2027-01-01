import sys
from tela_vendas import TelaVendas
from tela_produtos import TelaProdutos
from lista_produtos import ListaProdutos
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QLabel, QVBoxLayout
)
from tela_contas import TelaContas
from tela_clientes import TelaClientes
from tela_painel import TelaPainel




ESTILO_FARMAX = """
QMainWindow, QWidget {
    background-color: #FFFFFF;
    color: #1E293B;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}
QTabWidget::pane {
    border: 1px solid #CBD5E1;
    background-color: #FFFFFF;
}
QTabBar::tab {
    background-color: #F1F5F9;
    color: #0D47A1;
    padding: 8px 18px;
    border: 1px solid #CBD5E1;
    border-bottom: none;
    font-weight: bold;
}
QTabBar::tab:selected {
    background-color: #0D47A1;
    color: #FFFFFF;
    border-top: 3px solid #FBC02D; /* Detalhe em amarelo na aba ativa */
}
QLineEdit, QTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #94A3B8;
    border-radius: 4px;
    padding: 5px;
}
QLineEdit:focus, QTextEdit:focus {
    border: 2px solid #0D47A1;
}
QPushButton {
    background-color: #0D47A1;
    color: #FFFFFF;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #1565C0;
    border-bottom: 3px solid #FBC02D; /* Destaque amarelo ao passar o mouse */
}
QHeaderView::section {
    background-color: #0D47A1;
    color: #FFFFFF;
    padding: 6px;
    font-weight: bold;
    border: none;
}
QTableWidget {
    gridline-color: #E2E8F0;
    selection-background-color: #FFF9C4; /* Amarelo claro na linha selecionada */
    selection-color: #0D47A1;
}
"""
 
class JanelaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FarmaX - Sistema de Vendas")
        self.resize(900, 600)
 
        abas = QTabWidget()

        self.tela_produtos = TelaProdutos()
        self.tela_vendas = TelaVendas()
        lista = self.tela_produtos.findChild(ListaProdutos)
        if lista:
            self.tela_vendas.venda_concluida.connect(lista.carregar)


        self.tela_painel = TelaPainel()
        abas.insertTab(0, self.tela_painel, "Painel")  # Ou substitua a linha addTab("Painel")
        abas.setCurrentIndex(0)

        # Atalhos dos botões do Painel
        self.tela_painel.ir_para_vendas.connect(lambda: abas.setCurrentWidget(self.tela_vendas))
        self.tela_painel.ir_para_produtos.connect(lambda: abas.setCurrentWidget(self.tela_produtos))
        self.tela_painel.ir_para_clientes.connect(lambda: abas.setCurrentWidget(self.tela_clientes))

        # Atualiza os alertas do Painel sempre que uma venda concluir ou ao clicar na aba Painel
        self.tela_vendas.venda_concluida.connect(self.tela_painel.atualizar)
        abas.currentChanged.connect(lambda idx: self.tela_painel.atualizar() if idx == 0 else None)

        abas.addTab(self.tela_produtos, "Produtos")
        self.tela_clientes = TelaClientes()
        self.tela_vendas.venda_concluida.connect(self.tela_clientes.carregar)
        abas.addTab(self.tela_clientes, "Clientes")
        abas.addTab(self.tela_vendas, "Vendas")
        self.tela_contas = TelaContas()
        self.tela_vendas.venda_concluida.connect(self.tela_contas.atualizar_resumo)
        abas.addTab(self.tela_contas, "Contas")
        self.setCentralWidget(abas)
        self.tela_clientes.cliente_alterado.connect(self.tela_vendas.atualizar_lista_clientes)

 
    def criar_aba_vazia(self, nome):
        aba = QWidget()
        layout = QVBoxLayout(aba)
        layout.addWidget(QLabel(f"Aqui ficará a aba {nome}"))
        return aba
 
 
app = QApplication(sys.argv)
app.setStyleSheet(ESTILO_FARMAX)
janela = JanelaPrincipal()
janela.showMaximized()
sys.exit(app.exec())


# python -m PyInstaller --clean -y FarmaX.spec

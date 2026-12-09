from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLineEdit, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QHeaderView, QPushButton, QMessageBox
)
from sqlalchemy import select, or_
from banco import Sessao, Produto
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QHeaderView, QPushButton, QMessageBox
)
from PySide6.QtCore import Signal

 
COLUNAS = ["Código", "Descrição", "Validade", "Preço", "Estoque",
           "Indicação", "Posologia", "Contraindicações"]
LARGURAS = [150, 320, 100, 100, 100, 200, 280, 280]
 
 
class ListaProdutos(QWidget):
    editar_solicitado = Signal(str) # O (str) significa que este aviso leva uma informação junto, 
                                    # um texto: o código do produto escolhido.
    def __init__(self):
        super().__init__()
 
        # --- Campo de busca ---
        self.campo_busca = QLineEdit()
        self.campo_busca.setPlaceholderText("Buscar por código ou descrição...")
        self.campo_busca.textChanged.connect(self.carregar)
 
        # --- Tabela ---
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(len(COLUNAS))
        self.tabela.setHorizontalHeaderLabels(COLUNAS)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        cabecalho = self.tabela.horizontalHeader()
        cabecalho.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        cabecalho.setStretchLastSection(True)
        for coluna, largura in enumerate(LARGURAS):
            self.tabela.setColumnWidth(coluna, largura)
        self.tabela.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
 
        # --- Botão de excluir ---
        botao_editar = QPushButton("Editar produto selecionado")
        botao_editar.clicked.connect(self.editar)
        self.tabela.cellDoubleClicked.connect(self.editar)
    # A linha do cellDoubleClicked faz o duplo clique em uma linha da tabela ter o mesmo efeito do botão Editar
        
        botao_excluir = QPushButton("Excluir produto selecionado")
        botao_excluir.clicked.connect(self.excluir)

 
        layout = QVBoxLayout(self)
        layout.addWidget(self.campo_busca)
        layout.addWidget(self.tabela)
        botoes = QHBoxLayout()
        botoes.addWidget(botao_editar)
        botoes.addWidget(botao_excluir)
        layout.addLayout(botoes)

 
        self.carregar()
 
    def carregar(self):
        busca = self.campo_busca.text().strip()
 
        consulta = select(Produto).order_by(Produto.descricao)
        if busca:
            consulta = consulta.where(or_(
                Produto.codigo.contains(busca),
                Produto.descricao.ilike(f"%{busca}%"),
            ))
 
        with Sessao() as sessao:
            produtos = sessao.scalars(consulta).all()
 
            self.tabela.setRowCount(len(produtos))
            for linha, produto in enumerate(produtos):
                valores = [
                    produto.codigo,
                    produto.descricao,
                    produto.validade,
                    f"{produto.preco:.2f}".replace(".", ","),
                    str(produto.estoque),
                    produto.indicacao,
                    produto.posologia,
                    produto.contraindicacao,
                ]
                for coluna, valor in enumerate(valores):
                    item = QTableWidgetItem(valor)
                    item.setToolTip(valor)
                    self.tabela.setItem(linha, coluna, item)

    '''A função abaixo descobre qual linha está selecionada, lê o código (coluna 0) e dispara o aviso editar_solicitado levando o código.
      A lista não sabe o que vai acontecer depois: só avisa. Quem decide o que fazer é a TelaProdutos.'''
    
    def editar(self):
        linha = self.tabela.currentRow()
        item_codigo = self.tabela.item(linha, 0)
        if linha < 0 or item_codigo is None:
            QMessageBox.warning(self, "Atenção", "Selecione um produto na tabela.")
            return
 
        self.editar_solicitado.emit(item_codigo.text())

    def excluir(self):
        linha = self.tabela.currentRow()
        item_codigo = self.tabela.item(linha, 0)
        item_descricao = self.tabela.item(linha, 1)
        if linha < 0 or item_codigo is None or item_descricao is None:
            QMessageBox.warning(self, "Atenção", "Selecione um produto na tabela.")
            return

        codigo = item_codigo.text()
        descricao = item_descricao.text()
        caixa = QMessageBox(self)
        caixa.setIcon(QMessageBox.Icon.Question)
        caixa.setWindowTitle("Confirmar exclusão")
        caixa.setText(f"Excluir o produto \"{descricao}\"?\nEssa ação não pode ser desfeita.")
        botao_sim = caixa.addButton("Sim, excluir", QMessageBox.ButtonRole.YesRole)
        botao_cancelar = caixa.addButton("Cancelar", QMessageBox.ButtonRole.NoRole)
        caixa.setDefaultButton(botao_cancelar)
        caixa.exec()
 
        if caixa.clickedButton() != botao_sim:
            return
 
        with Sessao() as sessao:
            produto = sessao.get(Produto, codigo)
            if produto:
                sessao.delete(produto)
                sessao.commit()
 
        self.carregar()

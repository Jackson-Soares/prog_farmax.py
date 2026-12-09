from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLineEdit, QTextEdit,
    QPushButton, QMessageBox
)
from sqlalchemy.exc import IntegrityError
from banco import Sessao, Produto
from PySide6.QtGui import QIntValidator, QRegularExpressionValidator
from PySide6.QtCore import QRegularExpression
from PySide6.QtCore import QRegularExpression, Qt, Signal
from datetime import datetime

class BotaoEnter(QPushButton):
    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        else:
            super().keyPressEvent(evento)
 
 
class AbaProdutos(QWidget):
    edicao_encerrada = Signal() #Essa linha avisa "terminei a edição"
    def __init__(self):
        super().__init__()
        self.codigo_em_edicao = None #não estamos editando nada, está em modo cadastro
 
        # --- Os campos do formulário ---
        self.campo_codigo = QLineEdit()
        self.campo_descricao = QLineEdit()
        self.campo_validade = QLineEdit()
        self.campo_validade.setPlaceholderText("dd/mm/aaaa")
        self.campo_preco = QLineEdit()
        self.campo_estoque = QLineEdit()
        self.campo_indicacao = QTextEdit()
        self.campo_posologia = QTextEdit()
        self.campo_contraindicacao = QTextEdit()
        self.campo_codigo.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d{0,20}")))
        self.campo_estoque.setValidator(QIntValidator(0, 999999))
 
        for campo in (self.campo_indicacao, self.campo_posologia,
                      self.campo_contraindicacao):
            campo.setMaximumHeight(70)
            campo.setTabChangesFocus(True)

        # --- Enter passa para o próximo campo ---
        self.campo_codigo.returnPressed.connect(self.campo_descricao.setFocus)
        self.campo_descricao.returnPressed.connect(self.campo_validade.setFocus)
        self.campo_validade.returnPressed.connect(self.campo_preco.setFocus)
        self.campo_preco.returnPressed.connect(self.campo_estoque.setFocus)
        self.campo_estoque.returnPressed.connect(self.campo_indicacao.setFocus)  
                

        # --- A arrumação: rótulo à esquerda, campo à direita ---
        formulario = QFormLayout()
        formulario.addRow("Código de barras:", self.campo_codigo)
        formulario.addRow("Descrição:", self.campo_descricao)
        formulario.addRow("Validade:", self.campo_validade)
        formulario.addRow("Preço:", self.campo_preco)
        formulario.addRow("Estoque:", self.campo_estoque)
        formulario.addRow("Indicação:", self.campo_indicacao)
        formulario.addRow("Posologia:", self.campo_posologia)
        formulario.addRow("Contraindicações:", self.campo_contraindicacao)
 
        # --- O botão ---
        self.botao = BotaoEnter("Cadastrar")
        self.botao.clicked.connect(self.cadastrar)
        self.botao_cancelar = QPushButton("Cancelar edição")
        self.botao_cancelar.clicked.connect(self.sair_da_edicao)
        self.botao_cancelar.hide()

 
        layout = QVBoxLayout(self)
        layout.addLayout(formulario)
        layout.addWidget(self.botao)
        layout.addWidget(self.botao_cancelar)

        layout.addStretch()
 
    def cadastrar(self):
        codigo = self.campo_codigo.text().strip()
        descricao = self.campo_descricao.text().strip()
 
        if not codigo or not descricao:
            QMessageBox.warning(self, "Atenção",
                                "Código e descrição são obrigatórios.")
            return
 
        try:
            preco = float(self.campo_preco.text().replace(",", "."))
        except ValueError:
            QMessageBox.warning(self, "Atenção", "Preço inválido. Use apenas números.")
            return
 
        try:
            estoque = int(self.campo_estoque.text())
        except ValueError:
            QMessageBox.warning(self, "Atenção", "Estoque inválido. Use números inteiros.")
            return
 
        if preco < 0 or estoque < 0:
            QMessageBox.warning(self, "Atenção", "Preço e estoque não podem ser negativos.")
            return

        validade = self.campo_validade.text()
        try:
            datetime.strptime(validade, "%d/%m/%Y")
        except ValueError:
            QMessageBox.warning(self, "Atenção",
                                "Validade inválida. Use uma data real no formato dd/mm/aaaa.")
            return
        
        if self.codigo_em_edicao:
            self.salvar_edicao(descricao, validade, preco, estoque)
            return

        produto = Produto(
            codigo=codigo,
            descricao=descricao,
            validade=validade,
            preco=preco,
            estoque=estoque,
            indicacao=self.campo_indicacao.toPlainText().strip(),
            posologia=self.campo_posologia.toPlainText().strip(),
            contraindicacao=self.campo_contraindicacao.toPlainText().strip(),
        )
 
        with Sessao() as sessao:
            sessao.add(produto)
            try:
                sessao.commit()
            except IntegrityError:
                sessao.rollback()
                QMessageBox.warning(self, "Atenção",
                                    "Já existe um produto com este código.")
                return
 
        QMessageBox.information(self, "Sucesso", "Produto cadastrado com sucesso!")
        self.limpar_campos()
 
    def limpar_campos(self):
        for campo in (self.campo_codigo, self.campo_descricao, self.campo_validade,
                      self.campo_preco, self.campo_estoque, self.campo_indicacao,
                      self.campo_posologia, self.campo_contraindicacao):
            campo.clear()
        self.campo_codigo.setFocus()


    def carregar_para_edicao(self, codigo):
        with Sessao() as sessao:
            produto = sessao.get(Produto, codigo)
            if produto is None:
                QMessageBox.warning(self, "Atenção", "Produto não encontrado.")
                return False
 
            self.campo_codigo.setText(produto.codigo)
            self.campo_descricao.setText(produto.descricao)
            self.campo_validade.setText(produto.validade)
            self.campo_preco.setText(f"{produto.preco:.2f}".replace(".", ","))
            self.campo_estoque.setText(str(produto.estoque))
            self.campo_indicacao.setPlainText(produto.indicacao)
            self.campo_posologia.setPlainText(produto.posologia)
            self.campo_contraindicacao.setPlainText(produto.contraindicacao)
 
        self.codigo_em_edicao = codigo
        self.campo_codigo.setReadOnly(True)
        self.botao.setText("Salvar alterações")
        self.botao_cancelar.show()
        self.campo_descricao.setFocus()
        return True

    def salvar_edicao(self, descricao, validade, preco, estoque):
        with Sessao() as sessao:
            produto = sessao.get(Produto, self.codigo_em_edicao)
            if produto is None:
                QMessageBox.warning(self, "Atenção", "Este produto não existe mais.")
                self.sair_da_edicao()
                return
 
            produto.descricao = descricao
            produto.validade = validade
            produto.preco = preco
            produto.estoque = estoque
            produto.indicacao = self.campo_indicacao.toPlainText().strip()
            produto.posologia = self.campo_posologia.toPlainText().strip()
            produto.contraindicacao = self.campo_contraindicacao.toPlainText().strip()
            sessao.commit()
 
        QMessageBox.information(self, "Sucesso", "Produto atualizado com sucesso!")
        self.sair_da_edicao()
 
    def sair_da_edicao(self):
        self.codigo_em_edicao = None
        self.campo_codigo.setReadOnly(False)
        self.botao.setText("Cadastrar")
        self.botao_cancelar.hide()
        self.limpar_campos()
        self.edicao_encerrada.emit()


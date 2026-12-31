from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QTextEdit,
    QPushButton, QMessageBox, QLabel
)
from sqlalchemy.exc import IntegrityError
from banco import Sessao, Produto
from PySide6.QtGui import QIntValidator, QRegularExpressionValidator
from PySide6.QtCore import QRegularExpression, Qt, Signal
from datetime import datetime

class BotaoEnter(QPushButton):
    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        else:
            super().keyPressEvent(evento)

class AbaProdutos(QWidget):
    edicao_encerrada = Signal()

    def __init__(self):
        super().__init__()
        self.codigo_em_edicao = None

        # --- Campos do formulário ---
        self.campo_codigo = QLineEdit()
        self.campo_codigo.setMaximumWidth(180)
        self.campo_codigo.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d{0,20}")))

        self.campo_marca = QLineEdit()
        self.campo_marca.setPlaceholderText("Ex: Medley, EMS, Neo Química...")

        self.campo_descricao = QLineEdit()

        self.campo_validade = QLineEdit()
        self.campo_validade.setPlaceholderText("dd/mm/aaaa")
        self.campo_validade.setMaximumWidth(110)

        self.campo_estoque = QLineEdit()
        self.campo_estoque.setMaximumWidth(100)
        self.campo_estoque.setValidator(QIntValidator(0, 999999))

        self.campo_localizacao = QLineEdit()
        self.campo_localizacao.setPlaceholderText("Ex: Prat. A2, Balcão 1...")
        self.campo_localizacao.setMaximumWidth(180)

        self.campo_custo = QLineEdit()
        self.campo_custo.setPlaceholderText("0,00")
        self.campo_custo.setMaximumWidth(110)

        self.campo_porcentagem = QLineEdit()
        self.campo_porcentagem.setPlaceholderText("0,0")
        self.campo_porcentagem.setMaximumWidth(80)

        self.campo_preco = QLineEdit()
        self.campo_preco.setPlaceholderText("0,00")
        self.campo_preco.setMaximumWidth(110)

        self.campo_indicacao = QTextEdit()
        self.campo_posologia = QTextEdit()
        self.campo_contraindicacao = QTextEdit()

        for campo in (self.campo_indicacao, self.campo_posologia,
                      self.campo_contraindicacao):
            campo.setMaximumHeight(65)
            campo.setTabChangesFocus(True)

        # --- Cálculo automático de preço e margem ---
        self.campo_custo.textEdited.connect(self.calcular_venda_por_porcentagem)
        self.campo_porcentagem.textEdited.connect(self.calcular_venda_por_porcentagem)
        self.campo_preco.textEdited.connect(self.calcular_porcentagem_por_venda)

        # --- Enter passa para o próximo campo ---
        self.campo_codigo.returnPressed.connect(self.campo_marca.setFocus)
        self.campo_marca.returnPressed.connect(self.campo_descricao.setFocus)
        self.campo_descricao.returnPressed.connect(self.campo_validade.setFocus)
        self.campo_validade.returnPressed.connect(self.campo_estoque.setFocus)
        self.campo_estoque.returnPressed.connect(self.campo_localizacao.setFocus)
        self.campo_localizacao.returnPressed.connect(self.campo_custo.setFocus)
        self.campo_custo.returnPressed.connect(self.campo_porcentagem.setFocus)
        self.campo_porcentagem.returnPressed.connect(self.campo_preco.setFocus)
        self.campo_preco.returnPressed.connect(self.campo_indicacao.setFocus)

        # --- Linhas agrupadas (compactas) ---
        linha_cod_marca = QHBoxLayout()
        linha_cod_marca.addWidget(self.campo_codigo)
        linha_cod_marca.addSpacing(15)
        linha_cod_marca.addWidget(QLabel("Marca / Fabricante:"))
        linha_cod_marca.addWidget(self.campo_marca)

        linha_val_est = QHBoxLayout()
        linha_val_est.addWidget(self.campo_validade)
        linha_val_est.addSpacing(15)
        linha_val_est.addWidget(QLabel("Estoque:"))
        linha_val_est.addWidget(self.campo_estoque)
        linha_val_est.addSpacing(15)
        linha_val_est.addWidget(QLabel("Prateleira / Localização:"))
        linha_val_est.addWidget(self.campo_localizacao)
        linha_val_est.addStretch()

        linha_valores = QHBoxLayout()
        linha_valores.addWidget(self.campo_custo)
        linha_valores.addSpacing(15)
        linha_valores.addWidget(QLabel("Margem (%):"))
        linha_valores.addWidget(self.campo_porcentagem)
        linha_valores.addSpacing(15)
        linha_valores.addWidget(QLabel("Preço de venda:"))
        linha_valores.addWidget(self.campo_preco)
        linha_valores.addStretch()

        # --- Formulário ---
        formulario = QFormLayout()
        formulario.addRow("Código de barras:", linha_cod_marca)
        formulario.addRow("Descrição:", self.campo_descricao)
        formulario.addRow("Validade:", linha_val_est)
        formulario.addRow("Preço de custo:", linha_valores)
        formulario.addRow("Indicação:", self.campo_indicacao)
        formulario.addRow("Posologia:", self.campo_posologia)
        formulario.addRow("Contraindicações:", self.campo_contraindicacao)

        # --- Botões ---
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

    def _ler_float(self, texto):
        texto = texto.strip().replace(",", ".")
        return float(texto) if texto else 0.0

    def calcular_venda_por_porcentagem(self):
        try:
            custo = self._ler_float(self.campo_custo.text())
            perc = self._ler_float(self.campo_porcentagem.text())
            if custo > 0:
                venda = custo * (1 + perc / 100)
                self.campo_preco.setText(f"{venda:.2f}".replace(".", ","))
        except ValueError:
            pass

    def calcular_porcentagem_por_venda(self):
        try:
            custo = self._ler_float(self.campo_custo.text())
            venda = self._ler_float(self.campo_preco.text())
            if custo > 0 and venda >= 0:
                perc = ((venda - custo) / custo) * 100
                self.campo_porcentagem.setText(f"{perc:.1f}".replace(".", ","))
        except ValueError:
            pass

    def cadastrar(self):
        codigo = self.campo_codigo.text().strip()
        marca = self.campo_marca.text().strip()
        descricao = self.campo_descricao.text().strip()
        localizacao = self.campo_localizacao.text().strip()

        if not codigo or not descricao:
            QMessageBox.warning(self, "Atenção",
                                "Código e descrição são obrigatórios.")
            return

        try:
            preco_custo = self._ler_float(self.campo_custo.text())
            porcentagem = self._ler_float(self.campo_porcentagem.text())
            preco = self._ler_float(self.campo_preco.text())
        except ValueError:
            QMessageBox.warning(self, "Atenção", "Valores de preço ou porcentagem inválidos.")
            return

        if not self.campo_preco.text().strip():
            QMessageBox.warning(self, "Atenção", "Informe o preço de venda.")
            return

        try:
            estoque = int(self.campo_estoque.text())
        except ValueError:
            QMessageBox.warning(self, "Atenção", "Estoque inválido. Use números inteiros.")
            return

        if preco_custo < 0 or preco < 0 or estoque < 0:
            QMessageBox.warning(self, "Atenção", "Preços e estoque não podem ser negativos.")
            return

        validade = self.campo_validade.text().strip()
        try:
            datetime.strptime(validade, "%d/%m/%Y")
        except ValueError:
            QMessageBox.warning(self, "Atenção",
                                "Validade inválida. Use uma data real no formato dd/mm/aaaa.")
            return

        if self.codigo_em_edicao:
            self.salvar_edicao(codigo, marca, descricao, validade, preco_custo, porcentagem, preco, estoque, localizacao)
            return

        produto = Produto(
            codigo=codigo,
            marca=marca,
            descricao=descricao,
            validade=validade,
            preco_custo=preco_custo,
            porcentagem=porcentagem,
            preco=preco,
            estoque=estoque,
            localizacao=localizacao,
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
        for campo in (self.campo_codigo, self.campo_marca, self.campo_descricao,
                      self.campo_validade, self.campo_estoque, self.campo_localizacao,
                      self.campo_custo, self.campo_porcentagem, self.campo_preco,
                      self.campo_indicacao, self.campo_posologia, self.campo_contraindicacao):
            campo.clear()
        self.campo_codigo.setFocus()

    def carregar_para_edicao(self, codigo):
        with Sessao() as sessao:
            produto = sessao.get(Produto, codigo)
            if produto is None:
                QMessageBox.warning(self, "Atenção", "Produto não encontrado.")
                return False
        self.campo_codigo.setText(produto.codigo)
        self.campo_marca.setText(produto.marca)
        self.campo_descricao.setText(produto.descricao)
        self.campo_validade.setText(produto.validade)
        self.campo_estoque.setText(str(produto.estoque))
        self.campo_localizacao.setText(produto.localizacao)
        self.campo_custo.setText(f"{produto.preco_custo:.2f}".replace(".", ","))
        self.campo_porcentagem.setText(f"{produto.porcentagem:.1f}".replace(".", ","))
        self.campo_preco.setText(f"{produto.preco:.2f}".replace(".", ","))
        self.campo_indicacao.setPlainText(produto.indicacao)
        self.campo_posologia.setPlainText(produto.posologia)
        self.campo_contraindicacao.setPlainText(produto.contraindicacao)
        self.codigo_em_edicao = codigo
        self.botao.setText("Salvar alterações")
        self.botao_cancelar.show()
        self.campo_codigo.setFocus()
        self.campo_codigo.selectAll()
        return True
    def salvar_edicao(self, novo_codigo, marca, descricao, validade, preco_custo, porcentagem, preco, estoque, localizacao):
        with Sessao() as sessao:
            produto = sessao.get(Produto, self.codigo_em_edicao)
            if produto is None:
                QMessageBox.warning(self, "Atenção", "Este produto não existe mais.")
                self.sair_da_edicao()
                return

            if novo_codigo != self.codigo_em_edicao:
                if sessao.get(Produto, novo_codigo) is not None:
                    QMessageBox.warning(self, "Atenção",
                                        "Já existe outro produto cadastrado com este código de barras.")
                    return

            produto.codigo = novo_codigo
            produto.marca = marca
            produto.descricao = descricao
            produto.validade = validade
            produto.preco_custo = preco_custo
            produto.porcentagem = porcentagem
            produto.preco = preco
            produto.estoque = estoque
            produto.localizacao = localizacao
            produto.indicacao = self.campo_indicacao.toPlainText().strip()
            produto.posologia = self.campo_posologia.toPlainText().strip()
            produto.contraindicacao = self.campo_contraindicacao.toPlainText().strip()
            sessao.commit()

        QMessageBox.information(self, "Sucesso", "Produto atualizado com sucesso!")
        self.sair_da_edicao()

    def sair_da_edicao(self):
        self.codigo_em_edicao = None
        self.botao.setText("Cadastrar")
        self.botao_cancelar.hide()
        self.limpar_campos()
        self.edicao_encerrada.emit()
  
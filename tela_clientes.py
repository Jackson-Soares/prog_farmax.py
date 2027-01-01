from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox, QFrame
)
from sqlalchemy import select, or_, func
from banco import Sessao, Cliente, Venda
from PySide6.QtCore import Signal


class TelaClientes(QWidget):
    cliente_alterado = Signal()

    def __init__(self):
        super().__init__()
        self.cliente_em_edicao = None
        layout_principal = QHBoxLayout(self)

        # --- COLUNA ESQUERDA: Formulário de Cadastro ---
        painel_form = QFrame()
        painel_form.setFixedWidth(340)
        painel_form.setStyleSheet("QFrame { background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 6px; }")
        col_esq = QVBoxLayout(painel_form)

        form = QFormLayout()
        self.campo_nome = QLineEdit()
        self.campo_cpf = QLineEdit()
        self.campo_cpf.setPlaceholderText("000.000.000-00")
        self.campo_telefone = QLineEdit()
        self.campo_telefone.setPlaceholderText("(87) 99999-9999")
        self.campo_endereco = QLineEdit()
        self.campo_obs = QLineEdit()
        self.campo_saldo_inicial = QLineEdit()
        self.campo_saldo_inicial.setPlaceholderText("0,00 (dívida anterior, se houver)")
        
                # --- Enter passa para o próximo campo e salva no último ---
        self.campo_nome.returnPressed.connect(self.campo_cpf.setFocus)
        self.campo_cpf.returnPressed.connect(self.campo_telefone.setFocus)
        self.campo_telefone.returnPressed.connect(self.campo_endereco.setFocus)
        self.campo_endereco.returnPressed.connect(self.campo_obs.setFocus)
        self.campo_obs.returnPressed.connect(self.campo_saldo_inicial.setFocus)
        self.campo_saldo_inicial.returnPressed.connect(self.salvar)
 

        form.addRow("Nome *:", self.campo_nome)
        form.addRow("CPF:", self.campo_cpf)
        form.addRow("Telefone:", self.campo_telefone)
        form.addRow("Endereço:", self.campo_endereco)
        form.addRow("Observação:", self.campo_obs)
        form.addRow("Saldo Crediário (R$):", self.campo_saldo_inicial)


        '''form.addRow("Nome *:", self.campo_nome)
        form.addRow("CPF:", self.campo_cpf)
        form.addRow("Telefone:", self.campo_telefone)
        form.addRow("Endereço:", self.campo_endereco)
        form.addRow("Observação:", self.campo_obs)'''
        col_esq.addLayout(form)

        self.btn_salvar = QPushButton("Cadastrar Cliente")
        self.btn_salvar.clicked.connect(self.salvar)
        col_esq.addWidget(self.btn_salvar)

        self.btn_cancelar = QPushButton("Cancelar Edição")
        self.btn_cancelar.setStyleSheet("background-color: #64748B;")
        self.btn_cancelar.clicked.connect(self.limpar_formulario)
        self.btn_cancelar.hide()
        col_esq.addWidget(self.btn_cancelar)
        col_esq.addStretch()

        # --- COLUNA DIREITA: Busca e Tabela ---
        col_dir = QVBoxLayout()
        self.campo_busca = QLineEdit()
        self.campo_busca.setPlaceholderText("Buscar cliente por nome, CPF ou telefone...")
        self.campo_busca.textChanged.connect(self.carregar)
        col_dir.addWidget(self.campo_busca)

        self.tabela = QTableWidget(0, 7)
        self.tabela.setHorizontalHeaderLabels(["ID", "Nome", "Telefone", "CPF", "Endereço", "Observação", "Saldo Crediário"])
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela.setColumnWidth(0, 45)
        self.tabela.cellDoubleClicked.connect(self.preparar_edicao)
        col_dir.addWidget(self.tabela)

        botoes = QHBoxLayout()
        btn_editar = QPushButton("Editar Selecionado")
        btn_editar.clicked.connect(self.preparar_edicao)
        btn_excluir = QPushButton("Excluir Selecionado")
        btn_excluir.setStyleSheet("background-color: #DC2626;")
        btn_excluir.clicked.connect(self.excluir)
        botoes.addWidget(btn_editar)
        botoes.addWidget(btn_excluir)
        col_dir.addLayout(botoes)

        layout_principal.addWidget(painel_form)
        layout_principal.addLayout(col_dir, stretch=1)
        self.carregar()
        
        self.cliente_alterado.emit()

        #Métodos de Cadastro, Edição, Exclusão e Cálculo do Crediário
    def salvar(self):
        nome = self.campo_nome.text().strip()
        if not nome:
            QMessageBox.warning(self, "Atenção", "O nome do cliente é obrigatório.")
            self.campo_nome.setFocus()
            return

        saldo_txt = self.campo_saldo_inicial.text().strip().replace(",", ".")
        try:
            saldo_inicial = float(saldo_txt) if saldo_txt else 0.0
            if saldo_inicial < 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Valor inválido", "Informe um saldo inicial válido (ex: 50,00).")
            return

        with Sessao() as sessao:
            if self.cliente_em_edicao:
                cliente = sessao.get(Cliente, self.cliente_em_edicao)
            else:
                cliente = Cliente()
                sessao.add(cliente)

            cliente.nome = nome
            cliente.cpf = self.campo_cpf.text().strip()
            cliente.telefone = self.campo_telefone.text().strip()
            cliente.endereco = self.campo_endereco.text().strip()
            cliente.observacao = self.campo_obs.text().strip()

            # Se informou dívida anterior (ou acréscimo de saldo), lança no Crediário para dar baixa depois
            if saldo_inicial > 0:
                sessao.add(Venda(
                    cliente_identificacao=nome,
                    forma_pagamento="Crediário",
                    total=saldo_inicial,
                    status="CREDIARIO"
                ))

            sessao.commit()

        QMessageBox.information(self, "Sucesso", "Dados do cliente salvos!")
        self.limpar_formulario()
        self.carregar()
        self.cliente_alterado.emit()

    def carregar(self):
        busca = self.campo_busca.text().strip()
        consulta = select(Cliente).order_by(Cliente.nome)
        if busca:
            consulta = consulta.where(or_(
                Cliente.nome.ilike(f"%{busca}%"),
                Cliente.cpf.contains(busca),
                Cliente.telefone.contains(busca),
            ))

        with Sessao() as sessao:
            clientes = sessao.scalars(consulta).all()
            self.tabela.setRowCount(len(clientes))

            for r, c in enumerate(clientes):
                divida = sessao.scalar(
                    select(func.sum(Venda.total)).where(
                        Venda.status == "CREDIARIO",
                        Venda.cliente_identificacao.ilike(c.nome)
                    )
                ) or 0.0

                valores = [
                    str(c.id), c.nome, c.telefone, c.cpf, c.endereco, c.observacao,
                    f"R$ {divida:.2f}".replace(".", ",")
                ]
                for col, val in enumerate(valores):
                    item = QTableWidgetItem(val)
                    item.setToolTip(val)
                    self.tabela.setItem(r, col, item)

    def preparar_edicao(self):
        row = self.tabela.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Atenção", "Selecione um cliente na tabela.")
            return

        cid = int(self.tabela.item(row, 0).text())
        with Sessao() as sessao:
            c = sessao.get(Cliente, cid)
            if not c:
                return
            self.cliente_em_edicao = c.id
            self.campo_nome.setText(c.nome)
            self.campo_cpf.setText(c.cpf)
            self.campo_telefone.setText(c.telefone)
            self.campo_endereco.setText(c.endereco)
            self.campo_obs.setText(c.observacao)
            self.campo_saldo_inicial.clear()
            self.campo_saldo_inicial.setPlaceholderText("Adicionar novo débito (opcional)")

        self.btn_salvar.setText("Salvar Alterações")
        self.btn_cancelar.show()

    def limpar_formulario(self):
        self.cliente_em_edicao = None
        for campo in (self.campo_nome, self.campo_cpf, self.campo_telefone,
                      self.campo_endereco, self.campo_obs, self.campo_saldo_inicial):
            campo.clear()
        self.campo_saldo_inicial.setPlaceholderText("0,00 (dívida anterior, se houver)")
        self.btn_salvar.setText("Cadastrar Cliente")
        self.btn_cancelar.hide()
        self.campo_nome.setFocus()
    
    def excluir(self):
        row = self.tabela.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Atenção", "Selecione um cliente na tabela.")
            return

        cid = int(self.tabela.item(row, 0).text())
        nome = self.tabela.item(row, 1).text()

        resp = QMessageBox.question(self, "Confirmar", f"Excluir o cliente '{nome}'?")
        if resp != QMessageBox.StandardButton.Yes:
            return

        with Sessao() as sessao:
            c = sessao.get(Cliente, cid)
            if c:
                sessao.delete(c)
                sessao.commit()

        self.limpar_formulario()
        self.carregar()
        self.cliente_alterado.emit()


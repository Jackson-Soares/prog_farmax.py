from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QLabel, QComboBox,
    QMessageBox, QSpinBox, QDialog, QInputDialog, QFrame
)
from PySide6.QtCore import Qt, Signal
from sqlalchemy import select, or_
from banco import Sessao, Produto, Venda, ItemVenda
from impressao import perguntar_e_imprimir

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QLabel, QComboBox,
    QMessageBox, QSpinBox, QDialog, QInputDialog, QFrame, QCompleter
)
from PySide6.QtCore import Qt, Signal, QStringListModel
from banco import Sessao, Produto, Venda, ItemVenda, Cliente




class DialogoBuscaProduto(QDialog):
    """Janela auxiliar quando o vendedor digita uma descrição com vários resultados."""
    def __init__(self, produtos, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Selecionar Produto")
        self.resize(650, 350)
        self.produto_selecionado = None

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Dê um duplo clique ou pressione Enter para selecionar:"))

        self.tabela = QTableWidget(len(produtos), 5)
        self.tabela.setHorizontalHeaderLabels(["Código", "Descrição", "Marca", "Estoque", "Preço"])
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        for row, prod in enumerate(produtos):
            self.tabela.setItem(row, 0, QTableWidgetItem(prod.codigo))
            self.tabela.setItem(row, 1, QTableWidgetItem(prod.descricao))
            self.tabela.setItem(row, 2, QTableWidgetItem(prod.marca))
            self.tabela.setItem(row, 3, QTableWidgetItem(str(prod.estoque)))
            self.tabela.setItem(row, 4, QTableWidgetItem(f"R$ {prod.preco:.2f}".replace(".", ",")))

        if produtos:
            self.tabela.selectRow(0)

        self.tabela.cellDoubleClicked.connect(self.confirmar)
        layout.addWidget(self.tabela)

        btn_confirmar = QPushButton("Adicionar Produto")
        btn_confirmar.clicked.connect(self.confirmar)
        layout.addWidget(btn_confirmar)

    def confirmar(self):
        row = self.tabela.currentRow()
        if row >= 0:
            self.produto_selecionado = self.tabela.item(row, 0).text()
            self.accept()


class DialogoPedidosSalvos(QDialog):
    """Janela para carregar pedidos que foram salvos sem finalizar."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pedidos Salvos (Em Aberto)")
        self.resize(600, 320)
        self.venda_id_selecionada = None

        layout = QVBoxLayout(self)

        with Sessao() as sessao:
            vendas = sessao.scalars(
                select(Venda).where(Venda.status == "ABERTA").order_by(Venda.data_hora.desc())
            ).all()

            self.tabela = QTableWidget(len(vendas), 4)
            self.tabela.setHorizontalHeaderLabels(["Nº Pedido", "Data/Hora", "Identificação / Cliente", "Total"])
            self.tabela.verticalHeader().setVisible(False)
            self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

            for row, v in enumerate(vendas):
                self.tabela.setItem(row, 0, QTableWidgetItem(str(v.id)))
                self.tabela.setItem(row, 1, QTableWidgetItem(v.data_hora.strftime("%d/%m/%Y %H:%M")))
                self.tabela.setItem(row, 2, QTableWidgetItem(v.cliente_identificacao or "Sem identificação"))
                self.tabela.setItem(row, 3, QTableWidgetItem(f"R$ {v.total:.2f}".replace(".", ",")))

        self.tabela.cellDoubleClicked.connect(self.selecionar)
        layout.addWidget(self.tabela)

        botoes = QHBoxLayout()
        btn_abrir = QPushButton("Carregar Pedido na Tela")
        btn_abrir.clicked.connect(self.selecionar)
        btn_excluir = QPushButton("Excluir Pedido Salvo")
        btn_excluir.setStyleSheet("background-color: #B91C1C;")
        btn_excluir.clicked.connect(self.excluir)

        botoes.addWidget(btn_abrir)
        botoes.addWidget(btn_excluir)
        layout.addLayout(botoes)

    def selecionar(self):
        row = self.tabela.currentRow()
        if row >= 0:
            self.venda_id_selecionada = int(self.tabela.item(row, 0).text())
            self.accept()

    def excluir(self):
        row = self.tabela.currentRow()
        if row < 0:
            return
        venda_id = int(self.tabela.item(row, 0).text())
        with Sessao() as sessao:
            venda = sessao.get(Venda, venda_id)
            if venda:
                sessao.delete(venda)
                sessao.commit()
        self.tabela.removeRow(row)


class TelaVendas(QWidget):
    venda_concluida = Signal()

    def __init__(self):
        super().__init__()
        self.itens_carrinho = []
        self.venda_aberta_id = None

        layout_principal = QHBoxLayout(self)

        # ==========================================
        # COLUNA ESQUERDA: Busca e Itens do Cupom
        # ==========================================
        coluna_esquerda = QVBoxLayout()

        barra_busca = QHBoxLayout()
        self.spin_qtd = QSpinBox()
        self.spin_qtd.setRange(1, 999)
        self.spin_qtd.setValue(1)
        self.spin_qtd.setPrefix("Qtd: ")
        self.spin_qtd.setFixedWidth(95)
        self.spin_qtd.setStyleSheet("padding: 6px; font-weight: bold;")

        self.campo_busca = QLineEdit()
        self.campo_busca.setPlaceholderText("Bipe o código de barras ou digite a descrição e pressione Enter...")
        self.campo_busca.setStyleSheet("font-size: 15px; padding: 8px;")
        self.campo_busca.returnPressed.connect(self.buscar_e_adicionar)

        btn_adicionar = QPushButton("Adicionar")
        btn_adicionar.clicked.connect(self.buscar_e_adicionar)

        barra_busca.addWidget(self.spin_qtd)
        barra_busca.addWidget(self.campo_busca)
        barra_busca.addWidget(btn_adicionar)
        coluna_esquerda.addLayout(barra_busca)

        self.lbl_status_pedido = QLabel("Nova Venda")
        self.lbl_status_pedido.setStyleSheet("color: #0D47A1; font-weight: bold; padding: 2px;")
        coluna_esquerda.addWidget(self.lbl_status_pedido)

        self.tabela_itens = QTableWidget(0, 5)
        self.tabela_itens.setHorizontalHeaderLabels(["Código", "Descrição", "Qtd", "Preço Unit.", "Subtotal"])
        self.tabela_itens.verticalHeader().setVisible(False)
        self.tabela_itens.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_itens.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela_itens.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        cabecalho = self.tabela_itens.horizontalHeader()
        cabecalho.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela_itens.setColumnWidth(0, 140)
        self.tabela_itens.setColumnWidth(2, 65)
        self.tabela_itens.setColumnWidth(3, 100)
        self.tabela_itens.setColumnWidth(4, 110)

        coluna_esquerda.addWidget(self.tabela_itens)

        barra_itens = QHBoxLayout()
        btn_remover_item = QPushButton("Remover Item Selecionado")
        btn_remover_item.setStyleSheet("background-color: #DC2626;")
        btn_remover_item.clicked.connect(self.remover_item)

        btn_limpar = QPushButton("Cancelar / Nova Venda")
        btn_limpar.setStyleSheet("background-color: #64748B;")
        btn_limpar.clicked.connect(self.limpar_venda)

        barra_itens.addWidget(btn_remover_item)
        barra_itens.addStretch()
        barra_itens.addWidget(btn_limpar)
        coluna_esquerda.addLayout(barra_itens)

        # ==========================================
        # COLUNA DIREITA: Total, Pedidos Salvos e Pagamento
        # ==========================================
        painel_direito = QFrame()
        painel_direito.setFixedWidth(330)
        painel_direito.setStyleSheet("QFrame { background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 6px; }")
        coluna_direita = QVBoxLayout(painel_direito)

        grupo_salvos = QHBoxLayout()
        btn_salvar_pedido = QPushButton("Salvar Pedido")
        btn_salvar_pedido.setStyleSheet("background-color: #F59E0B; color: #1E293B;")
        btn_salvar_pedido.setToolTip("Salva o pedido atual sem finalizar para atender outro cliente")
        btn_salvar_pedido.clicked.connect(self.salvar_pedido_aberto)

        btn_ver_salvos = QPushButton("Pedidos Salvos")
        btn_ver_salvos.clicked.connect(self.abrir_pedidos_salvos)

        grupo_salvos.addWidget(btn_salvar_pedido)
        grupo_salvos.addWidget(btn_ver_salvos)
        coluna_direita.addLayout(grupo_salvos)

        coluna_direita.addSpacing(15)

        lbl_titulo_total = QLabel("TOTAL DA VENDA")
        lbl_titulo_total.setStyleSheet("border: none; font-size: 13px; font-weight: bold; color: #475569;")
        self.lbl_total = QLabel("R$ 0,00")
        self.lbl_total.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.lbl_total.setStyleSheet(
            "background-color: #0D47A1; color: #FBC02D; font-size: 32px; "
            "font-weight: bold; padding: 14px; border-radius: 6px;"
        )
        coluna_direita.addWidget(lbl_titulo_total)
        coluna_direita.addWidget(self.lbl_total)

        coluna_direita.addSpacing(15)

        lbl_pgto = QLabel("Forma de Pagamento:")
        lbl_pgto.setStyleSheet("border: none; font-weight: bold;")
        self.combo_pagamento = QComboBox()
        self.combo_pagamento.addItems(["Dinheiro", "Pix", "Cartão de Débito", "Cartão de Crédito", "Crediário"])
        self.combo_pagamento.setStyleSheet("padding: 8px; font-size: 14px; background-color: #FFFFFF;")
        self.combo_pagamento.currentTextChanged.connect(self.alternar_campos_pagamento)

        coluna_direita.addWidget(lbl_pgto)
        coluna_direita.addWidget(self.combo_pagamento)

        self.lbl_cliente = QLabel("Nome do Cliente (Opcional / Crediário):")
        self.lbl_cliente.setStyleSheet("border: none; font-weight: bold; margin-top: 8px;")
        self.campo_cliente = QLineEdit()
        self.campo_cliente.setPlaceholderText("Nome ou CPF do cliente...")
        coluna_direita.addWidget(self.lbl_cliente)
        coluna_direita.addWidget(self.campo_cliente)
        self.modelo_clientes = QStringListModel()
        completer = QCompleter(self.modelo_clientes, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.campo_cliente.setCompleter(completer)
        self.atualizar_lista_clientes()

        self.lbl_recebido = QLabel("Valor Recebido (R$):")
        self.lbl_recebido.setStyleSheet("border: none; font-weight: bold; margin-top: 8px;")
        self.campo_recebido = QLineEdit()
        self.campo_recebido.setPlaceholderText("0,00")
        self.campo_recebido.setStyleSheet("font-size: 16px; padding: 6px;")
        self.campo_recebido.textChanged.connect(self.calcular_troco)

        self.lbl_troco = QLabel("Troco: R$ 0,00")
        self.lbl_troco.setStyleSheet("border: none; font-size: 18px; font-weight: bold; color: #15803D; margin-top: 4px;")

        coluna_direita.addWidget(self.lbl_recebido)
        coluna_direita.addWidget(self.campo_recebido)
        coluna_direita.addWidget(self.lbl_troco)

        coluna_direita.addStretch()

        self.btn_finalizar = QPushButton("FINALIZAR VENDA")
        self.btn_finalizar.setStyleSheet(
            "background-color: #16A34A; color: #FFFFFF; font-size: 16px; padding: 15px;"
        )
        self.btn_finalizar.clicked.connect(self.finalizar_venda)
        coluna_direita.addWidget(self.btn_finalizar)

        layout_principal.addLayout(coluna_esquerda, stretch=1)
        layout_principal.addWidget(painel_direito)
    
    def atualizar_lista_clientes(self):
        with Sessao() as sessao:
            nomes = sessao.scalars(select(Cliente.nome).order_by(Cliente.nome)).all()
        self.modelo_clientes.setStringList(nomes)


    def buscar_e_adicionar(self):
        termo = self.campo_busca.text().strip()
        if not termo:
            return

        qtd = self.spin_qtd.value()

        with Sessao() as sessao:
            produto = sessao.get(Produto, termo)

            if produto is None:
                resultados = sessao.scalars(
                    select(Produto).where(
                        or_(
                            Produto.codigo.contains(termo),
                            Produto.descricao.ilike(f"%{termo}%")
                        )
                    ).order_by(Produto.descricao)
                ).all()

                if not resultados:
                    QMessageBox.warning(self, "Não encontrado", f"Nenhum produto encontrado para '{termo}'.")
                    self.campo_busca.selectAll()
                    return
                elif len(resultados) == 1:
                    produto = resultados[0]
                else:
                    dialogo = DialogoBuscaProduto(resultados, self)
                    if dialogo.exec() == QDialog.DialogCode.Accepted and dialogo.produto_selecionado:
                        produto = sessao.get(Produto, dialogo.produto_selecionado)
                    else:
                        return

            if produto:
                self.adicionar_item_carrinho(produto, qtd)

        self.campo_busca.clear()
        self.spin_qtd.setValue(1)
        self.campo_busca.setFocus()
    def adicionar_item_carrinho(self, produto: Produto, qtd: int):
        for item in self.itens_carrinho:
            if item["codigo"] == produto.codigo:
                if item["qtd"] + qtd > produto.estoque:
                    QMessageBox.warning(
                        self, "Estoque insuficiente",
                        f"Estoque disponível de '{produto.descricao}': {produto.estoque} un."
                    )
                    return
                item["qtd"] += qtd
                self.atualizar_tabela()
                return

        if qtd > produto.estoque:
            QMessageBox.warning(
                self, "Estoque insuficiente",
                f"Estoque disponível de '{produto.descricao}': {produto.estoque} un."
            )
            return

        self.itens_carrinho.append({
            "codigo": produto.codigo,
            "descricao": produto.descricao,
            "qtd": qtd,
            "preco": produto.preco,
        })
        self.atualizar_tabela()

    def atualizar_tabela(self):
        self.tabela_itens.setRowCount(len(self.itens_carrinho))
        total = 0.0

        for row, item in enumerate(self.itens_carrinho):
            subtotal = item["qtd"] * item["preco"]
            total += subtotal

            self.tabela_itens.setItem(row, 0, QTableWidgetItem(item["codigo"]))
            self.tabela_itens.setItem(row, 1, QTableWidgetItem(item["descricao"]))
            self.tabela_itens.setItem(row, 2, QTableWidgetItem(str(item["qtd"])))
            self.tabela_itens.setItem(row, 3, QTableWidgetItem(f"{item['preco']:.2f}".replace(".", ",")))
            self.tabela_itens.setItem(row, 4, QTableWidgetItem(f"{subtotal:.2f}".replace(".", ",")))

        self.lbl_total.setText(f"R$ {total:.2f}".replace(".", ","))
        self.calcular_troco()

    def remover_item(self):
        row = self.tabela_itens.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Atenção", "Selecione um item na lista para remover.")
            return
        self.itens_carrinho.pop(row)
        self.atualizar_tabela()
        self.campo_busca.setFocus()

    def total_atual(self) -> float:
        return sum(item["qtd"] * item["preco"] for item in self.itens_carrinho)

    def alternar_campos_pagamento(self, forma):
        eh_dinheiro = (forma == "Dinheiro")
        self.lbl_recebido.setVisible(eh_dinheiro)
        self.campo_recebido.setVisible(eh_dinheiro)
        self.lbl_troco.setVisible(eh_dinheiro)

    def calcular_troco(self):
        texto = self.campo_recebido.text().strip().replace(",", ".")
        try:
            recebido = float(texto) if texto else 0.0
        except ValueError:
            recebido = 0.0

        troco = max(0.0, recebido - self.total_atual())
        self.lbl_troco.setText(f"Troco: R$ {troco:.2f}".replace(".", ","))
    def salvar_pedido_aberto(self):
        if not self.itens_carrinho:
            QMessageBox.warning(self, "Carrinho vazio", "Adicione pelo menos um produto antes de salvar o pedido.")
            return

        identificacao = self.campo_cliente.text().strip()
        if not identificacao:
            texto, ok = QInputDialog.getText(
                self, "Salvar Pedido",
                "Informe um nome ou referência para identificar este pedido:"
            )
            if not ok:
                return
            identificacao = texto.strip() or f"Pedido {datetime.now().strftime('%H:%M')}"

        with Sessao() as sessao:
            if self.venda_aberta_id:
                venda = sessao.get(Venda, self.venda_aberta_id)
                venda.itens.clear()
            else:
                venda = Venda(status="ABERTA")
                sessao.add(venda)

            venda.data_hora = datetime.now()
            venda.cliente_identificacao = identificacao
            venda.total = self.total_atual()

            for item in self.itens_carrinho:
                venda.itens.append(ItemVenda(
                    produto_codigo=item["codigo"],
                    descricao=item["descricao"],
                    quantidade=item["qtd"],
                    preco_unitario=item["preco"],
                    subtotal=item["qtd"] * item["preco"]
                ))

            sessao.commit()

        QMessageBox.information(self, "Pedido Salvo", f"Pedido '{identificacao}' salvo com sucesso!")
        self.limpar_venda()

    def abrir_pedidos_salvos(self):
        dialogo = DialogoPedidosSalvos(self)
        if dialogo.exec() == QDialog.DialogCode.Accepted and dialogo.venda_id_selecionada:
            with Sessao() as sessao:
                venda = sessao.get(Venda, dialogo.venda_id_selecionada)
                if not venda:
                    return

                self.itens_carrinho = [
                    {
                        "codigo": i.produto_codigo,
                        "descricao": i.descricao,
                        "qtd": i.quantidade,
                        "preco": i.preco_unitario
                    }
                    for i in venda.itens
                ]
                self.venda_aberta_id = venda.id
                self.campo_cliente.setText(venda.cliente_identificacao)
                self.lbl_status_pedido.setText(f"Editando Pedido Salvo #{venda.id} ({venda.cliente_identificacao})")
                self.atualizar_tabela()

    def finalizar_venda(self):
        if not self.itens_carrinho:
            QMessageBox.warning(self, "Atenção", "Nenhum produto adicionado à venda.")
            return

        forma_pgto = self.combo_pagamento.currentText()
        cliente = self.campo_cliente.text().strip()
        total = self.total_atual()

        if forma_pgto == "Crediário" and not cliente:
            QMessageBox.warning(self, "Cliente obrigatório", "Para vendas no Crediário, informe o nome do cliente.")
            self.campo_cliente.setFocus()
            return

        valor_recebido = None
        if forma_pgto == "Dinheiro":
            texto = self.campo_recebido.text().strip().replace(",", ".")
            try:
                valor_recebido = float(texto) if texto else total
            except ValueError:
                QMessageBox.warning(self, "Valor inválido", "Informe um valor recebido válido.")
                return

            if valor_recebido < total:
                QMessageBox.warning(self, "Valor insuficiente", "O valor recebido é menor que o total da venda.")
                return

        with Sessao() as sessao:
            for item in self.itens_carrinho:
                produto = sessao.get(Produto, item["codigo"])
                if not produto or produto.estoque < item["qtd"]:
                    disp = produto.estoque if produto else 0
                    QMessageBox.critical(
                        self, "Erro de Estoque",
                        f"Estoque insuficiente para '{item['descricao']}'. Disponível: {disp}."
                    )
                    return

            if self.venda_aberta_id:
                venda = sessao.get(Venda, self.venda_aberta_id)
                venda.itens.clear()
            else:
                venda = Venda()
                sessao.add(venda)

            venda.data_hora = datetime.now()
            venda.cliente_identificacao = cliente
            venda.forma_pagamento = forma_pgto
            venda.total = total
            venda.status = "CREDIARIO" if forma_pgto == "Crediário" else "FINALIZADA"

            for item in self.itens_carrinho:
                produto = sessao.get(Produto, item["codigo"])
                produto.estoque -= item["qtd"]

                venda.itens.append(ItemVenda(
                    produto_codigo=item["codigo"],
                    descricao=item["descricao"],
                    quantidade=item["qtd"],
                    preco_unitario=item["preco"],
                    subtotal=item["qtd"] * item["preco"]
                ))

            sessao.commit()
            venda_id_final = venda.id

        self.venda_concluida.emit()
        perguntar_e_imprimir(
            self,
            venda_id=venda_id_final,
            itens=self.itens_carrinho,
            total=total,
            forma_pgto=forma_pgto,
            cliente=cliente,
            recebido=valor_recebido
        )
        self.limpar_venda()

    def limpar_venda(self):
        self.itens_carrinho.clear()
        self.venda_aberta_id = None
        self.lbl_status_pedido.setText("Nova Venda")
        self.campo_cliente.clear()
        self.campo_recebido.clear()
        self.combo_pagamento.setCurrentIndex(0)
        self.atualizar_tabela()
        self.campo_busca.setFocus()

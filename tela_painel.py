#Importações, Atalhos Rápidos e Tabelas de Alerta
from datetime import datetime, timedelta
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QFrame
)
from PySide6.QtCore import Signal
from sqlalchemy import select
from banco import Sessao, Produto, Venda

LIMITE_ESTOQUE_BAIXO = 5
DIAS_ALERTA_VALIDADE = 60

class TelaPainel(QWidget):
    ir_para_vendas = Signal()
    ir_para_produtos = Signal()
    ir_para_clientes = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        # --- TOPO: Boas-vindas e Atalhos Operacionais ---
        topo = QHBoxLayout()
        lbl_titulo = QLabel("FarmaX - Painel Operacional")
        lbl_titulo.setStyleSheet("font-size: 18px; font-weight: bold; color: #0D47A1;")

        btn_venda = QPushButton("+ Nova Venda")
        btn_venda.setStyleSheet("background-color: #16A34A; font-size: 14px; padding: 10px 18px;")
        btn_venda.clicked.connect(self.ir_para_vendas.emit)

        btn_prod = QPushButton("Consultar / Cadastrar Produto")
        btn_prod.clicked.connect(self.ir_para_produtos.emit)

        btn_cli = QPushButton("Clientes")
        btn_cli.clicked.connect(self.ir_para_clientes.emit)

        btn_atualizar = QPushButton("Atualizar Alertas")
        btn_atualizar.setStyleSheet("background-color: #64748B;")
        btn_atualizar.clicked.connect(self.atualizar)

        topo.addWidget(lbl_titulo)
        topo.addStretch()
        topo.addWidget(btn_venda)
        topo.addWidget(btn_prod)
        topo.addWidget(btn_cli)
        topo.addWidget(btn_atualizar)
        layout.addLayout(topo)

        # --- CARDS OPERACIONAIS (Sem valores financeiros) ---
        cards = QHBoxLayout()
        self.lbl_card_pedidos = self._criar_card(cards, "Pedidos Salvos (Em Aberto)", "#0D47A1")
        self.lbl_card_estoque = self._criar_card(cards, f"Estoque Baixo (≤ {LIMITE_ESTOQUE_BAIXO} un.)", "#D97706")
        self.lbl_card_validade = self._criar_card(cards, f"Vencendo em {DIAS_ALERTA_VALIDADE} dias", "#DC2626")
        layout.addLayout(cards)

        # --- TABELAS LADO A LADO: Estoque Baixo e Validade ---
        tabelas = QHBoxLayout()

        # Coluna Estoque Baixo
        col_est = QVBoxLayout()
        lbl_est = QLabel("Produtos para Reposição (Estoque Baixo / Zerado):")
        lbl_est.setStyleSheet("font-weight: bold; color: #D97706; margin-top: 6px;")
        col_est.addWidget(lbl_est)

        self.tabela_estoque = QTableWidget(0, 4)
        self.tabela_estoque.setHorizontalHeaderLabels(["Código", "Descrição", "Prateleira", "Qtd"])
        self.tabela_estoque.verticalHeader().setVisible(False)
        self.tabela_estoque.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_estoque.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela_estoque.setColumnWidth(3, 55)
        col_est.addWidget(self.tabela_estoque)

        # Coluna Validade
        col_val = QVBoxLayout()
        lbl_val = QLabel("Atenção à Validade (Vencidos ou Próximos):")
        lbl_val.setStyleSheet("font-weight: bold; color: #DC2626; margin-top: 6px;")
        col_val.addWidget(lbl_val)

        self.tabela_validade = QTableWidget(0, 4)
        self.tabela_validade.setHorizontalHeaderLabels(["Descrição", "Prateleira", "Qtd", "Validade"])
        self.tabela_validade.verticalHeader().setVisible(False)
        self.tabela_validade.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_validade.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabela_validade.setColumnWidth(2, 55)
        self.tabela_validade.setColumnWidth(3, 95)
        col_val.addWidget(self.tabela_validade)

        tabelas.addLayout(col_est)
        tabelas.addLayout(col_val)
        layout.addLayout(tabelas)

        self.atualizar()

#Criação dos Cards e Busca de Alertas no Banco
    def _criar_card(self, layout_pai, titulo, cor):
        box = QFrame()
        box.setStyleSheet(f"QFrame {{ background-color: #F8FAFC; border-left: 5px solid {cor}; border-radius: 6px; padding: 8px; }}")
        vbox = QVBoxLayout(box)

        lbl_tit = QLabel(titulo)
        lbl_tit.setStyleSheet("border: none; font-size: 12px; font-weight: bold; color: #475569;")

        lbl_num = QLabel("0")
        lbl_num.setStyleSheet(f"border: none; font-size: 26px; font-weight: bold; color: {cor};")

        vbox.addWidget(lbl_tit)
        vbox.addWidget(lbl_num)
        layout_pai.addWidget(box)
        return lbl_num

    def atualizar(self):
        hoje = datetime.now().date()
        limite_data = hoje + timedelta(days=DIAS_ALERTA_VALIDADE)

        with Sessao() as sessao:
            # 1. Pedidos salvos em aberto
            pedidos_abertos = sessao.scalars(
                select(Venda).where(Venda.status == "ABERTA")
            ).all()

            # 2. Produtos com estoque baixo
            baixo_estoque = sessao.scalars(
                select(Produto).where(Produto.estoque <= LIMITE_ESTOQUE_BAIXO).order_by(Produto.estoque, Produto.descricao)
            ).all()

            # 3. Produtos vencidos ou próximos do vencimento (com estoque > 0)
            todos_com_estoque = sessao.scalars(
                select(Produto).where(Produto.estoque > 0)
            ).all()

            proximos_vencer = []
            for p in todos_com_estoque:
                try:
                    dt_val = datetime.strptime(p.validade.strip(), "%d/%m/%Y").date()
                    if dt_val <= limite_data:
                        proximos_vencer.append((dt_val, p))
                except ValueError:
                    continue

            proximos_vencer.sort(key=lambda item: item[0])

            # Atualiza os números dos cards
            self.lbl_card_pedidos.setText(str(len(pedidos_abertos)))
            self.lbl_card_estoque.setText(str(len(baixo_estoque)))
            self.lbl_card_validade.setText(str(len(proximos_vencer)))

            # Preenche tabela de Estoque Baixo
            self.tabela_estoque.setRowCount(len(baixo_estoque))
            for r, p in enumerate(baixo_estoque):
                self.tabela_estoque.setItem(r, 0, QTableWidgetItem(p.codigo))
                self.tabela_estoque.setItem(r, 1, QTableWidgetItem(p.descricao))
                self.tabela_estoque.setItem(r, 2, QTableWidgetItem(p.localizacao))
                self.tabela_estoque.setItem(r, 3, QTableWidgetItem(str(p.estoque)))

            # Preenche tabela de Validade
            self.tabela_validade.setRowCount(len(proximos_vencer))
            for r, (dt_val, p) in enumerate(proximos_vencer):
                status_val = f"{p.validade} (VENCIDO)" if dt_val < hoje else p.validade
                self.tabela_validade.setItem(r, 0, QTableWidgetItem(p.descricao))
                self.tabela_validade.setItem(r, 1, QTableWidgetItem(p.localizacao))
                self.tabela_validade.setItem(r, 2, QTableWidgetItem(str(p.estoque)))
                self.tabela_validade.setItem(r, 3, QTableWidgetItem(status_val))


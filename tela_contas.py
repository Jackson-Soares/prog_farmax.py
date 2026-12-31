import calendar
from datetime import datetime
import pandas as pd
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QComboBox, QMessageBox, QDateEdit, QFileDialog
)
from PySide6.QtCore import QDate
from sqlalchemy import select
from banco import Sessao, Venda, LancamentoFinanceiro
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QComboBox, QMessageBox, QDateEdit, QFileDialog, QDialog
)


COLUNAS_MES = [
    "Dia", "Dinheiro", "Pix", "Cartão",
    "Compras (À Vista)", "Promissórias", "Saídas (Pessoais)", "Transporte", "Anotações"
]

class TelaContas(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        # --- BARRA 1: Lançamento Rápido de Despesas / Compras ---
        barra_lanc = QHBoxLayout()
        self.data_lanc = QDateEdit(QDate.currentDate())
        self.data_lanc.setCalendarPopup(True)
        self.data_lanc.setDisplayFormat("dd/MM/yyyy")

        self.combo_cat = QComboBox()
        self.combo_cat.addItems(["Compras", "Promissórias", "Saídas", "Transporte"])

        self.campo_valor = QLineEdit()
        self.campo_valor.setPlaceholderText("Valor R$ (ex: 145,50)")
        self.campo_valor.setMaximumWidth(140)

        self.campo_nota = QLineEdit()
        self.campo_nota.setPlaceholderText("Anotação (ex: Mercado, Gasolina, Dupl. dia 21...)")

        btn_lancar = QPushButton("+ Lançar")
        btn_lancar.clicked.connect(self.adicionar_lancamento)

        barra_lanc.addWidget(QLabel("Data:"))
        barra_lanc.addWidget(self.data_lanc)
        barra_lanc.addWidget(self.combo_cat)
        barra_lanc.addWidget(self.campo_valor)
        barra_lanc.addWidget(self.campo_nota)
        barra_lanc.addWidget(btn_lancar)
        layout.addLayout(barra_lanc)

        # --- BARRA 2: Filtro de Mês/Ano e Exportação ---
        barra_mes = QHBoxLayout()
        self.combo_mes = QComboBox()
        self.combo_mes.addItems([
            "01 - Janeiro", "02 - Fevereiro", "03 - Março", "04 - Abril",
            "05 - Maio", "06 - Junho", "07 - Julho", "08 - Agosto",
            "09 - Setembro", "10 - Outubro", "11 - Novembro", "12 - Dezembro"
        ])
        self.combo_mes.setCurrentIndex(datetime.now().month - 1)
        self.combo_mes.currentIndexChanged.connect(self.atualizar_resumo)

        self.campo_ano = QLineEdit(str(datetime.now().year))
        self.campo_ano.setMaximumWidth(70)
        self.campo_ano.editingFinished.connect(self.atualizar_resumo)

        btn_excel = QPushButton("Exportar Fechamento do Mês (Excel)")
        btn_excel.setStyleSheet("background-color: #16A34A;")
        btn_excel.clicked.connect(self.exportar_excel)

        barra_mes.addWidget(QLabel("Mês de Fechamento:"))
        barra_mes.addWidget(self.combo_mes)
        barra_mes.addWidget(self.campo_ano)
        barra_mes.addStretch()
        barra_mes.addWidget(btn_excel)
        layout.addLayout(barra_mes)

        # --- TABELA MENSAL (Dias 1 a 31 + Linha Total) ---
        self.tabela = QTableWidget(0, len(COLUNAS_MES))
        self.tabela.setHorizontalHeaderLabels(COLUNAS_MES)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.horizontalHeader().setSectionResizeMode(8, QHeaderView.ResizeMode.Stretch)
        self.tabela.setColumnWidth(0, 45)
        layout.addWidget(self.tabela)

        # --- RODAPÉ COM RESUMO LÍQUIDO ---
        self.lbl_resumo = QLabel("")
        self.lbl_resumo.setStyleSheet("font-size: 14px; font-weight: bold; color: #0D47A1; padding: 6px;")
        layout.addWidget(self.lbl_resumo)

        self.atualizar_resumo()

#  Métodos de Lançamento, Cálculo Mensal e Exportação Excel

    def _fmt(self, v: float) -> str:
        return f"{v:.2f}".replace(".", ",") if v else ""

    def adicionar_lancamento(self):
        try:
            valor = float(self.campo_valor.text().strip().replace(",", "."))
            if valor <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Atenção", "Informe um valor válido maior que zero.")
            return

        qd = self.data_lanc.date()
        dt = datetime(qd.year(), qd.month(), qd.day(), 12, 0)

        with Sessao() as sessao:
            sessao.add(LancamentoFinanceiro(
                data=dt,
                categoria=self.combo_cat.currentText(),
                valor=valor,
                anotacao=self.campo_nota.text().strip()
            ))
            sessao.commit()

        self.campo_valor.clear()
        self.campo_nota.clear()
        self.atualizar_resumo()

    def atualizar_resumo(self):
        mes = self.combo_mes.currentIndex() + 1
        try:
            ano = int(self.campo_ano.text())
        except ValueError:
            ano = datetime.now().year

        qtd_dias = calendar.monthrange(ano, mes)[1]
        inicio = datetime(ano, mes, 1, 0, 0, 0)
        fim = datetime(ano, mes, qtd_dias, 23, 59, 59)

        dias = {
            d: {"Dinheiro": 0.0, "Pix": 0.0, "Cartão": 0.0,
                "Compras": 0.0, "Promissórias": 0.0, "Saídas": 0.0, "Transporte": 0.0, "Notas": []}
            for d in range(1, qtd_dias + 1)
        }

        with Sessao() as sessao:
            vendas = sessao.scalars(
                select(Venda).where(Venda.status == "FINALIZADA", Venda.data_hora >= inicio, Venda.data_hora <= fim)
            ).all()
            for v in vendas:
                d = v.data_hora.day
                if v.forma_pagamento == "Dinheiro":
                    dias[d]["Dinheiro"] += v.total
                elif v.forma_pagamento == "Pix":
                    dias[d]["Pix"] += v.total
                elif "Cartão" in v.forma_pagamento:
                    dias[d]["Cartão"] += v.total

            lancs = sessao.scalars(
                select(LancamentoFinanceiro).where(LancamentoFinanceiro.data >= inicio, LancamentoFinanceiro.data <= fim)
            ).all()
            for l in lancs:
                d = l.data.day
                if l.categoria in dias[d]:
                    dias[d][l.categoria] += l.valor
                if l.anotacao:
                    dias[d]["Notas"].append(l.anotacao)

        self.tabela.setRowCount(qtd_dias + 1)
        totais = {k: 0.0 for k in ["Dinheiro", "Pix", "Cartão", "Compras", "Promissórias", "Saídas", "Transporte"]}

        for d in range(1, qtd_dias + 1):
            row = d - 1
            info = dias[d]
            for k in totais:
                totais[k] += info[k]

            valores = [
                str(d), self._fmt(info["Dinheiro"]), self._fmt(info["Pix"]), self._fmt(info["Cartão"]),
                self._fmt(info["Compras"]), self._fmt(info["Promissórias"]),
                self._fmt(info["Saídas"]), self._fmt(info["Transporte"]), " / ".join(info["Notas"])
            ]
            for col, val in enumerate(valores):
                self.tabela.setItem(row, col, QTableWidgetItem(val))

        # Linha final de TOTAL DO MÊS
        linha_total = [
            "TOTAL", f"R$ {totais['Dinheiro']:.2f}", f"R$ {totais['Pix']:.2f}", f"R$ {totais['Cartão']:.2f}",
            f"R$ {totais['Compras']:.2f}", f"R$ {totais['Promissórias']:.2f}",
            f"R$ {totais['Saídas']:.2f}", f"R$ {totais['Transporte']:.2f}", ""
        ]
        for col, val in enumerate(linha_total):
            self.tabela.setItem(qtd_dias, col, QTableWidgetItem(val.replace(".", ",")))

        entradas = totais["Dinheiro"] + totais["Pix"] + totais["Cartão"]
        saidas = totais["Compras"] + totais["Promissórias"] + totais["Saídas"] + totais["Transporte"]
        saldo = entradas - saidas
        self.lbl_resumo.setText(
            f"Entradas: R$ {entradas:.2f}   |   Saídas Totais: R$ {saidas:.2f}   |   Saldo Líquido do Mês: R$ {saldo:.2f}".replace(".", ",")
        )

    def exportar_excel(self):
        caminho, _ = QFileDialog.getSaveFileName(
            self, "Salvar Planilha Mensal", f"Controle_{self.combo_mes.currentText()[:2]}_{self.campo_ano.text()}.xlsx", "Excel (*.xlsx)"
        )
        if not caminho:
            return

        dados = []
        for r in range(self.tabela.rowCount()):
            dados.append([self.tabela.item(r, c).text() if self.tabela.item(r, c) else "" for c in range(len(COLUNAS_MES))])

        pd.DataFrame(dados, columns=COLUNAS_MES).to_excel(caminho, index=False)
        QMessageBox.information(self, "Exportado", "Planilha mensal gerada com sucesso!")

# Layout da janela (com campo de valor e busca por cliente)
class DialogoReceberCrediario(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Crediários em Aberto")
        self.resize(580, 340)

        layout = QVBoxLayout(self)

        self.campo_filtro = QLineEdit()
        self.campo_filtro.setPlaceholderText("Filtrar por nome do cliente...")
        self.campo_filtro.textChanged.connect(self.carregar)
        layout.addWidget(self.campo_filtro)

        self.tabela = QTableWidget(0, 4)
        self.tabela.setHorizontalHeaderLabels(["ID", "Data Compra", "Cliente", "Saldo Devedor"])
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tabela.itemSelectionChanged.connect(self.preencher_valor_total)
        layout.addWidget(self.tabela)

        barra = QHBoxLayout()
        self.campo_valor = QLineEdit()
        self.campo_valor.setPlaceholderText("Valor pago R$")
        self.campo_valor.setMaximumWidth(120)

        self.combo_pgto = QComboBox()
        self.combo_pgto.addItems(["Dinheiro", "Pix", "Cartão de Débito", "Cartão de Crédito"])

        btn_baixar = QPushButton("Confirmar Pagamento")
        btn_baixar.setStyleSheet("background-color: #16A34A;")
        btn_baixar.clicked.connect(self.dar_baixa)

        barra.addWidget(QLabel("Valor (R$):"))
        barra.addWidget(self.campo_valor)
        barra.addWidget(QLabel("Forma:"))
        barra.addWidget(self.combo_pgto)
        barra.addWidget(btn_baixar)
        layout.addLayout(barra)

        self.carregar()

# Lógica de carregamento e baixa parcial/total
    def carregar(self):
        filtro = self.campo_filtro.text().strip()
        consulta = select(Venda).where(Venda.status == "CREDIARIO").order_by(Venda.data_hora)
        if filtro:
            consulta = consulta.where(Venda.cliente_identificacao.ilike(f"%{filtro}%"))

        with Sessao() as sessao:
            pendentes = sessao.scalars(consulta).all()
            self.tabela.setRowCount(len(pendentes))
            for r, v in enumerate(pendentes):
                self.tabela.setItem(r, 0, QTableWidgetItem(str(v.id)))
                self.tabela.setItem(r, 1, QTableWidgetItem(v.data_hora.strftime("%d/%m/%Y")))
                self.tabela.setItem(r, 2, QTableWidgetItem(v.cliente_identificacao))
                self.tabela.setItem(r, 3, QTableWidgetItem(f"{v.total:.2f}".replace(".", ",")))

    def preencher_valor_total(self):
        row = self.tabela.currentRow()
        if row >= 0:
            self.campo_valor.setText(self.tabela.item(row, 3).text())

    def dar_baixa(self):
        row = self.tabela.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Atenção", "Selecione um cliente na lista.")
            return

        try:
            valor_pago = float(self.campo_valor.text().strip().replace(",", "."))
            if valor_pago <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Valor inválido", "Informe um valor maior que zero.")
            return

        venda_id = int(self.tabela.item(row, 0).text())
        forma_recebida = self.combo_pgto.currentText()

        with Sessao() as sessao:
            venda = sessao.get(Venda, venda_id)
            if not venda:
                return

            if valor_pago > venda.total + 0.009:
                QMessageBox.warning(self, "Atenção", "O valor pago é maior que o saldo devedor.")
                return

            restante = round(venda.total - valor_pago, 2)

            if restante <= 0:
                # Quitou tudo: transforma a própria conta em entrada hoje
                venda.status = "FINALIZADA"
                venda.forma_pagamento = forma_recebida
                venda.data_hora = datetime.now()
                msg = "Conta quitada totalmente!"
            else:
                # Pagamento parcial: abate do saldo e lança a entrada parcial hoje
                venda.total = restante
                sessao.add(Venda(
                    data_hora=datetime.now(),
                    cliente_identificacao=f"{venda.cliente_identificacao} (Parc. Crediário)",
                    forma_pagamento=forma_recebida,
                    total=valor_pago,
                    status="FINALIZADA"
                ))
                msg = f"Pagamento parcial registrado! Saldo restante: R$ {restante:.2f}".replace(".", ",")

            sessao.commit()

        QMessageBox.information(self, "Sucesso", msg)
        self.accept()

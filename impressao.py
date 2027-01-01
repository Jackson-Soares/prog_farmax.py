from datetime import datetime
from PySide6.QtGui import QTextDocument, QFont
#from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtWidgets import QMessageBox
#from PySide6.QtPrintSupport import QPrinter, QPrintPreviewDialog, QPrintDialog
#from PySide6.QtWidgets import QMessageBox, QPushButton, QHBoxLayout
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QComboBox, QPushButton
)
#  Cabeçalho e montagem do texto do cupom
def gerar_texto_cupom(venda_id, itens, total, forma_pgto, cliente="", recebido=None):
    linhas = [
        "========================================",
        "                 FARMAX                 ",
        "     FARMÁCIA SÃO JOÃO - IBITIRANGA     ",
        "         ORG: Jossana & Jackson         ",
        "            (87) 9 9188-0710            ",
        "     Comprovante Não Fiscal de Venda    ",
        "========================================",
        f"Pedido: #{venda_id:04d}  Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
    ]
    if cliente:
        linhas.append(f"Cliente: {cliente}")

    linhas.append("----------------------------------------")
    linhas.append("CÓD / DESCRIÇÃO")
    linhas.append("QTD x UNITÁRIO                  SUBTOTAL")
    linhas.append("----------------------------------------")

    for item in itens:
        sub = item["qtd"] * item["preco"]
        linhas.append(f"{item['codigo']} - {item['descricao'][:26]}")
        qtd_unit = f"{item['qtd']} x R$ {item['preco']:.2f}".replace(".", ",")
        sub_str = f"R$ {sub:.2f}".replace(".", ",")
        linhas.append(f"{qtd_unit:<24}{sub_str:>16}")

    linhas.append("========================================")
    total_str = f"R$ {total:.2f}".replace(".", ",")
    linhas.append(f"TOTAL:{total_str:>34}")
    linhas.append(f"Pagamento: {forma_pgto}")

    if forma_pgto == "Dinheiro" and recebido is not None and recebido >= total:
        troco = recebido - total
        linhas.append(f"Recebido: R$ {recebido:.2f}".replace(".", ","))
        linhas.append(f"Troco:    R$ {troco:.2f}".replace(".", ","))

    linhas.append("========================================")
    linhas.append("     Obrigado pela preferência!         ")
    return "\n".join(linhas)

# Janela de confirmação ("Deseja imprimir?") e seleção de impressora
'''def perguntar_e_imprimir(parent, venda_id, itens, total, forma_pgto, cliente="", recebido=None):
    caixa = QMessageBox(parent)
    caixa.setIcon(QMessageBox.Icon.Question)
    caixa.setWindowTitle("Venda Concluída")
    caixa.setText("Venda finalizada e estoque atualizado com sucesso!\n\nDeseja imprimir o comprovante?")
    btn_sim = caixa.addButton("Sim, imprimir", QMessageBox.ButtonRole.YesRole)
    btn_nao = caixa.addButton("Não", QMessageBox.ButtonRole.NoRole)
    caixa.setDefaultButton(btn_sim)
    caixa.exec()

    if caixa.clickedButton() != btn_sim:
        return

    impressora = QPrinter(QPrinter.PrinterMode.HighResolution)
    dialogo = QPrintDialog(impressora, parent)
    dialogo.setWindowTitle("Escolher Impressora")

    if dialogo.exec() == QPrintDialog.DialogCode.Accepted:
        texto = gerar_texto_cupom(venda_id, itens, total, forma_pgto, cliente, recebido)
        doc = QTextDocument()
        fonte = QFont("Courier New", 9)
        doc.setDefaultFont(fonte)
        doc.setPlainText(texto)
        doc.print_(impressora)
        '''
'''def perguntar_e_imprimir(parent, venda_id, itens, total, forma_pgto, cliente="", recebido=None):
    caixa = QMessageBox(parent)
    caixa.setIcon(QMessageBox.Icon.Question)
    caixa.setWindowTitle("Venda Concluída")
    caixa.setText("Venda finalizada e estoque atualizado com sucesso!\n\nDeseja imprimir o comprovante?")
    btn_sim = caixa.addButton("Sim, imprimir", QMessageBox.ButtonRole.YesRole)
    btn_nao = caixa.addButton("Não", QMessageBox.ButtonRole.NoRole)
    caixa.setDefaultButton(btn_sim)
    caixa.exec()

    if caixa.clickedButton() != btn_sim:
        return

    texto = gerar_texto_cupom(venda_id, itens, total, forma_pgto, cliente, recebido)
    doc = QTextDocument()
    doc.setDefaultFont(QFont("Courier New", 10))
    doc.setPlainText(texto)

    impressora = QPrinter(QPrinter.PrinterMode.HighResolution)
    preview = QPrintPreviewDialog(impressora, parent)
    preview.setWindowTitle("Visualizar e Imprimir Comprovante")
    preview.resize(850, 750)
    preview.paintRequested.connect(doc.print_)

    def imprimir_agora():
        dlg = QPrintDialog(impressora, preview)
        if dlg.exec() == QPrintDialog.DialogCode.Accepted:
            doc.print_(impressora)
            preview.accept()

    btn_imprimir = QPushButton("🖨️ Escolher Impressora e Imprimir")
    btn_imprimir.setStyleSheet("background-color: #16A34A; color: white; font-weight: bold; padding: 8px 16px;")
    btn_imprimir.clicked.connect(imprimir_agora)
    preview.layout().addWidget(btn_imprimir)

    preview.exec()
'''
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QComboBox, QPushButton
)

def perguntar_e_imprimir(parent, venda_id, itens, total, forma_pgto, cliente="", recebido=None):
    texto = gerar_texto_cupom(venda_id, itens, total, forma_pgto, cliente, recebido)

    janela = QDialog(parent)
    janela.setWindowTitle("Venda Concluída - Comprovante")
    janela.resize(420, 560)
    layout = QVBoxLayout(janela)

    lbl_ok = QLabel("✔ Venda finalizada e estoque atualizado!")
    lbl_ok.setStyleSheet("color: #16A34A; font-weight: bold; font-size: 14px;")
    layout.addWidget(lbl_ok)

    visor = QTextEdit()
    visor.setReadOnly(True)
    visor.setFont(QFont("Courier New", 10))
    visor.setPlainText(texto)
    layout.addWidget(visor)

    linha_imp = QHBoxLayout()
    linha_imp.addWidget(QLabel("Impressora:"))
    combo_imp = QComboBox()
    impressoras = QPrinterInfo.availablePrinterNames()
    combo_imp.addItems(impressoras)
    padrao = QPrinterInfo.defaultPrinterName()
    if padrao in impressoras:
        combo_imp.setCurrentText(padrao)
    linha_imp.addWidget(combo_imp, stretch=1)
    layout.addLayout(linha_imp)

    botoes = QHBoxLayout()
    btn_imprimir = QPushButton("Imprimir Comprovante")
    btn_imprimir.setStyleSheet("background-color: #16A34A; color: white; font-weight: bold; padding: 10px;")

    btn_fechar = QPushButton("Não Imprimir (Fechar)")
    btn_fechar.setStyleSheet("background-color: #64748B; color: white; padding: 10px;")
    btn_fechar.clicked.connect(janela.reject)

    def executar_impressao():
        if combo_imp.currentText():
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setPrinterName(combo_imp.currentText())
            doc = QTextDocument()
            doc.setDefaultFont(QFont("Courier New", 9))
            doc.setPlainText(texto)
            doc.print_(printer)
        janela.accept()

    btn_imprimir.clicked.connect(executar_impressao)
    botoes.addWidget(btn_imprimir)
    botoes.addWidget(btn_fechar)
    layout.addLayout(botoes)

    janela.exec()


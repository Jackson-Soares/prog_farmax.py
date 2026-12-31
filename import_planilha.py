import os
import pandas as pd
from banco import Sessao, Produto

# 1. Coloque o caminho ou nome da sua planilha Excel aqui
ARQUIVO_EXCEL = "produtos.xlsx"

# 2. Ajuste o lado direito com o nome EXATO das colunas da sua planilha
MAPA_COLUNAS = {
    "codigo": "Código",               # Obrigatório
    "marca": "Marca",                 # Opcional (se não tiver na planilha, deixe "")
    "descricao": "Descrição",         # Obrigatório
    "validade": "Validade",           # Ex: 25/10/2027
    "preco_custo": "Preço de Custo",  # Opcional
    "porcentagem": "Margem",          # Opcional
    "preco": "Preço de Venda",        # Obrigatório
    "estoque": "Estoque",             # Opcional
    "localizacao": "Prateleira",      # Opcional
    "indicacao": "Indicação",
    "posologia": "Posologia",
    "contraindicacao": "Contraindicações",
}

def limpar_texto(valor):
    if pd.isna(valor):
        return ""
    return str(valor).strip()

def limpar_numero(valor):
    if pd.isna(valor) or str(valor).strip() == "":
        return 0.0
    texto = str(valor).replace("R$", "").replace("%", "").replace(",", ".").strip()
    try:
        return float(texto)
    except ValueError:
        return 0.0

def importar():
    if not os.path.exists(ARQUIVO_EXCEL):
        print(f"Arquivo '{ARQUIVO_EXCEL}' não encontrado na pasta!")
        return

    df = pd.read_excel(ARQUIVO_EXCEL, dtype=str)
    adicionados = 0
    ignorados = 0

    with Sessao() as sessao:
        for _, linha in df.iterrows():
            codigo = limpar_texto(linha.get(MAPA_COLUNAS["codigo"], ""))
            descricao = limpar_texto(linha.get(MAPA_COLUNAS["descricao"], ""))

            if not codigo or not descricao:
                ignorados += 1
                continue

            # Pula se o código de barras já existir no banco
            if sessao.get(Produto, codigo) is not None:
                print(f"Já cadastrado (ignorado): {codigo} - {descricao}")
                ignorados += 1
                continue

            custo = limpar_numero(linha.get(MAPA_COLUNAS["preco_custo"], 0))
            margem = limpar_numero(linha.get(MAPA_COLUNAS["porcentagem"], 0))
            venda = limpar_numero(linha.get(MAPA_COLUNAS["preco"], 0))

            # Se a planilha tiver custo e margem, mas não preço de venda, calcula sozinho
            if venda == 0 and custo > 0 and margem > 0:
                venda = round(custo * (1 + margem / 100), 2)

            estoque = int(limpar_numero(linha.get(MAPA_COLUNAS["estoque"], 0)))

            produto = Produto(
                codigo=codigo,
                marca=limpar_texto(linha.get(MAPA_COLUNAS["marca"], "")),
                descricao=descricao,
                validade=limpar_texto(linha.get(MAPA_COLUNAS["validade"], "01/01/2028")),
                preco_custo=custo,
                porcentagem=margem,
                preco=venda,
                estoque=estoque,
                localizacao=limpar_texto(linha.get(MAPA_COLUNAS["localizacao"], "")),
                indicacao=limpar_texto(linha.get(MAPA_COLUNAS["indicacao"], "")),
                posologia=limpar_texto(linha.get(MAPA_COLUNAS["posologia"], "")),
                contraindicacao=limpar_texto(linha.get(MAPA_COLUNAS["contraindicacao"], "")),
            )
            sessao.add(produto)
            adicionados += 1

        sessao.commit()

    print(f"\nConcluído! {adicionados} produtos importados | {ignorados} ignorados.")

if __name__ == "__main__":
    importar()

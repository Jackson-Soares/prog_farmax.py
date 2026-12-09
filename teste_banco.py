from sqlalchemy import select
from banco import Sessao, Produto
 
with Sessao() as sessao:
    novo = Produto(
        codigo="7891234567890",
        descricao="Dipirona 500mg",
        validade="01/12/2027",
        preco=8.50,
        estoque=20,
    )
    sessao.add(novo)
    sessao.commit()
 
    produtos = sessao.scalars(select(Produto)).all()
    for produto in produtos:
        print(produto.codigo, produto.descricao, produto.preco, produto.estoque)
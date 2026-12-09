from sqlalchemy import create_engine, String, Float, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
 
# 1) Engine: a ligação com o arquivo do banco
engine = create_engine("sqlite:///farmax.db")
 
# 2) Base: a "mãe" de todas as fichas
class Base(DeclarativeBase):
    pass
 
# 3) Model: a ficha do produto
class Produto(Base):
    __tablename__ = "produtos"
 
    codigo: Mapped[str] = mapped_column(String(50), primary_key=True)
    descricao: Mapped[str] = mapped_column(String(200))
    validade: Mapped[str] = mapped_column(String(10))
    preco: Mapped[float] = mapped_column(Float)
    estoque: Mapped[int] = mapped_column(Integer, default=0)
    indicacao: Mapped[str] = mapped_column(Text, default="")
    posologia: Mapped[str] = mapped_column(Text, default="")
    contraindicacao: Mapped[str] = mapped_column(Text, default="")
# 4) Cria a tabela no arquivo, se ela ainda não existir
Base.metadata.create_all(engine)
 
# 5) Sessao: o balcão de trabalho
Sessao = sessionmaker(bind=engine)

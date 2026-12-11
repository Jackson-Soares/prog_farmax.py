import sys
import os
from sqlalchemy import create_engine, String, Float, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

# Garante que o banco fique na pasta do .exe (ou do script, durante testes)
if getattr(sys, 'frozen', False):
    pasta_base = os.path.dirname(sys.executable)
else:
    pasta_base = os.path.dirname(os.path.abspath(__file__))

caminho_banco = os.path.join(pasta_base, "farmax.db")
engine = create_engine(f"sqlite:///{caminho_banco}")

class Base(DeclarativeBase):
    pass

class Produto(Base):
    __tablename__ = "produtos"

    codigo: Mapped[str] = mapped_column(String(50), primary_key=True)
    marca: Mapped[str] = mapped_column(String(120), default="")
    descricao: Mapped[str] = mapped_column(String(200))
    validade: Mapped[str] = mapped_column(String(10))
    preco_custo: Mapped[float] = mapped_column(Float, default=0.0)
    porcentagem: Mapped[float] = mapped_column(Float, default=0.0)
    preco: Mapped[float] = mapped_column(Float)
    estoque: Mapped[int] = mapped_column(Integer, default=0)
    indicacao: Mapped[str] = mapped_column(Text, default="")
    posologia: Mapped[str] = mapped_column(Text, default="")
    contraindicacao: Mapped[str] = mapped_column(Text, default="")

Base.metadata.create_all(engine)

Sessao = sessionmaker(bind=engine)

import sys
import os
from datetime import datetime
from sqlalchemy import create_engine, String, Float, Integer, Text, ForeignKey, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship
from sqlalchemy import create_engine, String, Float, Integer, Text, ForeignKey, DateTime, Date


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
    localizacao: Mapped[str] = mapped_column(String(50), default="")
    indicacao: Mapped[str] = mapped_column(Text, default="")
    posologia: Mapped[str] = mapped_column(Text, default="")
    contraindicacao: Mapped[str] = mapped_column(Text, default="")

class Venda(Base):
    __tablename__ = "vendas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    cliente_identificacao: Mapped[str] = mapped_column(String(150), default="")
    forma_pagamento: Mapped[str] = mapped_column(String(30), default="")
    total: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="ABERTA")  # "ABERTA" (salva) ou "FINALIZADA"

    itens: Mapped[list["ItemVenda"]] = relationship(
        back_populates="venda", cascade="all, delete-orphan"
    )

class ItemVenda(Base):
    __tablename__ = "itens_venda"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    venda_id: Mapped[int] = mapped_column(ForeignKey("vendas.id"))
    produto_codigo: Mapped[str] = mapped_column(ForeignKey("produtos.codigo"))
    descricao: Mapped[str] = mapped_column(String(200))
    quantidade: Mapped[int] = mapped_column(Integer)
    preco_unitario: Mapped[float] = mapped_column(Float)
    subtotal: Mapped[float] = mapped_column(Float)

    venda: Mapped["Venda"] = relationship(back_populates="itens")

class Sangria(Base):
    __tablename__ = "sangrias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    valor: Mapped[float] = mapped_column(Float)
    motivo: Mapped[str] = mapped_column(String(200), default="")

class FechamentoCaixa(Base):
    __tablename__ = "fechamentos_caixa"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_fechamento: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    total_dinheiro: Mapped[float] = mapped_column(Float, default=0.0)
    total_pix: Mapped[float] = mapped_column(Float, default=0.0)
    total_debito: Mapped[float] = mapped_column(Float, default=0.0)
    total_credito: Mapped[float] = mapped_column(Float, default=0.0)
    total_crediario: Mapped[float] = mapped_column(Float, default=0.0)
    total_sangrias: Mapped[float] = mapped_column(Float, default=0.0)
    saldo_esperado_gaveta: Mapped[float] = mapped_column(Float, default=0.0)
    valor_contado_gaveta: Mapped[float] = mapped_column(Float, default=0.0)
    diferenca: Mapped[float] = mapped_column(Float, default=0.0)
    observacao: Mapped[str] = mapped_column(Text, default="")

class LancamentoFinanceiro(Base):
    __tablename__ = "lancamentos_financeiros"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    categoria: Mapped[str] = mapped_column(String(40))  # Compras, Promissórias, Saídas, Transporte
    valor: Mapped[float] = mapped_column(Float)
    anotacao: Mapped[str] = mapped_column(String(250), default="")

class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(150))
    cpf: Mapped[str] = mapped_column(String(20), default="")
    telefone: Mapped[str] = mapped_column(String(30), default="")
    endereco: Mapped[str] = mapped_column(String(200), default="")
    observacao: Mapped[str] = mapped_column(String(250), default="")

Base.metadata.create_all(engine)

Sessao = sessionmaker(bind=engine)

from sqlalchemy import Column, String, Float, Integer, ForeignKey
from .database import Base

class Operadora(Base):
    __tablename__ = "operadoras"
    cnpj = Column(String(14), primary_key=True, index=True)
    registro_ans = Column(String(20))
    razao_social = Column(String(255))
    uf = Column(String(2))
    modalidade = Column(String(100)) 

class Despesa(Base):
    __tablename__ = "despesas_consolidadas"
    id = Column(Integer, primary_key=True, index=True)
    cnpj = Column(String(14), ForeignKey("operadoras.cnpj"))
    ano = Column(Integer)
    trimestre = Column(Integer)
    valor_despesa = Column(Float)
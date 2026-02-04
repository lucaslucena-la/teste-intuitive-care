from fastapi import FastAPI, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, database
from fastapi.middleware.cors import CORSMiddleware
import re

app = FastAPI(title="Intuitive Care API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "mensagem": "API Intuitive Care Online",
        "documentacao": "/docs",
        "versao": "1.0.0"
    }

@app.get("/operadoras")
def search_operadoras(
    busca: str = Query(None, description="Nome, Registro ANS ou CNPJ"),
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(database.get_db)
):
    query = db.query(models.Operadora)
    
    if busca:
        # Se a busca tiver números, vamos tentar limpar para buscar pelo CNPJ real
        busca_limpa = re.sub(r'\D', '', busca)
        
        # Se a busca limpa tiver cara de CNPJ (até 14 dígitos), buscamos por ela também
        if busca_limpa and len(busca_limpa) <= 14:
            # zfill garante que se ele digitar cnpj curto com zeros à esquerda no banco, ele ache
            cnpj_busca = busca_limpa.zfill(14) 
            query = query.filter(
                (models.Operadora.razao_social.ilike(f"%{busca}%")) | 
                (models.Operadora.registro_ans.like(f"%{busca}%")) |
                (models.Operadora.cnpj.like(f"%{busca_limpa}%")) |
                (models.Operadora.cnpj == cnpj_busca)
            )
        else:
            # Busca apenas por texto na Razão Social ou Registro ANS
            query = query.filter(
                (models.Operadora.razao_social.ilike(f"%{busca}%")) | 
                (models.Operadora.registro_ans.like(f"%{busca}%"))
            )
    
    total = query.count()
    results = query.offset(skip).limit(limit).all()
    
    return {"total": total, "dados": results}

@app.get("/api/estatisticas/uf")
def stats_por_uf(db: Session = Depends(database.get_db)):
    # Esta query faz o Join entre Operadoras e Despesas para somar por UF
    resultados = db.query(
        models.Operadora.uf, 
        func.sum(models.Despesa.valor_despesa).label("total")
    ).join(models.Despesa, models.Operadora.cnpj == models.Despesa.cnpj)\
     .group_by(models.Operadora.uf)\
     .filter(models.Operadora.uf != 'ND')\
     .all()
    
    # Transforma em um dicionário { "SP": 1500.0, "RJ": 1200.0 }
    return {r[0]: float(r[1]) for r in resultados if r[0]}
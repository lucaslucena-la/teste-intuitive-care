import pandas as pd
from sqlalchemy import create_engine, text
import os

DB_URL = os.getenv(
    "SQLALCHEMY_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/intuitive_care_db"
)

def carregar_csv_seguro(caminho, **kwargs):
    try:
        return pd.read_csv(caminho, encoding='utf-8', **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(caminho, encoding='latin-1', **kwargs)

def load_to_postgres():
    print("--- ETAPA 3.3: CARGA NO POSTGRESQL ---")
    try:
        engine = create_engine(DB_URL)
        
        # Leitura segura dos dois arquivos necessários 
        df = carregar_csv_seguro('data/processed/enriquecido_despesas.csv', dtype={'CNPJ': str})
        df_agg = carregar_csv_seguro('data/processed/despesas_agregadas.csv')

        # Limpeza de CNPJ
        df['CNPJ'] = df['CNPJ'].str.replace(r'\D', '', regex=True).str.zfill(14).str.slice(0, 14)

        # Preparação Operadoras
        df_op = df[['CNPJ', 'RegistroANS', 'RazaoSocial', 'UF', 'Modalidade']].drop_duplicates(subset=['CNPJ']).copy()
        df_op.columns = ['cnpj', 'registro_ans', 'razao_social', 'uf', 'modalidade']
        
        # Preparação Despesas
        df_fatos = df[['CNPJ', 'Ano', 'Trimestre', 'Valor Despesas']].copy()
        df_fatos.columns = ['cnpj', 'ano', 'trimestre', 'valor_despesa']
        df_fatos['valor_despesa'] = pd.to_numeric(df_fatos['valor_despesa'], errors='coerce').fillna(0)

        # Preparação Agregados 
        df_agg.columns = ['razao_social', 'uf', 'total_despesas', 'media_trimestral', 'desvio_padrao']

        with engine.connect() as conn:
            print("Limpando tabelas anteriores...")
            # CASCADE limpa tabelas dependentes 
            conn.execute(text("TRUNCATE TABLE despesas_consolidadas, operadoras, despesas_agregadas CASCADE;"))
            conn.commit()

        print("Inserindo dados no PostgreSQL...")
        # Ordem de inserção respeitando PK/FK
        df_op.to_sql('operadoras', engine, if_exists='append', index=False)
        df_fatos.to_sql('despesas_consolidadas', engine, if_exists='append', index=False)
        df_agg.to_sql('despesas_agregadas', engine, if_exists='append', index=False)
        
        print(f"Sucesso! {len(df_op)} operadoras e {len(df_fatos)} despesas carregadas.")

    except Exception as e:
        print(f"Erro fatal na carga: {e}")

if __name__ == "__main__":
    load_to_postgres()
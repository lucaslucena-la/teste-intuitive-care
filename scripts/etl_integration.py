import os
import zipfile
import requests
import pandas as pd
import glob
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# Configurações de diretórios
BASE_URL = "https://dadosabertos.ans.gov.br/FTP/PDA/demonstracoes_contabeis/"
RAW_DIR = "data/raw"
EXTRACT_DIR = "data/extracted"
PROCESSED_DIR = "data/processed"

def get_last_3_quarters():
    """1.1. Identifica dinamicamente os 3 últimos trimestres disponíveis."""

    print("Buscando trimestres no portal da ANS...\n")
    try:
        response = requests.get(BASE_URL, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        years = sorted([a['href'] for a in soup.find_all('a') if a['href'].rstrip('/').isdigit()], reverse=True)
        
        targets = []
        for year in years:
            year_url = urljoin(BASE_URL, year)
            resp_year = requests.get(year_url, timeout=30)
            soup_year = BeautifulSoup(resp_year.text, 'html.parser')
            links = sorted([a['href'] for a in soup_year.find_all('a') if 'T' in a['href'].upper()], reverse=True)
            for link in links:
                targets.append(urljoin(year_url, link))
                if len(targets) == 3: return targets
        return targets
    except Exception as e:
        print(f"Erro ao acessar API da ANS: {e}")
        return []

def download_and_extract():
    """1.2. Baixa e extrai os arquivos ZIP automaticamente."""
    
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(EXTRACT_DIR, exist_ok=True)

    quarters = get_last_3_quarters()
    for url in quarters:
        local_filename = url.split('/')[-1]
        path = os.path.join(RAW_DIR, local_filename)
        
        print(f"Baixando: {local_filename}")
        with requests.get(url, stream=True) as r:
            r.raise_for_status()
            with open(path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192): f.write(chunk)
        
        try:
            with zipfile.ZipFile(path, 'r') as zip_ref:
                # Extrai para uma pasta com o nome do arquivo para manter organização
                sub_dir = os.path.join(EXTRACT_DIR, local_filename.replace('.zip', ''))
                zip_ref.extractall(sub_dir)
                print(f"Extraído com sucesso: {local_filename}")
        except zipfile.BadZipFile:
            print(f"Erro: Arquivo {local_filename} corrompido.")

def normalize_columns(df):
    """Normaliza nomes de colunas para lidar com variações da ANS."""

    mapping = {
        'CNPJ_OPERADORA': 'CNPJ',
        'REG_ANS': 'CNPJ', # Fallback comum
        'RAZAO_SOCIAL': 'RazaoSocial',
        'NOME_OPERADORA': 'RazaoSocial',
        'VL_SALDO_FINAL': 'Valor Despesas',
        'VALOR': 'Valor Despesas'
    }
    
    df.columns = [str(col).strip().upper() for col in df.columns]
    
    # Renomeia o que encontrar com base no mapeamento
    for old_col, new_col in mapping.items():
        if old_col in df.columns:
            df.rename(columns={old_col: new_col}, inplace=True)
            
    # Busca heurística por despesas 
    if 'Valor Despesas' not in df.columns:
        for col in df.columns:
            if any(term in col for term in ['SINISTRO', 'EVENTO', 'DESPESA', 'SALDO']):
                df.rename(columns={col: 'Valor Despesas'}, inplace=True)
                break
    return df

def process_and_consolidate():
    """1.2 e 1.3: Processamento incremental e consolidação com análise de inconsistências."""
    
    all_files = glob.glob(f"{EXTRACT_DIR}/**/*.*", recursive=True)
    target_files = [f for f in all_files if f.lower().endswith(('.csv', '.txt'))]
    
    print(f"\nArquivos para análise: {len(target_files)}")
    consolidated_list = []

    for file_path in target_files:
        print(f"Processando: {os.path.basename(file_path)}")
        try:
            # Trade-off Técnico: Processamento Incremental (chunksize) para volume de dados 
            chunks = pd.read_csv(file_path, sep=None, engine='python', chunksize=100000, encoding='utf-8', on_bad_lines='skip')
            
            for chunk in chunks:
                chunk = normalize_columns(chunk)
                
                # Identifica Ano e Trimestre pelo caminho da pasta
                folder_name = os.path.basename(os.path.dirname(file_path))
                chunk['Trimestre'] = folder_name[0] if 'T' in folder_name else '1'
                chunk['Ano'] = folder_name[2:6] if len(folder_name) >= 6 else '2025'

                # Validação mínima de colunas obrigatórias
                required = ['CNPJ', 'RazaoSocial', 'Valor Despesas']
                for col in required:
                    if col not in chunk.columns: chunk[col] = None

                # Análise Crítica: Tratamento de valores 
                if 'Valor Despesas' in chunk.columns:
                    chunk['Valor Despesas'] = pd.to_numeric(chunk['Valor Despesas'], errors='coerce').fillna(0)
                    chunk['Valor Despesas'] = chunk['Valor Despesas'].abs() # Converte negativos para positivos

                # Filtragem e adição à lista
                valid_cols = ['CNPJ', 'RazaoSocial', 'Trimestre', 'Ano', 'Valor Despesas']
                consolidated_list.append(chunk[valid_cols])
                
        except Exception as e:
            print(f"Aviso no arquivo {file_path}: {e}")

    if not consolidated_list: return None

    # Consolidação Final
    df_final = pd.concat(consolidated_list, ignore_index=True)
    df_final = df_final.dropna(subset=['CNPJ'])

    # 1.3. Tratamento de CNPJs duplicados
    # Agrupa por CNPJ e Período, somando despesas e mantendo a primeira Razão Social
    df_final = df_final.groupby(['CNPJ', 'Trimestre', 'Ano']).agg({
        'RazaoSocial': 'first',
        'Valor Despesas': 'sum'
    }).reset_index()

    return df_final

if __name__ == "__main__":
    print("--- ETAPA 1: INTEGRAÇÃO E CONSOLIDAÇÃO ---\n")
    
    # Comente a linha abaixo se já tiver baixado os arquivos para testar apenas a consolidação
    download_and_extract() 
    
    df_result = process_and_consolidate()
    
    if df_result is not None:
        os.makedirs(PROCESSED_DIR, exist_ok=True)
        output_csv = os.path.join(PROCESSED_DIR, "consolidado_despesas.csv")
        df_result.to_csv(output_csv, index=False, encoding='utf-8')
        
        # Gerar o ZIP final [cite: 52]
        output_zip = os.path.join(PROCESSED_DIR, "consolidado_despesas.zip")
        with zipfile.ZipFile(output_zip, 'w') as z:
            z.write(output_csv, arcname="consolidado_despesas.csv")
            
        print(f"\nSucesso! Arquivo gerado em: {output_zip}")
        print(f"Total de registros consolidados: {len(df_result)}")
    else:
        print("\nErro: Não foi possível consolidar os dados. Verifique os arquivos extraídos.")
import pandas as pd
import requests
import io
import os
import re

# ==================================================
# CORREÇÃO DE PROBLEMAS DE ENCODING (MOJIBAKE)
# ==================================================

def corrigir_mojibake(texto):
    """
    Corrige textos latin-1 que foram interpretados como UTF-8.
    Ex: 'SAÃDE' -> 'SAÚDE'
    """
    if pd.isna(texto) or not isinstance(texto, str):
        return texto
    try:
        return texto.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


# ==================================================
# LIMPEZA DE TEXTO PARA EXIBIÇÃO (PRESERVA ACENTOS)
# ==================================================

def limpar_texto_exibicao(texto):
    """
    Limpa texto mantendo fidelidade ao dado original:
    - corrige encoding quebrado
    - remove caracteres invisíveis
    - remove espaços duplicados
    """
    if pd.isna(texto) or not isinstance(texto, str):
        return "Operadora não identificada"

    texto = texto.strip()

    # PASSO CRÍTICO: corrigir encoding quebrado
    texto = corrigir_mojibake(texto)

    # Remove caracteres de controle invisíveis
    texto = re.sub(r'[\x00-\x1F\x7F]', '', texto)

    # Remove espaços duplicados
    texto = re.sub(r'\s+', ' ', texto)

    return texto


# ==================================================
# VALIDAÇÃO BÁSICA DE CNPJ
# ==================================================

def validar_cnpj_basico(cnpj):
    if pd.isna(cnpj):
        return None

    num = re.sub(r'\D', '', str(cnpj))
    num = num.replace('.0', '')

    return num.zfill(14) if len(num) >= 11 else None


# ==================================================
# PIPELINE PRINCIPAL
# ==================================================

def run_transformation():
    print("--- ETAPA 2: TRANSFORMAÇÃO, VALIDAÇÃO E ENRIQUECIMENTO ---")

    try:
        # 1. Carregar consolidado da etapa 1
        df = pd.read_csv('data/processed/consolidado_despesas.csv', dtype=str)

        # 2. Validação de valores
        df['Valor Despesas'] = pd.to_numeric(df['Valor Despesas'], errors='coerce').fillna(0)
        df = df[df['Valor Despesas'] > 0]

        # Normalização da chave para join
        df['RegistroANS'] = df['CNPJ'].str.replace(r'\.0$', '', regex=True).str.strip()
        df['RegistroANS'] = df['RegistroANS'].str.lstrip('0')

        # 3. Download do cadastro oficial da ANS
        url = (
            "https://dadosabertos.ans.gov.br/FTP/PDA/"
            "operadoras_de_plano_de_saude_ativas/Relatorio_cadop.csv"
        )

        response = requests.get(url, timeout=30)

        df_cad = pd.read_csv(
            io.BytesIO(response.content),
            sep=';',
            encoding='latin-1',
            dtype=str,
            on_bad_lines='skip'
        )

        df_cad.columns = [c.strip().upper() for c in df_cad.columns]

        df_cad['RegistroANS'] = (
            df_cad['REGISTRO_OPERADORA']
            .str.lstrip('0')
            .str.strip()
        )

        df_helper = df_cad[['RegistroANS', 'CNPJ', 'RAZAO_SOCIAL', 'UF', 'MODALIDADE']].copy()

        # 4. Join enriquecido
        df_final = pd.merge(
            df.drop(columns=['CNPJ', 'RazaoSocial']),
            df_helper,
            on='RegistroANS',
            how='left'
        )

        print("Tratando textos e CNPJs...")

        # 5. CNPJ
        df_final['CNPJ_Limpo'] = df_final['CNPJ'].apply(validar_cnpj_basico)
        df_final['CNPJ_Limpo'] = df_final['CNPJ_Limpo'].fillna('00000000000000')

        # 6. Limpeza de textos (preservando acentos)
        df_final['RazaoSocial'] = df_final['RAZAO_SOCIAL'].apply(limpar_texto_exibicao)
        df_final['Modalidade'] = df_final['MODALIDADE'].apply(limpar_texto_exibicao)

        # UF fallback
        df_final['UF'] = df_final['UF'].fillna('ND')

        # 7. Dataset final
        df_enriquecido = df_final[
            [
                'CNPJ_Limpo',
                'RegistroANS',
                'RazaoSocial',
                'UF',
                'Modalidade',
                'Ano',
                'Trimestre',
                'Valor Despesas'
            ]
        ].copy()

        df_enriquecido.columns = [
            'CNPJ',
            'RegistroANS',
            'RazaoSocial',
            'UF',
            'Modalidade',
            'Ano',
            'Trimestre',
            'Valor Despesas'
        ]

        os.makedirs("data/processed", exist_ok=True)
        df_enriquecido.to_csv(
            'data/processed/enriquecido_despesas.csv',
            index=False,
            encoding='utf-8'
        )

        print(f"Sucesso! Processados {len(df_enriquecido)} registros.")
        print(
            "Registros sem match no cadastro:",
            (df_enriquecido['CNPJ'] == '00000000000000').sum()
        )

    except Exception as e:
        print(f"Erro na transformação: {e}")


if __name__ == "__main__":
    run_transformation()

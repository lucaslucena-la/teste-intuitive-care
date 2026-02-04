import pandas as pd
import numpy as np

def run_aggregation():
    print("--- ETAPA 2.3: AGREGAÇÃO E ESTATÍSTICAS ---")
    df = pd.read_csv('data/processed/enriquecido_despesas.csv')
    
    # Agrupamento por RazaoSocial e UF
    agregado = df.groupby(['RazaoSocial', 'UF']).agg(
        Total_Despesas=('Valor Despesas', 'sum'),
        Media_Trimestral=('Valor Despesas', 'mean'),
        Desvio_Padrao=('Valor Despesas', 'std')
    ).reset_index()
    
    # Tratando o Desvio Padrão (se houver apenas 1 registro, vira NaN, mudamos para 0)
    agregado['Desvio_Padrao'] = agregado['Desvio_Padrao'].fillna(0)
    
    # Ordenação por Valor Total (Maior para Menor)
    agregado = agregado.sort_values(by='Total_Despesas', ascending=False)
    
    agregado.to_csv('data/processed/despesas_agregadas.csv', index=False, encoding='utf-8')
    print("Sucesso! Arquivo 'despesas_agregadas.csv' gerado.")

if __name__ == "__main__":
    run_aggregation()
# Teste Técnico Intuitive Care

Este projeto foi desenvolvido como parte do **processo seletivo para a vaga de estágio na Intuitive Care**.  
O objetivo é realizar o **processo completo de ETL (Extração, Transformação e Carga)**, **análise de dados via SQL** e a **exposição dessas informações através de uma API REST e uma interface Web**.

---

## 🏗️ Arquitetura e Estrutura do Projeto

O projeto segue uma estrutura modular, focada em **manutenibilidade**, **clareza de responsabilidades** e **facilidade de evolução**.

```text
📦 teste-intuitive-care
 ┣ 📂 backend
 ┃ ┣ 📜 database.py              # Configuração da conexão SQLAlchemy
 ┃ ┣ 📜 models.py                # Definição das tabelas (ORM)
 ┃ ┣ 📜 main.py                  # Endpoints da API FastAPI
 ┃ ┗ 📜 __init__.py              # Inicialização do pacote
 ┣ 📂 frontend
 ┃ ┗ 📜 index.html               # SPA (Vue.js 3 + Chart.js + Tailwind)
 ┣ 📂 scripts
 ┃ ┣ 📜 etl_integration.py       # ETL - Etapa 1: Download e consolidação
 ┃ ┣ 📜 etl_transformation.py    # ETL - Etapa 2: Limpeza e enriquecimento
 ┃ ┣ 📜 etl_aggregation.py       # ETL - Etapa 2.3: Métricas estatísticas
 ┃ ┣ 📜 database_load.py         # ETL - Etapa 3.3: Carga no PostgreSQL
 ┣ 📂 sql               # Scripts SQL puros (DDL e Analíticos)
 ┃  ┣ 📜 schema.sql             # Criação das tabelas e índices
 ┃  ┗ 📜 queries_analiticas.sql # Consultas solicitadas no item 3.4 
 ┣ 📂 data
 ┃ ┣ 📂 raw                      # Dados brutos (ZIPs e CSVs da ANS)
 ┃ ┗ 📂 processed                # Dados tratados e agregados
 ┣ 📜 Postman_Collection.json    # Coleção de testes da API
 ┣ 📜 requirements.txt           # Dependências Python
 ┗ 📜 README.md                  # Documentação do projeto
```

## 🛠️ Guia de Instalação e Execução

**O projeto pode ser executado localmente (sem Docker) ou integralmente via Docker, conforme preferência do avaliador.**

### Pré-requisitos Para Execução Local

- Python 3.10 ou superior.

- Banco de Dados PostgreSQL.

- Ambiente Virtual (Venv) recomendado.


### Preparação do Banco de Dados (PostgreSQL)
Antes de rodar os scripts, você precisa configurar o acesso ao seu banco de dados local.

1. Criar um banco de dados no PostgreSQL:
  ```sql
  CREATE DATABASE intuitive_care_db;
  ```

2. Executar o script de criação das tabelas (DDL):
  ```bash
  psql -U seu_usuario -d intuitive_care_db -f sql/schema.sql
  ```
  **Nota:** Substitua `seu_usuario` pelo seu usuário do PostgreSQL.

- **Configurações das credenciais**: Abra o arquivo ```backend/database.py``` e altere a variável ```SQLALCHEMY_DATABASE_URL``` com seu usuário e senha do PostgreSQL:

  ```
  SQLALCHEMY_DATABASE_URL = "postgresql://usuario:SUA_SENHA_AQUI@localhost:5432/intuitive_care_db"
  ```

  **Nota:** Certifique-se de que o serviço do PostgreSQL está rodando.


### Instalação

```bash
# Criar ambiente virtual
python -m venv venv
# Ativar venv (Windows)
.\venv\Scripts\activate
# Ativar venv (Linux/Mac)
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### Execução do Pipeline (ETL)

Executar os scripts ETL na ordem correta:

```bash
# Baixa e consolida os 3 últimos trimestres
1. python scripts/etl_integration.py

# Limpa nomes e valida CNPJs
2. python scripts/etl_transformation.py

# Calcula métricas estatísticas
3. python scripts/etl_aggregation.py

# Carrega os dados no PostgreSQL
4. python scripts/database_load.py
```

### 🌐 Servidor e Interface

#### 1. Iniciar o Backend (FastAPI)

```bash
# Iniciar o servidor FastAPI
uvicorn backend.main:app --reload
```

- A API estará disponível em: http://127.0.0.1:8000

- Documentação Swagger: http://127.0.0.1:8000/docs

#### 2. Acessar a Interface Web (Frontend)

**A interface foi construída como uma Single Page Application (SPA) para simplicidade de execução.**

- Navegue até o diretório `frontend/`

- Abra o arquivo `index.html` diretamente no navegador (duplo clique ou arrastar para o navegador).

- **Nota:** O Dashboard carregará automaticamente os dados e o gráfico assim que o Backend estiver online.

### Execução com Docker
 **Na raiz do projeto, execute:**
```bash
docker-compose up --build
```

**Fluxo de execução com docker**
1. Inicialização do PostgreSQL
2. Execução do script schema.sql (DDL)
3. Execução completa do pipeline ETL (integração, transformação, agregação e carga)
4. Inicialização da API FastAPI com o banco populado

**Após a conculusão, a API estará disponível em:** http://localhost:8000

**Documentação Swagger:** http://localhost:8000/docs

## 🧠 Decisões Técnicas e Trade-offs

### Processamento de Ficheiros
- Optou-se por processar os ficheiros CSV diretamente em Python utilizando Pandas, devido à sua eficiência e facilidade de uso para manipulação de dados tabulares.

- **Justificativa:** O volume de dados total (~2.400 linhas) é reduzido. O uso de Pandas permitiu operações de vetorização para limpeza de strings e joins eficientes, reduzindo o tempo de desenvolvimento sem comprometer a performance.

### Tratamento de Encoding e Acentuação (ANS)
- Durante o processamento dos dados cadastrais da ANS, foram identificados casos de mojibake (ex.: SAÃDE, ASSISTÃNCIA), causados por inconsistências históricas de encoding (latin-1 interpretado como UTF-8).

**Decisão adotada:**
- Implementação explícita de re-decodificação latin-1 → UTF-8
- Preservação total da acentuação e semântica dos textos
- Sanitização limitada à remoção de caracteres de controle e espaços inválidos

**Essa abordagem garante fidelidade ao dado oficial e evita perda de informação em campos como Razão Social e Modalidade.**

### Modelagem do Banco de Dados
- Decisão por uma modelagem relacional simples, com tabelas normalizadas para evitar redundâncias.

- Justificativa: Separação entre operadoras (dimensões) e despesas_consolidadas (factos). Esta abordagem segue as melhores práticas de Business Intelligence, facilitando a agregação de valores por UF ou Modalidade sem redundância de dados cadastrais.

### Frameworks Utilizados
- **Backend:** FastAPI foi escolhido pela sua velocidade de execução e suporte nativo a operações assíncronas. A validação automática de dados com Pydantic garante que o Frontend receba sempre o formato JSON esperado, evitando erros de interface.

## Análise Crítica de Inconsistências

-   **CNPJs sem Cadastro:** Mantidos com o identificador ``` 00000000000000``` para não omitir despesas reais que, por ventura, pertençam a operadoras não listadas no ficheiro de "Ativas".

-   **Precisão Monetária**: Utilizado o tipo DECIMAL no banco de dados para evitar perdas de precisão em somas de grandes volumes financeiros.

## Documentação da API (Postman)

**A coleção do Postman inclusa no arquivo `Postman_Collection.json` contém exemplos de:**

- **GET ```/operadoras:```** Filtro por texto ou CNPJ com paginação.

- **GET ```/api/estatisticas/us:```** Dados para o gráfico de barras.
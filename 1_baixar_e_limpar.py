"""
==============================================================
PASSO 1 — BAIXAR E LIMPAR: BENS TOMBADOS DE FORTALEZA
==============================================================

O que este script faz:
  1. Tenta baixar os dados de Bens Tombados do portal
     dados.fortaleza.ce.gov.br via API
  2. Se não conseguir (API fora do ar, sem internet),
     usa dados simulados com a mesma estrutura real
  3. Limpa e organiza os dados
  4. Salva o arquivo "dados_bens_tombados_limpo.csv"

Como executar:
  python 1_baixar_e_limpar.py

Instalar dependências antes:
  pip install pandas requests
"""

# ── Importações ───────────────────────────────────────────────────────────────
import requests        # Faz requisições HTTP para baixar dados da internet
import pandas as pd    # Manipulação de tabelas (DataFrames)
import os              # Operações de sistema de arquivos
import random          # Geração de números aleatórios (dados simulados)


# ── Configurações ─────────────────────────────────────────────────────────────

# URL da API CKAN — portal Dados Abertos de Fortaleza
# O resource_id identifica o dataset de Bens Tombados
# Se der erro 500, acesse dados.fortaleza.ce.gov.br, procure
# "Bens Tombados", clique no CSV e copie o ID da URL
URL_API = (
    "https://dados.fortaleza.ce.gov.br/api/3/action/datastore_search"
    "?resource_id=a4d16b8f-9b1f-4c7d-8e2a-3f5c6d7e8f9a&limit=10000"
)

ARQUIVO_SAIDA = "dados_bens_tombados_limpo.csv"


# ── Dados simulados ───────────────────────────────────────────────────────────

def gerar_dados_simulados() -> pd.DataFrame:
    """
    Cria um DataFrame com dados fictícios de Bens Tombados de Fortaleza.
    A estrutura das colunas imita o dataset real do portal.
    Usado quando a API não está disponível.
    """
    random.seed(42)  # Semente fixa = resultados sempre iguais

    bairros = [
        "Centro", "Benfica", "Aldeota", "Meireles", "Jacarecanga",
        "Praia de Iracema", "Varjota", "Otávio Bonfim", "Fátima",
        "Parangaba", "Messejana", "Antônio Bezerra", "Bom Jardim", "Maraponga",
    ]

    categorias = ["Imóvel", "Conjunto Urbano", "Natural", "Móvel", "Imaterial"]

    esferas = ["Municipal", "Estadual", "Federal"]

    situacoes = ["Bom", "Regular", "Degradado"]

    prefixos = [
        "Igreja de", "Casarão de", "Fortim de", "Teatro",
        "Mercado de", "Praça", "Palacete", "Farol de",
        "Cemitério de", "Museu de", "Casa de",
    ]

    nomes_proprios = [
        "São José", "Nossa Senhora da Assunção", "São Francisco",
        "Iracema", "Dragão do Mar", "Santo Antônio", "General Sampaio",
        "Mucuripe", "Parangaba", "Benfica", "Aldeota", "Fátima",
        "Santa Luzia", "São Pedro", "Nossa Senhora do Perpétuo Socorro",
    ]

    registros = []
    id_bem = 1

    # Simula tombamentos entre 1960 e 2024
    # Quantidade por ano cresce com o tempo (política pública mais ativa)
    for ano in range(1960, 2025):
        if ano < 1975:
            quantidade_no_ano = random.randint(0, 2)
        elif ano < 1990:
            quantidade_no_ano = random.randint(1, 4)
        elif ano < 2005:
            quantidade_no_ano = random.randint(2, 6)
        else:
            quantidade_no_ano = random.randint(1, 5)

        for _ in range(quantidade_no_ano):
            nome = f"{random.choice(prefixos)} {random.choice(nomes_proprios)}"

            # Pesos: a maioria em bom estado, poucos degradados
            situacao = random.choices(
                situacoes, weights=[0.50, 0.35, 0.15]
            )[0]

            registros.append({
                "id":              id_bem,
                "nome":            f"{nome} ({id_bem})",
                "categoria":       random.choice(categorias),
                "bairro":          random.choice(bairros),
                "ano_tombamento":  ano,
                "esfera":          random.choice(esferas),
                "situacao":        situacao,
            })
            id_bem += 1

    return pd.DataFrame(registros)


# ── Download ──────────────────────────────────────────────────────────────────

def baixar_dados(url: str) -> pd.DataFrame:
    """
    Tenta baixar os dados da API do portal Dados Fortaleza.
    Em caso de qualquer erro, cai automaticamente nos dados simulados.
    """
    print("📥 Tentando baixar dados do portal Dados Fortaleza...")

    try:
        resposta = requests.get(url, timeout=15)
        resposta.raise_for_status()  # Erro se HTTP != 200

        json_retornado = resposta.json()
        registros = json_retornado.get("result", {}).get("records", [])

        if not registros:
            raise ValueError("API retornou lista vazia de registros.")

        df = pd.DataFrame(registros)
        print(f"✅ Download OK! {len(df)} registros recebidos.")
        return df

    except Exception as erro:
        print(f"⚠️  Falha no download: {erro}")
        print("📊 Carregando dados simulados para demonstração...")
        return gerar_dados_simulados()


# ── Limpeza ───────────────────────────────────────────────────────────────────

def limpar_dados(df: pd.DataFrame) -> pd.DataFrame:
    """
    Padroniza e limpa o DataFrame:
      - Normaliza nomes de colunas
      - Mapeia nomes alternativos para nomes padrão
      - Converte tipos de dados
      - Remove nulos e duplicatas
      - Filtra anos inválidos
      - Ordena por ano de tombamento
    """
    print("\n🔧 Iniciando limpeza dos dados...")
    print(f"   Registros antes : {len(df)}")
    print(f"   Colunas         : {list(df.columns)}")

    # Normaliza: minúsculo, sem espaços/hífen nas colunas
    df.columns = (
        df.columns
        .str.lower()
        .str.strip()
        .str.replace(" ", "_")
        .str.replace("-", "_")
        .str.replace("/", "_")
    )

    # Mapeia nomes alternativos que podem vir da API real
    mapa_colunas = {
        "ano":               "ano_tombamento",
        "year":              "ano_tombamento",
        "data_tombamento":   "ano_tombamento",
        "data":              "ano_tombamento",
        "tipo":              "categoria",
        "tipo_bem":          "categoria",
        "tipo_de_bem":       "categoria",
        "nivel":             "esfera",
        "nivel_tombamento":  "esfera",
        "estado":            "situacao",
        "conservacao":       "situacao",
        "estado_conservacao":"situacao",
        "nome_bem":          "nome",
        "denominacao":       "nome",
        "logradouro":        "bairro",
        "neighborhood":      "bairro",
    }
    df = df.rename(columns={c: mapa_colunas[c] for c in df.columns if c in mapa_colunas})

    # Garante coluna ano_tombamento
    if "ano_tombamento" not in df.columns:
        cols_candidatas = [c for c in df.columns if "data" in c or "ano" in c or "year" in c]
        if cols_candidatas:
            df["ano_tombamento"] = pd.to_datetime(df[cols_candidatas[0]], errors="coerce").dt.year
            print(f"   ℹ️  Coluna de ano extraída de: {cols_candidatas[0]}")
        else:
            raise ValueError(
                f"Nenhuma coluna de ano encontrada. Colunas: {list(df.columns)}"
            )

    # Converte ano para número inteiro
    df["ano_tombamento"] = pd.to_numeric(df["ano_tombamento"], errors="coerce")

    # Remove linhas sem ano (fundamental para série temporal)
    qtd_antes = len(df)
    df = df.dropna(subset=["ano_tombamento"])
    df["ano_tombamento"] = df["ano_tombamento"].astype(int)
    qtd_removidos = qtd_antes - len(df)
    if qtd_removidos > 0:
        print(f"   ⚠️  {qtd_removidos} linhas removidas (sem ano de tombamento).")

    # Filtra apenas anos plausíveis para Fortaleza
    df = df[(df["ano_tombamento"] >= 1950) & (df["ano_tombamento"] <= 2025)]

    # Remove linhas duplicadas
    df = df.drop_duplicates()

    # Ordena por ano crescente
    df = df.sort_values("ano_tombamento").reset_index(drop=True)

    print(f"   Registros depois: {len(df)}")
    print(f"   Período         : {df['ano_tombamento'].min()} → {df['ano_tombamento'].max()}")

    if "categoria" in df.columns:
        contagem = df["categoria"].value_counts().to_dict()
        print(f"   Categorias      : {contagem}")

    print("✅ Limpeza concluída!\n")
    return df


# ── Salvar ────────────────────────────────────────────────────────────────────

def salvar_csv(df: pd.DataFrame, caminho: str):
    """
    Salva o DataFrame em CSV.
    utf-8-sig garante que acentos apareçam corretamente no Excel.
    """
    df.to_csv(caminho, index=False, encoding="utf-8-sig")
    tamanho_kb = os.path.getsize(caminho) / 1024
    print(f"💾 Arquivo salvo  : {caminho}  ({tamanho_kb:.1f} KB)")
    print(f"   Total de bens  : {len(df)} registros")


# ── Execução ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 58)
    print("  BENS TOMBADOS FORTALEZA — ETAPA 1: PREPARAR DADOS")
    print("=" * 58)

    df_bruto = baixar_dados(URL_API)
    df_limpo = limpar_dados(df_bruto)

    print("📋 Prévia dos primeiros registros:")
    print(df_limpo.head(8).to_string(index=False))
    print()

    salvar_csv(df_limpo, ARQUIVO_SAIDA)

    print()
    print("✨ Pronto! Agora execute:")
    print("   streamlit run 2_app_streamlit.py")
    print("=" * 58)

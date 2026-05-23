"""
==============================================================
PASSO 2 — DASHBOARD STREAMLIT: BENS TOMBADOS DE FORTALEZA
==============================================================

Como executar:
  streamlit run 2_app_streamlit.py

Instalar dependências:
  pip install streamlit pandas plotly scikit-learn
  pip install prophet   (opcional, melhora a previsão)
"""

# ── Importações ───────────────────────────────────────────────────────────────
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import date
import warnings
warnings.filterwarnings("ignore")


# ── Configuração da página ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bens Tombados — Fortaleza",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .titulo    { font-size:2.1rem; font-weight:700; color:#5a3e28; margin-bottom:0; }
    .subtitulo { font-size:1rem;   color:#888;      margin-top:0;  }
    .tab-icon  { font-size:1.1rem; }
</style>
""", unsafe_allow_html=True)

ANO_ATUAL = date.today().year


# ══════════════════════════════════════════════════════════════════════════════
# DADOS SIMULADOS COMPLEMENTARES
# (substituir por APIs reais quando disponíveis)
# ══════════════════════════════════════════════════════════════════════════════

@st.cache_data
def carregar_dados(caminho: str) -> pd.DataFrame:
    """Lê o CSV de bens tombados gerado pelo script 1."""
    df = pd.read_csv(caminho, encoding="utf-8-sig")
    df["ano_tombamento"] = pd.to_numeric(df["ano_tombamento"], errors="coerce")
    df = df.dropna(subset=["ano_tombamento"])
    df["ano_tombamento"] = df["ano_tombamento"].astype(int)
    return df


@st.cache_data
def gerar_coordenadas_bairros() -> dict:
    """
    Coordenadas aproximadas dos bairros de Fortaleza.
    Em produção, use uma API de geocodificação (ex: Nominatim/OSM).
    """
    return {
        "Centro":            (-3.7275, -38.5275),
        "Benfica":           (-3.7380, -38.5480),
        "Aldeota":           (-3.7350, -38.5050),
        "Meireles":          (-3.7260, -38.5010),
        "Jacarecanga":       (-3.7150, -38.5430),
        "Praia de Iracema":  (-3.7220, -38.5200),
        "Varjota":           (-3.7300, -38.4950),
        "Otávio Bonfim":     (-3.7170, -38.5320),
        "Fátima":            (-3.7520, -38.5330),
        "Parangaba":         (-3.7780, -38.5620),
        "Messejana":         (-3.8320, -38.4970),
        "Antônio Bezerra":   (-3.7490, -38.5900),
        "Bom Jardim":        (-3.8010, -38.5850),
        "Maraponga":         (-3.7920, -38.5700),
    }


@st.cache_data
def gerar_idh_bairros() -> pd.DataFrame:
    """
    IDH e dados socioeconômicos simulados por bairro.
    Fonte real: IBGE / PNUD — substituir quando disponível.
    """
    dados = {
        "bairro":        ["Centro","Benfica","Aldeota","Meireles","Jacarecanga",
                          "Praia de Iracema","Varjota","Otávio Bonfim","Fátima",
                          "Parangaba","Messejana","Antônio Bezerra","Bom Jardim","Maraponga"],
        "idh":           [0.72, 0.74, 0.81, 0.84, 0.68, 0.79, 0.82, 0.70,
                          0.76, 0.65, 0.62, 0.61, 0.58, 0.63],
        "renda_media":   [1800, 2100, 4500, 6200, 1400, 3800, 5100, 1600,
                          2800, 1200, 1100, 1050, 950, 1150],
        "zona":          ["Histórica","Histórica","Nobre","Nobre","Histórica",
                          "Turística","Nobre","Popular","Intermediária",
                          "Popular","Popular","Popular","Popular","Popular"],
    }
    return pd.DataFrame(dados)


@st.cache_data
def gerar_fluxo_turistas() -> pd.DataFrame:
    """
    Fluxo de turistas em Fortaleza por ano (2010–2024).
    Fonte simulada — usar dados SETUR-CE em produção.
    """
    import random
    random.seed(7)
    anos = list(range(2010, 2025))
    base = 2_500_000
    registros = []
    for i, ano in enumerate(anos):
        tendencia  = 1 + i * 0.04
        sazon      = 1.0
        if ano == 2020: sazon = 0.28
        if ano == 2021: sazon = 0.62
        total      = int(base * tendencia * sazon * random.uniform(0.94, 1.06))
        nacionais  = int(total * random.uniform(0.68, 0.74))
        internac   = total - nacionais
        iss        = int(total * random.uniform(42, 58))   # R$ ISS estimado
        registros.append({
            "ano": ano, "total": total,
            "nacionais": nacionais, "internacionais": internac,
            "iss_arrecadado": iss,
        })
    return pd.DataFrame(registros)


@st.cache_data
def gerar_fluxo_mensal() -> pd.DataFrame:
    """Fluxo de turistas por mês (média dos últimos 5 anos)."""
    import random
    random.seed(11)
    meses   = ["Jan","Fev","Mar","Abr","Mai","Jun",
               "Jul","Ago","Set","Out","Nov","Dez"]
    # Fortaleza: pico em julho (férias) e jan/fev (carnaval)
    pesos   = [1.25,1.30,0.95,0.85,0.80,0.88,1.35,0.90,0.82,0.88,0.95,1.10]
    base    = 280_000
    return pd.DataFrame({
        "mes":      meses,
        "mes_num":  list(range(1,13)),
        "turistas": [int(base * p * random.uniform(0.96,1.04)) for p in pesos],
    })


@st.cache_data
def gerar_pontos_turisticos() -> pd.DataFrame:
    """Pontos turísticos próximos a patrimônios históricos."""
    return pd.DataFrame([
        {"nome":"Fortaleza de Nossa Senhora da Assunção","bairro":"Centro",
         "lat":-3.7256,"lon":-38.5431,"tipo":"Patrimônio Militar","visitantes_ano":180000},
        {"nome":"Theatro José de Alencar","bairro":"Centro",
         "lat":-3.7290,"lon":-38.5260,"tipo":"Patrimônio Cultural","visitantes_ano":220000},
        {"nome":"Estação das Artes","bairro":"Centro",
         "lat":-3.7268,"lon":-38.5237,"tipo":"Centro Cultural","visitantes_ano":310000},
        {"nome":"Mercado Central","bairro":"Centro",
         "lat":-3.7281,"lon":-38.5283,"tipo":"Comércio Histórico","visitantes_ano":1200000},
        {"nome":"Praia de Iracema","bairro":"Praia de Iracema",
         "lat":-3.7228,"lon":-38.5161,"tipo":"Turismo de Praia","visitantes_ano":950000},
        {"nome":"Dragão do Mar","bairro":"Praia de Iracema",
         "lat":-3.7212,"lon":-38.5177,"tipo":"Centro Cultural","visitantes_ano":680000},
        {"nome":"Museu do Ceará","bairro":"Centro",
         "lat":-3.7295,"lon":-38.5252,"tipo":"Museu","visitantes_ano":95000},
        {"nome":"Catedral Metropolitana","bairro":"Centro",
         "lat":-3.7274,"lon":-38.5271,"tipo":"Patrimônio Religioso","visitantes_ano":420000},
        {"nome":"Farol do Mucuripe","bairro":"Meireles",
         "lat":-3.7232,"lon":-38.4741,"tipo":"Patrimônio Histórico","visitantes_ano":140000},
        {"nome":"Ponte Metálica","bairro":"Otávio Bonfim",
         "lat":-3.7169,"lon":-38.5318,"tipo":"Patrimônio Histórico","visitantes_ano":85000},
    ])


@st.cache_data
def gerar_eventos_culturais() -> pd.DataFrame:
    """Eventos culturais associados a patrimônios históricos."""
    return pd.DataFrame([
        {"evento":"Réveillon de Fortaleza","mes":"Jan","local":"Praia de Iracema",
         "publico":800000,"tipo":"Festa Popular"},
        {"evento":"Carnaval Fortal","mes":"Fev","local":"Centro Histórico",
         "publico":2500000,"tipo":"Carnaval"},
        {"evento":"Festival do Humor","mes":"Mar","local":"Theatro José de Alencar",
         "publico":45000,"tipo":"Teatro"},
        {"evento":"São João Fortaleza","mes":"Jun","local":"Centro",
         "publico":620000,"tipo":"Festa Junina"},
        {"evento":"Fortal (Micareta)","mes":"Jul","local":"Área de Eventos",
         "publico":1800000,"tipo":"Carnaval Fora de Época"},
        {"evento":"Dragão do Mar em Festa","mes":"Set","local":"Dragão do Mar",
         "publico":180000,"tipo":"Festival Cultural"},
        {"evento":"Bienal do Livro","mes":"Out","local":"Centro de Eventos",
         "publico":350000,"tipo":"Feira Literária"},
        {"evento":"Festival Cineteatro","mes":"Nov","local":"Centro Histórico",
         "publico":90000,"tipo":"Cinema/Teatro"},
        {"evento":"Natal de Fortaleza","mes":"Dez","local":"Praça do Ferreira",
         "publico":1200000,"tipo":"Festa Popular"},
    ])


# ══════════════════════════════════════════════════════════════════════════════
# MODELO DE PREVISÃO
# ══════════════════════════════════════════════════════════════════════════════

def prever_tombamentos(serie_anual: pd.DataFrame, anos_futuro: int) -> pd.DataFrame:
    """
    Prevê tombamentos para os próximos anos A PARTIR DE ANO_ATUAL.
    Tenta Prophet; se não instalado, usa Regressão Polinomial.
    serie_anual deve ter colunas: ['ano', 'total']
    """
    try:
        from prophet import Prophet
        df_p = serie_anual.copy()
        df_p["ds"] = pd.to_datetime(df_p["ano"].astype(str) + "-01-01")
        df_p = df_p.rename(columns={"total": "y"})
        modelo = Prophet(yearly_seasonality=False, weekly_seasonality=False,
                         daily_seasonality=False, changepoint_prior_scale=0.15)
        modelo.fit(df_p[["ds", "y"]])
        anos_range = list(range(ANO_ATUAL, ANO_ATUAL + anos_futuro + 1))
        futuro = pd.DataFrame({"ds": pd.to_datetime([f"{a}-01-01" for a in anos_range])})
        prev = modelo.predict(futuro)
        return pd.DataFrame({
            "ano":    prev["ds"].dt.year,
            "prev":   prev["yhat"].clip(lower=0).round().astype(int),
            "min":    prev["yhat_lower"].clip(lower=0).round().astype(int),
            "max":    prev["yhat_upper"].clip(lower=0).round().astype(int),
            "modelo": "Prophet",
        })
    except ImportError:
        pass

    from sklearn.linear_model import Ridge
    from sklearn.preprocessing import PolynomialFeatures
    X     = serie_anual["ano"].values.reshape(-1, 1)
    y     = serie_anual["total"].values
    poly  = PolynomialFeatures(degree=2, include_bias=True)
    X_pol = poly.fit_transform(X)
    mod   = Ridge(alpha=1.0)
    mod.fit(X_pol, y)
    anos_fut = np.arange(ANO_ATUAL, ANO_ATUAL + anos_futuro + 1).reshape(-1, 1)
    prevs    = np.maximum(mod.predict(poly.transform(anos_fut)), 0).round().astype(int)
    margem   = int(np.std(y - mod.predict(X_pol)) * 1.5)
    return pd.DataFrame({
        "ano":    anos_fut.flatten(),
        "prev":   prevs,
        "min":    np.maximum(prevs - margem, 0),
        "max":    prevs + margem,
        "modelo": "Regressão Polinomial",
    })


# ══════════════════════════════════════════════════════════════════════════════
# INTERFACE PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

def main():

    # ── Cabeçalho ──────────────────────────────────────────────────────────────
    st.markdown('<p class="titulo">🏛️ Bens Tombados & Turismo — Fortaleza</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitulo">Patrimônio Histórico · Fluxo Turístico · ISS · Mapa · Previsão · Dados Abertos</p>', unsafe_allow_html=True)
    st.markdown("---")

    # ── Sidebar ────────────────────────────────────────────────────────────────
    with st.sidebar:
        st.header("⚙️ Configurações")
        arquivo = st.text_input(
            "Arquivo CSV de bens tombados:",
            value="dados_bens_tombados_limpo.csv",
        )
        st.markdown("---")
        st.subheader("🔮 Previsão")
        anos_prever = st.slider(
            "Anos a prever (a partir de hoje):",
            min_value=1, max_value=20, value=5, step=1,
        )
        st.caption(f"📅 {ANO_ATUAL} → {ANO_ATUAL + anos_prever}")
        st.markdown("---")
        st.subheader("🔍 Filtros de Patrimônio")

    # ── Carrega dados principais ───────────────────────────────────────────────
    try:
        df = carregar_dados(arquivo)
    except FileNotFoundError:
        st.error(
            f"❌ **'{arquivo}'** não encontrado.\n\n"
            "Execute: `python 1_baixar_e_limpar.py`"
        )
        st.stop()

    # ── Filtros dinâmicos ──────────────────────────────────────────────────────
    with st.sidebar:
        cats = ["Todas"] + sorted(df["categoria"].dropna().unique().tolist()) if "categoria" in df.columns else ["Todas"]
        cat_sel = st.selectbox("Categoria:", cats)

        esfs = ["Todas"] + sorted(df["esfera"].dropna().unique().tolist()) if "esfera" in df.columns else ["Todas"]
        esf_sel = st.selectbox("Esfera:", esfs)

        ano_min = int(df["ano_tombamento"].min())
        ano_max = int(df["ano_tombamento"].max())
        periodo = st.slider("Período histórico:", ano_min, ano_max, (ano_min, ano_max))

        st.markdown("---")
        st.info("📌 [Dados Abertos Fortaleza](https://dados.fortaleza.ce.gov.br)")

    # Aplica filtros
    df_f = df[(df["ano_tombamento"] >= periodo[0]) & (df["ano_tombamento"] <= periodo[1])].copy()
    if cat_sel != "Todas" and "categoria" in df_f.columns:
        df_f = df_f[df_f["categoria"] == cat_sel]
    if esf_sel != "Todas" and "esfera" in df_f.columns:
        df_f = df_f[df_f["esfera"] == esf_sel]

    if df_f.empty:
        st.warning("⚠️ Nenhum dado com os filtros selecionados.")
        st.stop()

    # Dados complementares
    coords      = gerar_coordenadas_bairros()
    df_idh      = gerar_idh_bairros()
    df_turistas = gerar_fluxo_turistas()
    df_mensal   = gerar_fluxo_mensal()
    df_pontos   = gerar_pontos_turisticos()
    df_eventos  = gerar_eventos_culturais()

    # ── KPIs globais ───────────────────────────────────────────────────────────
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("🏛️ Bens Tombados",       f"{len(df_f):,}".replace(",","."))
    k2.metric("✈️ Turistas (2024)",      f"{df_turistas[df_turistas.ano==2024]['total'].values[0]:,.0f}".replace(",","."))
    k3.metric("💰 ISS Turismo (2024)",   f"R$ {df_turistas[df_turistas.ano==2024]['iss_arrecadado'].values[0]/1e6:.1f}M")
    k4.metric("📍 Pontos Turísticos",    str(len(df_pontos)))
    k5.metric("🎉 Eventos Culturais",    str(len(df_eventos)))
    st.markdown("---")

    # ══════════════════════════════════════════════════════════════════════════
    # ABAS PRINCIPAIS
    # ══════════════════════════════════════════════════════════════════════════
    aba1, aba2, aba3, aba4, aba5, aba6 = st.tabs([
        "🏛️ Patrimônio",
        "🗺️ Mapa & Território",
        "✈️ Turismo & ISS",
        "📅 Sazonalidade & Eventos",
        "🔀 Cruzamentos",
        "🔮 Previsão",
    ])


    # ══════════════════════════════════════════════════════════════════════════
    # ABA 1 — PATRIMÔNIO
    # ══════════════════════════════════════════════════════════════════════════
    with aba1:
        st.subheader("📈 Tombamentos por Ano")
        serie = df_f.groupby("ano_tombamento").size().reset_index(name="total")
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=serie["ano_tombamento"], y=serie["total"],
            name="Tombamentos", marker_color="#8b6347",
            hovertemplate="<b>%{x}</b><br>%{y} tombamentos<extra></extra>",
        ))
        if len(serie) >= 5:
            serie["mm5"] = serie["total"].rolling(5, center=True).mean()
            fig.add_trace(go.Scatter(
                x=serie["ano_tombamento"], y=serie["mm5"],
                mode="lines", name="Média móvel 5 anos",
                line=dict(color="#e67e22", width=2.5),
            ))
        fig.update_layout(plot_bgcolor="white", height=370,
                          xaxis_title="Ano", yaxis_title="Quantidade",
                          yaxis=dict(gridcolor="#f0f0f0"),
                          legend=dict(orientation="h", y=1.05))
        st.plotly_chart(fig, width="stretch")

        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("🏷️ Por Categoria")
            if "categoria" in df_f.columns:
                cat_c = df_f["categoria"].value_counts().reset_index()
                cat_c.columns = ["categoria","total"]
                fig_cat = px.pie(cat_c, values="total", names="categoria", hole=0.42,
                                 color_discrete_sequence=px.colors.sequential.Oranges_r)
                fig_cat.update_traces(textposition="outside", textinfo="percent+label")
                fig_cat.update_layout(showlegend=False, height=340, margin=dict(t=10,b=10))
                st.plotly_chart(fig_cat, width="stretch")

        with col_b:
            st.subheader("🏛️ Por Esfera")
            if "esfera" in df_f.columns:
                esf_c = df_f["esfera"].value_counts().reset_index()
                esf_c.columns = ["esfera","total"]
                fig_esf = px.bar(esf_c.sort_values("total"),
                                 x="total", y="esfera", orientation="h",
                                 color="total", color_continuous_scale="Blues",
                                 text_auto=True,
                                 labels={"total":"Quantidade","esfera":""})
                fig_esf.update_layout(coloraxis_showscale=False,
                                      plot_bgcolor="white", height=340,
                                      xaxis=dict(gridcolor="#f0f0f0"))
                st.plotly_chart(fig_esf, width="stretch")

        st.subheader("🔎 Estado de Conservação")
        if "situacao" in df_f.columns:
            sit_c = df_f["situacao"].value_counts().reset_index()
            sit_c.columns = ["situacao","total"]
            cores = {"Bom":"#27ae60","Regular":"#f39c12","Degradado":"#e74c3c"}
            fig_sit = px.bar(sit_c, x="situacao", y="total",
                             color="situacao", color_discrete_map=cores,
                             text_auto=True,
                             labels={"situacao":"Estado","total":"Quantidade"})
            fig_sit.update_layout(showlegend=False, plot_bgcolor="white",
                                  height=320, yaxis=dict(gridcolor="#f0f0f0"))
            st.plotly_chart(fig_sit, width="stretch")

        with st.expander("🗂️ Tabela de dados"):
            st.dataframe(df_f, width="stretch", hide_index=True)


    # ══════════════════════════════════════════════════════════════════════════
    # ABA 2 — MAPA & TERRITÓRIO
    # ══════════════════════════════════════════════════════════════════════════
    with aba2:

        # ── Mapa 1: Bens tombados por bairro (bolhas) ──────────────────────
        st.subheader("🗺️ Bens Tombados por Bairro — Mapa de Bolhas")

        if "bairro" in df_f.columns:
            contagem_bairro = df_f["bairro"].value_counts().reset_index()
            contagem_bairro.columns = ["bairro","total"]
            contagem_bairro["lat"] = contagem_bairro["bairro"].map(lambda b: coords.get(b,(None,None))[0])
            contagem_bairro["lon"] = contagem_bairro["bairro"].map(lambda b: coords.get(b,(None,None))[1])
            contagem_bairro = contagem_bairro.dropna(subset=["lat","lon"])

            fig_mapa1 = px.scatter_mapbox(
                contagem_bairro,
                lat="lat", lon="lon",
                size="total", color="total",
                hover_name="bairro",
                hover_data={"total":True,"lat":False,"lon":False},
                color_continuous_scale="YlOrRd",
                size_max=45,
                zoom=11,
                center={"lat":-3.7450,"lon":-38.5260},
                mapbox_style="open-street-map",
                labels={"total":"Bens Tombados"},
                height=500,
            )
            fig_mapa1.update_layout(margin=dict(t=0,b=0,l=0,r=0))
            st.plotly_chart(fig_mapa1, width="stretch")

        # ── Mapa 2: Pontos turísticos ──────────────────────────────────────
        st.subheader("📍 Pontos Turísticos Próximos aos Patrimônios")

        cores_tipo = {
            "Patrimônio Militar":"#c0392b","Patrimônio Cultural":"#8e44ad",
            "Centro Cultural":"#2980b9","Comércio Histórico":"#d35400",
            "Turismo de Praia":"#16a085","Museu":"#27ae60",
            "Patrimônio Religioso":"#f39c12","Patrimônio Histórico":"#7f8c8d",
        }
        df_pontos["cor"] = df_pontos["tipo"].map(cores_tipo).fillna("#95a5a6")

        fig_mapa2 = px.scatter_mapbox(
            df_pontos,
            lat="lat", lon="lon",
            hover_name="nome",
            hover_data={"tipo":True,"visitantes_ano":True,"lat":False,"lon":False},
            color="tipo",
            size="visitantes_ano",
            size_max=40,
            zoom=12,
            center={"lat":-3.7260,"lon":-38.5200},
            mapbox_style="open-street-map",
            height=480,
            labels={"visitantes_ano":"Visitantes/ano","tipo":"Tipo"},
        )
        fig_mapa2.update_layout(margin=dict(t=0,b=0,l=0,r=0),
                                legend=dict(orientation="h", y=-0.08))
        st.plotly_chart(fig_mapa2, width="stretch")

        # ── Mapa 3: IDH dos bairros (zoneamento) ──────────────────────────
        st.subheader("🏙️ IDH e Zoneamento Urbano por Bairro")

        df_idh_mapa = df_idh.copy()
        df_idh_mapa["lat"] = df_idh_mapa["bairro"].map(lambda b: coords.get(b,(None,None))[0])
        df_idh_mapa["lon"] = df_idh_mapa["bairro"].map(lambda b: coords.get(b,(None,None))[1])
        df_idh_mapa = df_idh_mapa.dropna(subset=["lat","lon"])

        col_m1, col_m2 = st.columns(2)
        with col_m1:
            fig_idh = px.scatter_mapbox(
                df_idh_mapa,
                lat="lat", lon="lon",
                color="idh",
                size="renda_media",
                hover_name="bairro",
                hover_data={"idh":True,"renda_media":True,"zona":True,"lat":False,"lon":False},
                color_continuous_scale="RdYlGn",
                size_max=35,
                zoom=11,
                center={"lat":-3.7450,"lon":-38.5260},
                mapbox_style="open-street-map",
                height=400,
                labels={"idh":"IDH","renda_media":"Renda Média"},
            )
            fig_idh.update_layout(margin=dict(t=0,b=0,l=0,r=0))
            st.plotly_chart(fig_idh, width="stretch")

        with col_m2:
            fig_zona = px.bar(
                df_idh_mapa.sort_values("idh"),
                x="idh", y="bairro", orientation="h",
                color="zona",
                text_auto=".2f",
                labels={"idh":"IDH","bairro":"","zona":"Zona"},
                color_discrete_map={
                    "Histórica":"#e67e22","Nobre":"#2980b9",
                    "Turística":"#16a085","Intermediária":"#8e44ad",
                    "Popular":"#95a5a6",
                },
                height=400,
            )
            fig_zona.update_layout(plot_bgcolor="white",
                                   xaxis=dict(gridcolor="#f0f0f0"))
            st.plotly_chart(fig_zona, width="stretch")

        # ── Top bairros ────────────────────────────────────────────────────
        st.subheader("📍 Distribuição de Patrimônios por Bairro (Top 10)")
        if "bairro" in df_f.columns:
            top10 = df_f["bairro"].value_counts().head(10).reset_index()
            top10.columns = ["bairro","total"]
            fig_top = px.bar(
                top10.sort_values("total"),
                x="total", y="bairro", orientation="h",
                color="total", color_continuous_scale="Reds",
                text_auto=True, labels={"total":"Quantidade","bairro":""},
            )
            fig_top.update_layout(coloraxis_showscale=False, plot_bgcolor="white",
                                  height=380, xaxis=dict(gridcolor="#f0f0f0"))
            st.plotly_chart(fig_top, width="stretch")


    # ══════════════════════════════════════════════════════════════════════════
    # ABA 3 — TURISMO & ISS
    # ══════════════════════════════════════════════════════════════════════════
    with aba3:

        st.subheader("✈️ Fluxo de Turistas por Ano")
        fig_tur = go.Figure()
        fig_tur.add_trace(go.Bar(
            x=df_turistas["ano"], y=df_turistas["nacionais"],
            name="Nacionais", marker_color="#2980b9",
            hovertemplate="<b>%{x}</b><br>Nacionais: %{y:,.0f}<extra></extra>",
        ))
        fig_tur.add_trace(go.Bar(
            x=df_turistas["ano"], y=df_turistas["internacionais"],
            name="Internacionais", marker_color="#16a085",
            hovertemplate="<b>%{x}</b><br>Internacionais: %{y:,.0f}<extra></extra>",
        ))
        # Linha de tendência
        fig_tur.add_trace(go.Scatter(
            x=df_turistas["ano"], y=df_turistas["total"],
            mode="lines+markers", name="Total",
            line=dict(color="#e74c3c", width=2.5),
            hovertemplate="<b>%{x}</b><br>Total: %{y:,.0f}<extra></extra>",
        ))
        fig_tur.update_layout(
            barmode="stack", plot_bgcolor="white", height=400,
            xaxis_title="Ano", yaxis_title="Turistas",
            yaxis=dict(gridcolor="#f0f0f0"),
            legend=dict(orientation="h", y=1.05),
            hovermode="x unified",
        )
        # Destaca COVID
        fig_tur.add_vrect(x0=2019.5, x1=2021.5,
                          fillcolor="rgba(231,76,60,0.10)", line_width=0,
                          annotation_text="COVID-19", annotation_position="top left",
                          annotation_font_color="red")
        st.plotly_chart(fig_tur, width="stretch")

        # ── ISS ────────────────────────────────────────────────────────────
        st.subheader("💰 Arrecadação de ISS Vinculado ao Turismo")
        col_i1, col_i2 = st.columns([2,1])
        with col_i1:
            fig_iss = px.area(
                df_turistas, x="ano",
                y="iss_arrecadado",
                color_discrete_sequence=["#27ae60"],
                labels={"iss_arrecadado":"ISS (R$)","ano":"Ano"},
            )
            fig_iss.update_traces(fill="tozeroy", fillcolor="rgba(39,174,96,0.15)")
            fig_iss.update_layout(plot_bgcolor="white", height=340,
                                  yaxis=dict(gridcolor="#f0f0f0",
                                             tickformat=",.0f"))
            st.plotly_chart(fig_iss, width="stretch")
        with col_i2:
            st.markdown("**Resumo ISS**")
            total_iss = df_turistas["iss_arrecadado"].sum()
            media_iss = df_turistas["iss_arrecadado"].mean()
            max_iss   = df_turistas["iss_arrecadado"].max()
            ano_max   = df_turistas.loc[df_turistas["iss_arrecadado"].idxmax(),"ano"]
            st.metric("Total acumulado", f"R$ {total_iss/1e6:.0f}M")
            st.metric("Média anual",     f"R$ {media_iss/1e6:.1f}M")
            st.metric("Recorde",         f"R$ {max_iss/1e6:.1f}M", str(int(ano_max)))

        # ── Visitantes por ponto turístico ─────────────────────────────────
        st.subheader("🏆 Visitantes por Ponto Turístico (anual)")
        fig_vis = px.bar(
            df_pontos.sort_values("visitantes_ano"),
            x="visitantes_ano", y="nome", orientation="h",
            color="tipo", text_auto=True,
            labels={"visitantes_ano":"Visitantes/ano","nome":"","tipo":"Tipo"},
            height=420,
        )
        fig_vis.update_layout(plot_bgcolor="white",
                              xaxis=dict(gridcolor="#f0f0f0"),
                              legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig_vis, width="stretch")


    # ══════════════════════════════════════════════════════════════════════════
    # ABA 4 — SAZONALIDADE & EVENTOS
    # ══════════════════════════════════════════════════════════════════════════
    with aba4:

        st.subheader("📅 Fluxo de Turistas por Período (Média Mensal)")
        fig_men = px.bar(
            df_mensal, x="mes", y="turistas",
            color="turistas", color_continuous_scale="Blues",
            text_auto=True,
            labels={"mes":"Mês","turistas":"Turistas"},
        )
        fig_men.update_layout(coloraxis_showscale=False, plot_bgcolor="white",
                              height=360, yaxis=dict(gridcolor="#f0f0f0"))
        st.plotly_chart(fig_men, width="stretch")

        # ── Eventos culturais ──────────────────────────────────────────────
        st.subheader("🎉 Eventos Culturais Próximos a Patrimônios")
        col_e1, col_e2 = st.columns([3,2])

        with col_e1:
            fig_ev = px.bar(
                df_eventos.sort_values("publico"),
                x="publico", y="evento", orientation="h",
                color="tipo", text_auto=True,
                labels={"publico":"Público estimado","evento":"","tipo":"Tipo"},
                height=380,
            )
            fig_ev.update_layout(plot_bgcolor="white",
                                 xaxis=dict(gridcolor="#f0f0f0"),
                                 legend=dict(orientation="h", y=-0.18))
            st.plotly_chart(fig_ev, width="stretch")

        with col_e2:
            st.markdown("**Calendário de eventos**")
            for _, row in df_eventos.iterrows():
                st.markdown(
                    f"**{row['mes']}** · {row['evento']}  \n"
                    f"📍 {row['local']} · 👥 {row['publico']:,}".replace(",",".")
                )

        # ── Radar: sazonalidade turística ──────────────────────────────────
        st.subheader("🌐 Radar de Sazonalidade Turística")
        meses_radar = df_mensal["mes"].tolist()
        vals_radar  = df_mensal["turistas"].tolist()
        vals_radar += [vals_radar[0]]   # Fecha o polígono
        meses_radar += [meses_radar[0]]

        fig_rad = go.Figure(go.Scatterpolar(
            r=vals_radar, theta=meses_radar,
            fill="toself", fillcolor="rgba(41,128,185,0.2)",
            line=dict(color="#2980b9", width=2),
            name="Turistas",
        ))
        fig_rad.update_layout(
            polar=dict(radialaxis=dict(visible=True, gridcolor="#ddd")),
            height=420, showlegend=False,
        )
        st.plotly_chart(fig_rad, width="stretch")


    # ══════════════════════════════════════════════════════════════════════════
    # ABA 5 — CRUZAMENTOS
    # ══════════════════════════════════════════════════════════════════════════
    with aba5:

        st.subheader("🔀 Comparação: Áreas Históricas vs. Fluxo Turístico")

        # Une tombamentos por bairro com visitantes dos pontos turísticos
        if "bairro" in df_f.columns:
            tb = df_f["bairro"].value_counts().reset_index()
            tb.columns = ["bairro","bens_tombados"]

            vis_bairro = (
                df_pontos.groupby("bairro")["visitantes_ano"]
                .sum()
                .reset_index()
                .rename(columns={"visitantes_ano":"visitantes"})
            )
            cruzado = tb.merge(vis_bairro, on="bairro", how="left").fillna(0)
            cruzado = cruzado.merge(df_idh[["bairro","idh","zona"]], on="bairro", how="left")

            fig_cruz = px.scatter(
                cruzado.dropna(subset=["idh"]),
                x="bens_tombados", y="visitantes",
                size="idh", color="zona",
                hover_name="bairro",
                text="bairro",
                labels={
                    "bens_tombados":"Bens Tombados",
                    "visitantes":"Visitantes/ano",
                    "idh":"IDH","zona":"Zona",
                },
                color_discrete_map={
                    "Histórica":"#e67e22","Nobre":"#2980b9",
                    "Turística":"#16a085","Intermediária":"#8e44ad",
                    "Popular":"#95a5a6",
                },
                height=460,
            )
            fig_cruz.update_traces(textposition="top center")
            fig_cruz.update_layout(plot_bgcolor="white",
                                   xaxis=dict(gridcolor="#f0f0f0"),
                                   yaxis=dict(gridcolor="#f0f0f0"))
            st.plotly_chart(fig_cruz, width="stretch")
            st.caption("Tamanho da bolha = IDH do bairro")

        # ── Cruzamento: tombamentos × turistas por ano ─────────────────────
        st.subheader("📊 Tombamentos × Turistas por Ano")

        serie_tomb = (
            df.groupby("ano_tombamento").size()
            .reset_index(name="tombamentos")
            .rename(columns={"ano_tombamento":"ano"})
        )
        cruzado_ano = serie_tomb.merge(
            df_turistas[["ano","total","iss_arrecadado"]],
            on="ano", how="inner"
        )

        fig_dual = go.Figure()
        fig_dual.add_trace(go.Bar(
            x=cruzado_ano["ano"], y=cruzado_ano["tombamentos"],
            name="Tombamentos", marker_color="#8b6347", yaxis="y1",
            hovertemplate="<b>%{x}</b><br>Tombamentos: %{y}<extra></extra>",
        ))
        fig_dual.add_trace(go.Scatter(
            x=cruzado_ano["ano"], y=cruzado_ano["total"],
            mode="lines+markers", name="Turistas",
            line=dict(color="#2980b9", width=2.5), yaxis="y2",
            hovertemplate="<b>%{x}</b><br>Turistas: %{y:,.0f}<extra></extra>",
        ))
        fig_dual.update_layout(
            plot_bgcolor="white", height=420,
            xaxis_title="Ano",
            yaxis=dict(title="Tombamentos", gridcolor="#f0f0f0", side="left"),
            yaxis2=dict(title="Turistas", overlaying="y", side="right",
                        showgrid=False),
            legend=dict(orientation="h", y=1.05),
            hovermode="x unified",
        )
        st.plotly_chart(fig_dual, width="stretch")

        # ── Tombamentos × ISS ──────────────────────────────────────────────
        st.subheader("💰 Tombamentos × Arrecadação ISS por Ano")

        # Tendência linear calculada com numpy (sem precisar de statsmodels)
        x_iss = cruzado_ano["tombamentos"].values.astype(float)
        y_iss = cruzado_ano["iss_arrecadado"].values.astype(float)
        coef  = np.polyfit(x_iss, y_iss, 1)          # grau 1 = linha reta
        x_lin = np.linspace(x_iss.min(), x_iss.max(), 100)
        y_lin = np.polyval(coef, x_lin)

        fig_iss2 = go.Figure()
        fig_iss2.add_trace(go.Scatter(
            x=cruzado_ano["tombamentos"], y=cruzado_ano["iss_arrecadado"],
            mode="markers+text",
            text=cruzado_ano["ano"].astype(str),
            textposition="top center",
            marker=dict(color="#27ae60", size=10),
            name="Dados reais",
            hovertemplate="Tombamentos: %{x}<br>ISS: R$ %{y:,.0f}<extra></extra>",
        ))
        fig_iss2.add_trace(go.Scatter(
            x=x_lin, y=y_lin,
            mode="lines",
            line=dict(color="#e74c3c", dash="dash", width=2),
            name="Tendência linear",
            hoverinfo="skip",
        ))
        fig_iss2.update_layout(
            plot_bgcolor="white", height=400,
            xaxis=dict(title="Tombamentos no ano", gridcolor="#f0f0f0"),
            yaxis=dict(title="ISS arrecadado (R$)", gridcolor="#f0f0f0", tickformat=",.0f"),
            legend=dict(orientation="h", y=1.05),
        )
        st.plotly_chart(fig_iss2, width="stretch")
        st.caption("Tendência linear calculada via numpy.polyfit — sem dependências extras.")

        # ── IDH × Bens tombados ────────────────────────────────────────────
        st.subheader("🏙️ IDH dos Bairros × Quantidade de Bens Tombados")
        if "bairro" in df_f.columns:
            tb2 = df_f["bairro"].value_counts().reset_index()
            tb2.columns = ["bairro","bens"]
            idh_tomb = df_idh.merge(tb2, on="bairro", how="left").fillna(0)
            fig_idh2 = px.scatter(
                idh_tomb, x="idh", y="bens",
                color="zona", size="renda_media",
                hover_name="bairro", text="bairro",
                labels={"idh":"IDH","bens":"Bens Tombados",
                        "renda_media":"Renda Média","zona":"Zona"},
                color_discrete_map={
                    "Histórica":"#e67e22","Nobre":"#2980b9",
                    "Turística":"#16a085","Intermediária":"#8e44ad",
                    "Popular":"#95a5a6",
                },
                height=420,
            )
            fig_idh2.update_traces(textposition="top center")
            fig_idh2.update_layout(plot_bgcolor="white",
                                   xaxis=dict(gridcolor="#f0f0f0"),
                                   yaxis=dict(gridcolor="#f0f0f0"))
            st.plotly_chart(fig_idh2, width="stretch")


    # ══════════════════════════════════════════════════════════════════════════
    # ABA 6 — PREVISÃO
    # ══════════════════════════════════════════════════════════════════════════
    with aba6:

        st.subheader(f"🔮 Previsão de Novos Tombamentos — {ANO_ATUAL} a {ANO_ATUAL + anos_prever}")
        st.caption(
            f"Modelo treinado com histórico até {df['ano_tombamento'].max()}. "
            f"Previsão começa em **{ANO_ATUAL}** (hoje)."
        )

        serie_comp = (
            df.groupby("ano_tombamento").size()
            .reset_index(name="total")
            .rename(columns={"ano_tombamento":"ano"})
        )

        with st.spinner("Treinando modelo..."):
            df_prev = prever_tombamentos(serie_comp, anos_prever)

        nome_mod = df_prev["modelo"].iloc[0]

        fig_prev = go.Figure()

        # Histórico recente (últimos 20 anos)
        hist = serie_comp[serie_comp["ano"] >= ANO_ATUAL - 20]
        fig_prev.add_trace(go.Bar(
            x=hist["ano"], y=hist["total"],
            name="Histórico", marker_color="#8b6347", opacity=0.75,
            hovertemplate="<b>%{x}</b><br>Real: %{y}<extra></extra>",
        ))

        # Intervalo de confiança
        fig_prev.add_trace(go.Scatter(
            x=pd.concat([df_prev["ano"], df_prev["ano"][::-1]]),
            y=pd.concat([df_prev["max"], df_prev["min"][::-1]]),
            fill="toself", fillcolor="rgba(230,126,34,0.18)",
            line=dict(color="rgba(0,0,0,0)"),
            name="Intervalo de confiança", hoverinfo="skip",
        ))

        # Linha de previsão
        fig_prev.add_trace(go.Scatter(
            x=df_prev["ano"], y=df_prev["prev"],
            mode="lines+markers",
            name=f"Previsão ({nome_mod})",
            line=dict(color="#e67e22", width=2.5, dash="dash"),
            marker=dict(size=8, symbol="diamond"),
            hovertemplate="<b>%{x}</b><br>Previsão: %{y}<extra></extra>",
        ))

        # Linha vertical "hoje"
        fig_prev.add_vline(
            x=ANO_ATUAL,
            line_dash="dot", line_color="#555",
            annotation_text=f"  {ANO_ATUAL} (hoje)",
            annotation_position="top",
        )

        fig_prev.update_layout(
            xaxis_title="Ano", yaxis_title="Tombamentos Estimados",
            plot_bgcolor="white", height=440,
            yaxis=dict(gridcolor="#f0f0f0"),
            legend=dict(orientation="h", y=1.05),
            hovermode="x unified",
        )
        st.plotly_chart(fig_prev, width="stretch")

        with st.expander("📋 Tabela de previsões"):
            tab = df_prev[["ano","min","prev","max"]].copy()
            tab.columns = ["Ano","Mín. Estimado","Previsão Central","Máx. Estimado"]
            st.dataframe(tab, width="stretch", hide_index=True)

        # ── Previsão de turistas (regressão simples) ───────────────────────
        st.subheader(f"✈️ Previsão de Turistas — {ANO_ATUAL} a {ANO_ATUAL + anos_prever}")

        from sklearn.linear_model import Ridge
        from sklearn.preprocessing import PolynomialFeatures
        Xt   = df_turistas["ano"].values.reshape(-1,1)
        yt   = df_turistas["total"].values
        polyt = PolynomialFeatures(degree=2, include_bias=True)
        Xt_p  = polyt.fit_transform(Xt)
        modt  = Ridge(alpha=1.0)
        modt.fit(Xt_p, yt)
        anos_ft = np.arange(ANO_ATUAL, ANO_ATUAL + anos_prever + 1).reshape(-1,1)
        prevt   = np.maximum(modt.predict(polyt.transform(anos_ft)), 0).round().astype(int)
        margemp = int(np.std(yt - modt.predict(Xt_p)) * 1.5)

        df_prevt = pd.DataFrame({
            "ano": anos_ft.flatten(),
            "prev": prevt,
            "min":  np.maximum(prevt - margemp, 0),
            "max":  prevt + margemp,
        })

        fig_pt = go.Figure()
        fig_pt.add_trace(go.Scatter(
            x=df_turistas["ano"], y=df_turistas["total"],
            mode="lines+markers", name="Histórico real",
            line=dict(color="#2980b9", width=2),
        ))
        fig_pt.add_trace(go.Scatter(
            x=pd.concat([df_prevt["ano"], df_prevt["ano"][::-1]]),
            y=pd.concat([df_prevt["max"], df_prevt["min"][::-1]]),
            fill="toself", fillcolor="rgba(41,128,185,0.15)",
            line=dict(color="rgba(0,0,0,0)"),
            name="Intervalo", hoverinfo="skip",
        ))
        fig_pt.add_trace(go.Scatter(
            x=df_prevt["ano"], y=df_prevt["prev"],
            mode="lines+markers", name="Previsão",
            line=dict(color="#e74c3c", width=2.5, dash="dash"),
            marker=dict(size=8, symbol="diamond"),
        ))
        fig_pt.add_vline(
            x=ANO_ATUAL, line_dash="dot", line_color="#555",
            annotation_text=f"  {ANO_ATUAL} (hoje)", annotation_position="top",
        )
        fig_pt.update_layout(
            xaxis_title="Ano", yaxis_title="Turistas",
            plot_bgcolor="white", height=400,
            yaxis=dict(gridcolor="#f0f0f0"),
            legend=dict(orientation="h", y=1.05),
            hovermode="x unified",
        )
        st.plotly_chart(fig_pt, width="stretch")

    # ── Rodapé ─────────────────────────────────────────────────────────────────
    st.markdown("---")
    st.caption(
        "📌 Fontes: Portal Dados Abertos Fortaleza · SETUR-CE · IBGE/PNUD (IDH simulado) · "
        f"Modelo: {df_prev['modelo'].iloc[0]} · Previsão {ANO_ATUAL}–{ANO_ATUAL + anos_prever}"
    )


# ── Ponto de entrada ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Insight de Dados — Academias (Tijuca e Rio Comprido)",
    layout="wide",
)

# Caminho principal da pasta do projeto de extensão no Windows
BASE_DIR = Path(
    r"G:\Unicarioca\26-2\SM262207  PROJETO DE EXTENSÃO EM CIÊNCIA DE DADOS 20262"
)
FILE_NAME = "Projeto Ciência de Dados - Pesquisa Academia 2.xlsx"
FILE_PATH = BASE_DIR / FILE_NAME if BASE_DIR.exists() else Path(FILE_NAME)


@st.cache_data
def carregar_dados(caminho: Path):
    xls = pd.ExcelFile(caminho)
    df_acad = pd.read_excel(xls, sheet_name="01_ACADEMIAS")
    df_pop = pd.read_excel(xls, sheet_name="02_POPULACAO_IBGE")
    df_pres = pd.read_excel(xls, sheet_name="05_PRESENCA_DIGITAL")

    # Mantém apenas linhas com nome de estabelecimento preenchido
    df_acad = df_acad[df_acad["Nome do estabelecimento"].notna()].copy()
    df_acad["Latitude"] = pd.to_numeric(df_acad["Latitude"], errors="coerce")
    df_acad["Longitude"] = pd.to_numeric(df_acad["Longitude"], errors="coerce")
    return df_acad, df_pop, df_pres


if not FILE_PATH.exists():
    st.error(
        f"Arquivo não encontrado em: `{FILE_PATH}`.\n"
        "Verifique se o disco `G:` está conectado ou ajuste `BASE_DIR` no código."
    )
    st.stop()

df_acad, df_pop, df_pres = carregar_dados(FILE_PATH)

st.title("Relatório da Base Atual — Academias na Tijuca e no Rio Comprido")
st.caption(f"Arquivo carregado: `{FILE_PATH}`")

# Filtros laterais
st.sidebar.header("Filtros")
bairros_sel = st.sidebar.multiselect(
    "Bairro",
    options=sorted(df_acad["Bairro"].dropna().unique()),
    default=sorted(df_acad["Bairro"].dropna().unique()),
)
cats_sel = st.sidebar.multiselect(
    "Categoria Comparativa",
    options=sorted(df_acad["Categoria_Comparativa"].dropna().unique()),
    default=sorted(df_acad["Categoria_Comparativa"].dropna().unique()),
)
status_sel = st.sidebar.multiselect(
    "Status de Validação",
    options=sorted(df_acad["Status de Validação"].dropna().unique()),
    default=sorted(df_acad["Status de Validação"].dropna().unique()),
)

df_filt = df_acad[
    df_acad["Bairro"].isin(bairros_sel)
    & df_acad["Categoria_Comparativa"].isin(cats_sel)
    & df_acad["Status de Validação"].isin(status_sel)
].copy()

# KPIs principais
c1, c2, c3, c4 = st.columns(4)
c1.metric("Registros Filtrados", len(df_filt))
c2.metric("Confirmados", int((df_filt["Status de Validação"] == "Confirmado").sum()))
c3.metric(
    "Pendentes de Validação",
    int((df_filt["Status de Validação"] == "Pendente de validação").sum()),
)
c4.metric(
    "Concorrência Direta (Sim)",
    int((df_filt["Entra na Concorrência Direta?"] == "Sim").sum()),
)

# Resumo demográfico + cobertura
st.subheader("Indicadores Demográficos e de Cobertura por Bairro")
linhas_resumo = []
for _, r in df_pop[df_pop["Bairro"].isin(bairros_sel)].iterrows():
    b = r["Bairro"]
    pop = int(r["População Censo 2022"])
    sub_b = df_filt[df_filt["Bairro"] == b]
    conf_b = int((sub_b["Status de Validação"] == "Confirmado").sum())
    linhas_resumo.append({
        "Bairro": b,
        "População (Censo 2022)": pop,
        "Domicílios": int(r["Domicílios (referência da fonte)"]),
        "Densidade (hab/km²)": int(r["Densidade (hab/km²)"]),
        "Registros na Seleção": len(sub_b),
        "Confirmados": conf_b,
        "Confirmadas / 10k hab.": round((conf_b / pop) * 10000, 2) if pop else 0.0,
    })

if linhas_resumo:
    st.dataframe(
        pd.DataFrame(linhas_resumo), use_container_width=True, hide_index=True
    )

# Gráficos
col_g1, col_g2 = st.columns(2)
with col_g1:
    st.subheader("Status de Validação por Bairro")
    ct_status = pd.crosstab(df_filt["Bairro"], df_filt["Status de Validação"])
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    ct_status.plot(kind="bar", ax=ax)
    ax.set_ylabel("Quantidade")
    ax.set_xlabel("")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=0)
    plt.tight_layout()
    st.pyplot(fig)

with col_g2:
    st.subheader("Categoria Comparativa por Bairro")
    ct_cat = pd.crosstab(df_filt["Bairro"], df_filt["Categoria_Comparativa"])
    fig2, ax2 = plt.subplots(figsize=(5.5, 3.5))
    ct_cat.plot(kind="bar", ax=ax2)
    ax2.set_ylabel("Quantidade")
    ax2.set_xlabel("")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=0)
    plt.tight_layout()
    st.pyplot(fig2)

# Mapa (apenas coordenadas decimais válidas dentro do Rio de Janeiro)
df_mapa = df_filt.dropna(subset=["Latitude", "Longitude"]).copy()
df_mapa = df_mapa[
    df_mapa["Latitude"].between(-23.1, -22.7)
    & df_mapa["Longitude"].between(-43.8, -43.0)
]
if not df_mapa.empty:
    st.subheader("Distribuição Geográfica (Coordenadas Válidas)")
    st.map(
        df_mapa.rename(columns={"Latitude": "lat", "Longitude": "lon"})[
            ["lat", "lon"]
        ]
    )

# Tabela detalhada
st.subheader("Detalhamento dos Estabelecimentos (01 ACADEMIAS)")
cols_exibir = [
    "ID",
    "Bairro",
    "Nome do estabelecimento",
    "Endereço",
    "Tipo/Modalidade",
    "Categoria_Comparativa",
    "Status de Validação",
    "Entra na Concorrência Direta?",
    "CNPJ",
    "Nota pública",
    "Nº de avaliações",
    "Fonte principal",
]
st.dataframe(df_filt[cols_exibir], use_container_width=True, hide_index=True)

# Presença digital
st.subheader("Presença Digital (05 PRESENCA DIGITAL)")
df_pres_filt = df_pres[df_pres["Bairro"].isin(bairros_sel)].copy()
cols_pres = [
    "ID",
    "Bairro",
    "Academia",
    "Plataforma",
    "URL do perfil",
    "Seguidores",
    "Nota Pública",
    "Nº Avaliações Públicas",
    "Amostra / critério",
]
st.dataframe(
    df_pres_filt[[c for c in cols_pres if c in df_pres_filt.columns]],
    use_container_width=True,
    hide_index=True,
)

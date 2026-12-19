"""Interface Streamlit do DataPilot: menu Painel + menu Converse com os dados."""
import plotly.express as px
import streamlit as st

from src.llm import responder
from src.metrics import (
    clientes_unicos, produtos_vendidos, receita_mensal, receita_total,
    taxa_cancelamento, ticket_medio, total_pedidos,
)
from src.preprocess import carregar_limpo


def brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data
def carregar_dados():
    return carregar_limpo()


def filtros(df):
    """Sidebar compartilhada: devolve o df filtrado por categoria."""
    with st.sidebar:
        st.subheader(":material/tune: Controle")
        st.caption("Filtre a visualização")
        categorias = sorted(df["categoria"].unique())
        escolhidas = st.pills(
            "Categorias", categorias, selection_mode="multi", key="f_categorias"
        )
    if escolhidas:
        return df[df["categoria"].isin(escolhidas)]
    return df


def pagina_painel():
    df_filtrado = filtros(carregar_dados())

    st.title(":material/dashboard: DataPilot")
    st.caption("Visão consolidada das vendas por categoria e período.")
    if df_filtrado.empty:
        st.warning("Sem dados para os filtros selecionados.")
        return

    mensal = receita_mensal(df_filtrado)

    # Cards (visão rápida das métricas)
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.metric(
            "Receita total", brl(receita_total(df_filtrado)), border=True,
            chart_data=mensal["receita"].tolist(), chart_type="area",
        )
    with col_b:
        st.metric("Pedidos", total_pedidos(df_filtrado), border=True)
        st.metric("Ticket médio", brl(ticket_medio(df_filtrado)), border=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Produtos vendidos", produtos_vendidos(df_filtrado), border=True)
    c2.metric("Clientes únicos", clientes_unicos(df_filtrado), border=True)
    c3.metric("Cancelamento", f"{taxa_cancelamento(df_filtrado):.1f}%", border=True)

    # Gráfico de linhas: evolução da receita por mês
    with st.container(border=True):
        st.subheader(":material/show_chart: Receita por mês")
        fig = px.line(mensal, x="mes", y="receita", markers=True,
                      labels={"mes": "Mês", "receita": "Receita (R$)"})
        fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=380)
        st.plotly_chart(fig, width="stretch")


def pagina_chat():
    df_filtrado = filtros(carregar_dados())

    st.title(":material/forum: Converse com os dados")
    st.caption("O agente consulta os indicadores calculados para responder sobre as vendas.")

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    for m in st.session_state.mensagens:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    pergunta = st.chat_input("Pergunte sobre as vendas")
    if pergunta:
        with st.chat_message("user"):
            st.markdown(pergunta)
        with st.chat_message("assistant"):
            with st.spinner("Analisando..."):
                resposta = responder(pergunta, df_filtrado, st.session_state.mensagens)
            st.markdown(resposta)
        st.session_state.mensagens += [
            {"role": "user", "content": pergunta},
            {"role": "assistant", "content": resposta},
        ]


def main():
    st.set_page_config(page_title="DataPilot", page_icon=":material/dashboard:", layout="wide")
    pagina = st.navigation([
        st.Page(pagina_painel, title="Painel", icon=":material/dashboard:", default=True, url_path="painel"),
        st.Page(pagina_chat, title="Converse com os dados", icon=":material/forum:", url_path="chat"),
    ])
    pagina.run()

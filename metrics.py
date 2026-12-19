"""Indicadores. Regra: receita, ticket, produtos e clientes só consideram
pedidos CONCLUÍDOS. A taxa de cancelamento usa todos os pedidos."""
import pandas as pd


def pedidos_concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "concluido"].copy()


def receita_total(df: pd.DataFrame) -> float:
    return float(pedidos_concluidos(df)["receita"].sum())


def total_pedidos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["pedido_id"].nunique())


def produtos_vendidos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["quantidade"].sum())


def clientes_unicos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["cliente_id"].nunique())


def ticket_medio(df: pd.DataFrame) -> float:
    pedidos = total_pedidos(df)
    return receita_total(df) / pedidos if pedidos else 0.0


def taxa_cancelamento(df: pd.DataFrame) -> float:
    total = df["pedido_id"].nunique()
    cancelados = df.loc[df["status"] == "cancelado", "pedido_id"].nunique()
    return cancelados / total * 100 if total else 0.0


def receita_mensal(df: pd.DataFrame) -> pd.DataFrame:
    return (
        pedidos_concluidos(df)
        .groupby("mes", as_index=False)["receita"].sum()
        .sort_values("mes")
    )


def receita_por_categoria(df: pd.DataFrame) -> pd.DataFrame:
    return (
        pedidos_concluidos(df)
        .groupby("categoria", as_index=False)["receita"].sum()
        .sort_values("receita", ascending=False)
    )


def resumo(df: pd.DataFrame) -> dict:
    """Fatos estruturados que serão enviados à LLM (contexto, não dados crus)."""
    mensal = receita_mensal(df)
    return {
        "receita_total": round(receita_total(df), 2),
        "total_pedidos": total_pedidos(df),
        "ticket_medio": round(ticket_medio(df), 2),
        "produtos_vendidos": produtos_vendidos(df),
        "clientes_unicos": clientes_unicos(df),
        "taxa_cancelamento_pct": round(taxa_cancelamento(df), 2),
        "receita_mensal": dict(zip(mensal["mes"], mensal["receita"].round(2))),
        "receita_por_categoria": dict(
            receita_por_categoria(df).set_index("categoria")["receita"].round(2)
        ),
    }

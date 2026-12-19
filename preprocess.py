"""Limpeza e preparação dos dados (ETL) do DataPilot."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "sales.csv"
CLEAN_PATH = ROOT / "data_processed" / "sales_clean.csv"

COLUNAS_ESPERADAS = [
    "pedido_id", "data", "produto", "categoria", "cliente_id",
    "cidade", "canal", "quantidade", "preco_unitario", "status",
]


def carregar_bruto(path: Path = RAW_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def validar_colunas(df: pd.DataFrame) -> None:
    """Checklist 1: os nomes esperados existem?"""
    faltando = set(COLUNAS_ESPERADAS) - set(df.columns)
    if faltando:
        raise ValueError(f"Colunas ausentes no CSV: {sorted(faltando)}")


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica as transformações do notebook + checklist de qualidade."""
    validar_colunas(df)
    df = df.copy()

    # Checklist 2: tipos (datas e números corretos?)
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce")

    # Padroniza texto (ex.: 'CONCLUIDO', 'Concluido ' -> 'concluido')
    df["status"] = df["status"].str.strip().str.lower()

    # Checklist 3: ausências em campos importantes
    obrigatorios = ["pedido_id", "data", "quantidade", "preco_unitario", "status"]
    df = df.dropna(subset=obrigatorios)

    # Checklist 4: duplicidades (mesma venda duas vezes?)
    df = df.drop_duplicates(subset="pedido_id", keep="first")

    # Colunas derivadas
    df["mes"] = df["data"].dt.to_period("M").astype(str)
    df["receita"] = df["quantidade"] * df["preco_unitario"]
    return df.reset_index(drop=True)


def salvar_limpo(df: pd.DataFrame, path: Path = CLEAN_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, sep=";", decimal=",")


def carregar_limpo(path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Lê o CSV tratado; se não existir, gera a partir do bruto."""
    if not path.exists():
        salvar_limpo(limpar(carregar_bruto()), path)
    return pd.read_csv(path, sep=";", decimal=",", parse_dates=["data"])


if __name__ == "__main__":
    limpo = limpar(carregar_bruto())
    salvar_limpo(limpo)
    print(f"OK: {len(limpo)} linhas salvas em {CLEAN_PATH}")

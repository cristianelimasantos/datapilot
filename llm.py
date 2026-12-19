"""Camada de conversa com LLM via OpenRouter, com function calling (tools).

O OpenRouter expõe uma API compatível com a OpenAI; por isso usamos o SDK
`openai` apontando para https://openrouter.ai/api/v1.

Fluxo: a LLM decide qual ferramenta chamar -> o Pandas calcula -> a LLM só
explica o resultado. Assim ela nunca precisa "adivinhar" números.
"""
import json
import os
import time

from dotenv import load_dotenv
from openai import APIStatusError, OpenAI, RateLimitError

from src.metrics import receita_mensal, resumo, taxa_cancelamento

load_dotenv(override=True)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "~openai/gpt-mini-latest"  # troque em OPENROUTER_MODEL (.env)
MAX_TOOL_ROUNDS = 3
PAUSA_RETRY_S = 3  # espera antes de tentar de novo após 429

SYSTEM_PROMPT = (
    "Você é um analista de vendas. Responda em português, com clareza e sem "
    "inventar dados. Para qualquer número, use as ferramentas disponíveis. "
    "Se nenhuma ferramenta tiver a informação pedida, diga que não sabe."
)

TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "sales_summary",
            "description": "Retorna os principais indicadores consolidados das vendas.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "monthly_revenue",
            "description": "Retorna a receita de pedidos concluídos agrupada por mês.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancellation_rate",
            "description": "Retorna a taxa de cancelamento dos pedidos, em percentual.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def executar_ferramenta(nome: str, df) -> str:
    """Executa a ferramenta pedida pela LLM sobre o df já filtrado."""
    if nome == "sales_summary":
        resultado = resumo(df)
    elif nome == "monthly_revenue":
        mensal = receita_mensal(df)
        resultado = dict(zip(mensal["mes"], mensal["receita"].round(2)))
    elif nome == "cancellation_rate":
        resultado = {"taxa_cancelamento_pct": round(taxa_cancelamento(df), 2)}
    else:
        resultado = {"erro": f"ferramenta desconhecida: {nome}"}
    return json.dumps(resultado, ensure_ascii=False, default=float)


def get_client() -> OpenAI:
    chave = (os.getenv("OPENROUTER_API_KEY") or "").strip().strip("'\"")
    if not chave:
        raise RuntimeError(
            "OPENROUTER_API_KEY não encontrada. Copie .env.example para .env "
            "e preencha a chave."
        )
    return OpenAI(base_url=OPENROUTER_BASE_URL, api_key=chave, max_retries=2)


def listar_modelos() -> list[str]:
    """Modelo principal + reservas (OPENROUTER_FALLBACK_MODELS, separados por vírgula)."""
    principal = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL).strip()
    reservas = [m.strip() for m in os.getenv("OPENROUTER_FALLBACK_MODELS", "").split(",")]
    modelos = [principal] + [m for m in reservas if m]
    return list(dict.fromkeys(modelos))  # remove repetidos, mantém a ordem


def _conversar(client: OpenAI, modelo: str, mensagens: list, df) -> str:
    """Laço de function calling para UM modelo."""
    mensagens = list(mensagens)
    for _ in range(MAX_TOOL_ROUNDS):
        resp = client.chat.completions.create(
            model=modelo, messages=mensagens, tools=TOOLS, temperature=0.2,
        )
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return msg.content or ""
        mensagens.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            mensagens.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": executar_ferramenta(call.function.name, df),
            })
    # Limite de rodadas atingido: pede a resposta final sem ferramentas.
    resp = client.chat.completions.create(model=modelo, messages=mensagens)
    return resp.choices[0].message.content or ""


def _vale_tentar_outro(e: Exception) -> bool:
    """429, erros 5xx e modelo sem suporte/indisponível (400/404) -> próximo modelo."""
    if isinstance(e, RateLimitError):
        return True
    return isinstance(e, APIStatusError) and e.status_code in (400, 404, 408, 500, 502, 503, 504)


def responder(pergunta: str, df_filtrado, historico: list | None = None) -> str:
    if df_filtrado.empty:
        return "Não há dados para os filtros selecionados."
    try:
        client = get_client()
    except RuntimeError as e:
        return f"⚠️ {e}"

    mensagens = [{"role": "system", "content": SYSTEM_PROMPT}]
    mensagens += (historico or [])[-6:]
    mensagens.append({"role": "user", "content": pergunta})

    ultimo_erro: Exception | None = None
    for modelo in listar_modelos():
        for tentativa in range(2):  # 1 retry com pausa para limite de uso
            try:
                return _conversar(client, modelo, mensagens, df_filtrado)
            except Exception as e:
                ultimo_erro = e
                if isinstance(e, RateLimitError) and tentativa == 0:
                    time.sleep(PAUSA_RETRY_S)
                    continue
                break
        if not _vale_tentar_outro(ultimo_erro):
            break  # ex.: 401/402 — trocar de modelo não resolve

    dica = ""
    if isinstance(ultimo_erro, RateLimitError):
        dica = " Limite de uso atingido: aguarde um pouco ou configure OPENROUTER_FALLBACK_MODELS no .env."
    return f"⚠️ Erro ao consultar o OpenRouter: {ultimo_erro}.{dica}"

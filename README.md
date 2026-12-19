# Data Pilot - Análise Inteligente de Dados com Agentes de IA
Painel de vendas com Pandas, Plotly e Streamlit + chat com LLM via OpenRouter (function calling): o Pandas calcula, a IA explica.  


Painel de vendas com **Pandas, Plotly e Streamlit** e um chat para conversar com os dados usando uma **LLM via [OpenRouter](https://openrouter.ai)**.

O projeto segue um princípio simples: **o Pandas calcula e a LLM apenas explica**. A IA nunca recebe a planilha crua nem "adivinha" números; ela chama ferramentas (function calling) que devolvem indicadores já calculados.

<!-- Para incluir prints: salve as imagens em docs/ e descomente as linhas abaixo.
![Painel](docs/painel.png)
![Chat](docs/chat.png)
-->

## Funcionalidades

- **Limpeza de dados** com checklist de qualidade: colunas esperadas, tipos, ausências e duplicidades.
- **Indicadores**: receita total, pedidos, ticket médio, produtos vendidos, clientes únicos e taxa de cancelamento.
- **Painel** com cards, filtro por categoria e gráfico de linhas (Plotly) da receita por mês.
- **Converse com os dados**: chat com histórico, que responde usando as ferramentas `sales_summary`, `monthly_revenue` e `cancellation_rate`.
- **Resiliência**: nova tentativa em caso de limite de uso (429) e modelos reserva configuráveis.

## Regra de negócio

Receita, ticket médio, produtos e clientes consideram **apenas pedidos concluídos**. A taxa de cancelamento considera **todos** os pedidos.

Resultado com o `sales.csv` do repositório de origem (500 pedidos, jan a dez/2025):

| Indicador | Valor |
|---|---|
| Receita total | R$ 653.416,96 |
| Pedidos concluídos | 295 |
| Ticket médio | R$ 2.214,97 |
| Produtos vendidos | 890 |
| Clientes únicos | 94 |
| Cancelamento | 41,0% |

## Estrutura

```
datapilot/
├── data/
│   └── sales.csv              # dados brutos (baixar; ver seção Dados)
├── data_processed/
│   └── sales_clean.csv        # gerado pelo pré-processamento
├── src/
│   ├── app.py                 # interface Streamlit (Painel e Chat)
│   ├── llm.py                 # OpenRouter + function calling
│   ├── metrics.py             # indicadores
│   └── preprocess.py          # limpeza dos dados
├── .streamlit/config.toml     # tema escuro
├── main.py                    # ponto de entrada
├── .env.example               # modelo de configuração
├── pyproject.toml
├── uv.lock
└── README.md
```

## Dados

O arquivo `sales.csv` **não está incluído** neste repositório. Ele foi obtido na pasta `data` do repositório [namaca/data-pilot](https://github.com/namaca/data-pilot/tree/main/data), de **namaca**. Antes de usar, confira a licença e as condições de uso no repositório de origem.

Para rodar o projeto, baixe o arquivo e salve-o em `data/sales.csv`. Colunas esperadas: `pedido_id`, `data`, `produto`, `categoria`, `cliente_id`, `cidade`, `canal`, `quantidade`, `preco_unitario`, `status`.

## Como rodar

Pré-requisitos: Python 3.11+ e [uv](https://docs.astral.sh/uv/).

```bash
git clone <url-do-repositorio>
cd datapilot

uv sync                              # instala as dependências
# baixe o sales.csv e salve em data/sales.csv (ver seção Dados)
cp .env.example .env                 # (Windows cmd: copy .env.example .env)
uv run python -m src.preprocess      # gera data_processed/sales_clean.csv
uv run streamlit run main.py
```

O app abre em `http://localhost:8501`.

## Configuração (`.env`)

Crie uma chave em [openrouter.ai/keys](https://openrouter.ai/keys) e preencha:

```
OPENROUTER_API_KEY=sua-chave-aqui
OPENROUTER_MODEL=google/gemma-4-31b-it:free
OPENROUTER_FALLBACK_MODELS=
```

| Variável | Função |
|---|---|
| `OPENROUTER_API_KEY` | Sua chave do OpenRouter (**nunca** envie ao GitHub) |
| `OPENROUTER_MODEL` | Modelo principal. Precisa aceitar *tools* (function calling) |
| `OPENROUTER_FALLBACK_MODELS` | Modelos reserva, separados por vírgula (opcional) |

O Painel funciona sem chave; ela só é necessária para o chat.

## Como a conversa funciona

1. O usuário pergunta algo no chat.
2. A LLM escolhe uma ferramenta (`sales_summary`, `monthly_revenue` ou `cancellation_rate`).
3. O Pandas calcula sobre os dados já filtrados pelo painel.
4. A LLM explica o resultado em português, sem inventar dados. Se nenhuma ferramenta cobre a pergunta, ela deve dizer que não sabe.

O SDK utilizado é o `openai`, apontado para `https://openrouter.ai/api/v1` (o OpenRouter é compatível com esse formato).

## Limitações conhecidas

- **Modelos gratuitos têm limite de uso.** Podem retornar erro 429 em horários de pico. O app tenta de novo e usa os modelos reserva, mas a disponibilidade depende do OpenRouter.
- **Dados de exemplo.** No `sales.csv` de origem, o preço unitário de um mesmo produto varia muito (por exemplo, de R$ 14 a R$ 1.494), o que indica dado sintético. Por isso, comparações de receita por produto devem ser lidas com cautela.


## Tecnologias

Python · Pandas · Plotly · Streamlit · OpenRouter (SDK `openai`) · uv

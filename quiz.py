"""Quiz MSA - aplicacao interativa (Streamlit).

Este arquivo e apenas o PONTO DE ENTRADA / ROTEADOR:

  1. Configura a pagina e o CSS.
  2. Carrega o banco de questoes (dados/questoes.json).
  3. Inicializa o estado da sessao e despacha para a tela correta.

A logica de cada tela vive em `app/ui/`:
    app/ui/inicio.py     -> tela inicial + area do instrutor (simulado)
    app/ui/quiz.py       -> renderizacao das questoes e respostas
    app/ui/relatorio.py  -> relatorio de desempenho + tela encerrada
    app/ui/estado.py     -> estado da sessao (session_state)
    app/ui/seguranca.py  -> senha do instrutor + detector de troca de aba
Os dados vem de dados/questoes.json (gerado por extrator.py). O app NAO le
PDFs em tempo de execucao.

Executar:
    streamlit run quiz.py
"""

from __future__ import annotations

import json

import streamlit as st
from app import config
from app.ui.estado import inicializar_estado
from app.ui.inicio import tela_inicio
from app.ui.quiz import tela_quiz
from app.ui.relatorio import tela_encerrado, tela_relatorio

# --------------------------------------------------------------------------- #
# Configuracao geral
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="Quiz MSA",
    page_icon="🎵",
    layout="wide",                 # aproveita telas largas (PC); empilha no celular
    initial_sidebar_state="collapsed",
)

ARQUIVO_JSON = config.ARQUIVO_JSON
# Ajustes de estilo para melhor leitura no celular (texto e botoes maiores).
st.markdown(
    """
    <style>
        [data-testid="stImage"] img {
        max-width: 100% !important;
        height: auto !important;
        object-fit: contain;
    }
    @media (max-width: 640px) {
        .block-container { padding-left: 0.8rem; padding-right: 0.8rem; }
        h1, h2, h3 { font-size: 1.3rem !important; }
        .stRadio label { font-size: 1.05rem !important; }
        .stButton button { width: 100%; font-size: 1.05rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Carregamento dos dados
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False, ttl=60)
def carregar_dados() -> dict:
    """Le o banco de questoes gerado pelo extrator."""
    if not ARQUIVO_JSON.exists():
        return {"fases": [], "total_questoes": 0, "total_figuras": 0}
    with open(ARQUIVO_JSON, encoding="utf-8") as f:
        return json.load(f)


DADOS = carregar_dados()
FASES = {fase["fase"]: fase["questoes"] for fase in DADOS.get("fases", [])}
MODULOS_DISPONIVEIS = sorted(FASES.keys())


# --------------------------------------------------------------------------- #
# Roteador
# --------------------------------------------------------------------------- #
def main() -> None:
    inicializar_estado()
    tela = st.session_state.tela
    if tela == "inicio":
        tela_inicio(FASES, MODULOS_DISPONIVEIS)
    elif tela == "quiz":
        tela_quiz()
    elif tela == "relatorio":
        tela_relatorio()
    elif tela == "encerrado":
        tela_encerrado()


if __name__ == "__main__":
    main()


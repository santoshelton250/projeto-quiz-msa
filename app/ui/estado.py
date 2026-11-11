"""Estado da sessao do Streamlit (inicializacao e reinicio).

Centraliza as chaves usadas em `st.session_state`, evitando que cada tela
precise saber/duplicar os valores padrao.
"""

from __future__ import annotations

import streamlit as st

# Valores padrao do estado da sessao.
PADROES = {
    "tela": "inicio",            # inicio | quiz | relatorio | encerrado
    "aluno": "",
    "modulo": None,
    "questoes": [],              # questoes da sessao atual
    "indice": 0,
    "respondidas": 0,
    "acertos": 0,
    "erros": 0,
    "registros_erro": [],
    "ja_respondida": False,
    "ultimo_acerto": None,
    "pdf_bytes": None,           # relatorio em PDF (cache da sessao)
    "modo_simulado": False,      # True quando a sessao eh um simulado
    "fases_simulado": "",        # texto "Fase 1 a 16" para exibicao
    "senha_liberada": False,     # instrutor autenticou nesta sessao
    "saidas_tela": 0,            # n de vezes que saiu da tela no simulado
}


def inicializar_estado() -> None:
    """Garante que todas as chaves padrao existam no session_state."""
    for chave, valor in PADROES.items():
        if chave not in st.session_state:
            st.session_state[chave] = valor


def reiniciar() -> None:
    """Limpa toda a sessao e reaplica os valores padrao."""
    for chave in list(st.session_state.keys()):
        del st.session_state[chave]
    inicializar_estado()

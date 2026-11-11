"""Testes da camada de estado da sessao (app/ui/estado.py).

Usa um session_state falso (dict) para testar inicializar_estado/reiniciar
sem depender de um servidor Streamlit.

Nota: `inicializar_estado` opera sobre o `st.session_state` importado no
modulo; por isso fazemos monkeypatch substituindo o atributo do modulo.
"""

from __future__ import annotations

import pytest

from app.ui import estado


class FakeState(dict):
    """Substituto minimo de st.session_state (dict com acesso por atributo)."""

    def __getattr__(self, item):
        try:
            return self[item]
        except KeyError as exc:  # pragma: no cover - comportamento defensivo
            raise AttributeError(item) from exc

    def __setattr__(self, key, value):
        self[key] = value


@pytest.fixture
def fake_state(monkeypatch):
    state = FakeState()
    monkeypatch.setattr(estado.st, "session_state", state)
    return state


def test_inicializar_cria_todas_as_chaves(fake_state):
    estado.inicializar_estado()
    assert set(estado.PADROES) <= set(fake_state.keys())
    assert fake_state["tela"] == "inicio"


def test_inicializar_preserva_valores_existentes(fake_state):
    fake_state["tela"] = "quiz"
    fake_state["aluno"] = "Maria"
    estado.inicializar_estado()
    assert fake_state["tela"] == "quiz"
    assert fake_state["aluno"] == "Maria"


def test_reiniciar_limpa_e_reaplica_padroes(fake_state):
    estado.inicializar_estado()
    fake_state["tela"] = "relatorio"
    fake_state["acertos"] = 5
    estado.reiniciar()
    assert fake_state["tela"] == "inicio"
    assert fake_state["acertos"] == 0
    assert set(estado.PADROES) <= set(fake_state.keys())

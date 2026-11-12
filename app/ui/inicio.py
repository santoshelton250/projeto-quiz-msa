"""Tela inicial: dados do aluno, inicio do quiz normal e area do instrutor."""

from __future__ import annotations

import streamlit as st

from app.services.simulados import gerar_questoes_simulado
from app.ui.estado import reiniciar  # noqa: F401  (reexportado para conveniencia)
from app.ui.seguranca import senha_instrutor_confere


def tela_inicio(FASES: dict, modulos_disponiveis: list[int]) -> None:
    st.title("🎵 Quiz MSA")
    st.write("Bem-vindo! Preencha os campos abaixo para começar.")

    if not FASES:
        st.error(
            "Nenhuma questão encontrada. Rode o extrator primeiro: "
            "`python extrator.py`."
        )
        return

    # Campos empilhados (um abaixo do outro).
    nome = st.text_input("Nome do aluno", key="campo_nome")
    modulo = st.text_input(
        "Fase",
        key="campo_modulo",
        placeholder=f"Digite um número de {modulos_disponiveis[0]} a "
        f"{modulos_disponiveis[-1]}",
    )
    numero_txt = st.text_input(
        "Questão (nº)",
        key="campo_numero",
        placeholder="Ex.: 1 (começa a partir desta questão)",
    )

    if st.button("Iniciar Quiz", type="primary", use_container_width=True):
        _iniciar_quiz(nome, modulo, numero_txt, modulos_disponiveis, FASES)

    st.divider()

    # --- Area do instrutor: gerar simulado (protegido por senha) ---
    with st.expander("🔒 Gerar simulado (instrutor)"):
        st.caption(
            "Área exclusiva do instrutor/professor. Informe a senha para "
            "gerar um simulado com questões sorteadas do banco."
        )
        senha_digitada = st.text_input(
            "Senha do instrutor",
            type="password",
            key="campo_senha",
        )
        if st.button("Liberar geração", use_container_width=True):
            if senha_instrutor_confere(senha_digitada):
                st.session_state.senha_liberada = True
                st.success("Senha correta. Preencha os dados do simulado abaixo.")
            else:
                st.session_state.senha_liberada = False
                st.error("Senha incorreta.")

        if st.session_state.get("senha_liberada"):
            _form_gerar_simulado(FASES, modulos_disponiveis)


def _iniciar_quiz(
    nome: str, modulo_txt: str, numero_txt: str,
    modulos_disponiveis: list[int], FASES: dict,
) -> None:
    if not nome.strip():
        st.warning("Por favor, insira o nome do aluno.")
        return

    # Valida modulo digitado.
    try:
        modulo = int(str(modulo_txt).strip())
    except (TypeError, ValueError):
        st.warning("Digite um número de fase válido.")
        return
    if modulo not in FASES:
        st.warning(
            f"Fase {modulo} não encontrada. "
            f"Fases disponíveis: {modulos_disponiveis}."
        )
        return

    numeros = [q["numero"] for q in FASES[modulo]]

    # Questao inicial: se em branco, comeca da primeira.
    if str(numero_txt).strip() == "":
        numero_inicial = numeros[0]
    else:
        try:
            numero_inicial = int(str(numero_txt).strip())
        except (TypeError, ValueError):
            st.warning("Digite um número de questão válido.")
            return
        if numero_inicial not in numeros:
            st.warning(
                f"A questão {numero_inicial} não existe na fase {modulo}. "
                f"Faixa disponível: {numeros[0]} a {numeros[-1]}."
            )
            return

    selecionadas = [q for q in FASES[modulo] if q["numero"] >= numero_inicial]
    if not selecionadas:
        st.warning("Nenhuma questão para iniciar.")
        return

    st.session_state.aluno = nome.strip()
    st.session_state.modulo = modulo
    st.session_state.questoes = selecionadas
    st.session_state.indice = 0
    st.session_state.respondidas = 0
    st.session_state.acertos = 0
    st.session_state.erros = 0
    st.session_state.registros_erro = []
    st.session_state.ja_respondida = False
    st.session_state.ultimo_acerto = None
    st.session_state.pdf_bytes = None
    st.session_state.tela = "quiz"
    st.rerun()


def _form_gerar_simulado(FASES: dict, modulos_disponiveis: list[int]) -> None:
    minimo, maximo = modulos_disponiveis[0], modulos_disponiveis[-1]

    st.markdown("**Configurar simulado**")
    col1, col2 = st.columns(2)
    with col1:
        fase_ini_txt = st.text_input(
            "Fase inicial", key="sim_fase_ini",
            placeholder=f"{minimo} a {maximo}",
        )
    with col2:
        fase_fim_txt = st.text_input(
            "Fase final", key="sim_fase_fim",
            placeholder=f"{minimo} a {maximo}",
        )

    total_txt = st.text_input(
        "Número de questões", key="sim_total",
        placeholder="Ex.: 30",
    )

    if st.button("Gerar simulado", type="primary", use_container_width=True):
        _iniciar_simulado(
            fase_ini_txt, fase_fim_txt, total_txt, modulos_disponiveis, FASES
        )


def _iniciar_simulado(
    fase_ini_txt: str, fase_fim_txt: str, total_txt: str,
    modulos_disponiveis: list[int], FASES: dict,
) -> None:
    # Valida fase inicial e final.
    try:
        fase_ini = int(str(fase_ini_txt).strip())
        fase_fim = int(str(fase_fim_txt).strip())
    except (TypeError, ValueError):
        st.warning("Digite números de fase válidos.")
        return

    if fase_ini > fase_fim:
        st.warning("A fase inicial deve ser menor ou igual à fase final.")
        return

    fases_existentes = [f for f in modulos_disponiveis
                        if fase_ini <= f <= fase_fim]
    if not fases_existentes:
        st.warning(
            f"Não há fases entre {fase_ini} e {fase_fim}. "
            f"Fases disponíveis: {modulos_disponiveis}."
        )
        return

    # Valida total de questoes.
    try:
        total = int(str(total_txt).strip())
    except (TypeError, ValueError):
        st.warning("Digite um número de questões válido.")
        return
    if total <= 0:
        st.warning("O número de questões deve ser maior que zero.")
        return

    disponiveis_total = sum(len(FASES[f]) for f in fases_existentes)
    if total > disponiveis_total:
        st.warning(
            f"Você pediu {total} questões, mas as fases selecionadas têm "
            f"apenas {disponiveis_total} no total."
        )
        return

    questoes = gerar_questoes_simulado(FASES, fase_ini, fase_fim, total)
    if not questoes:
        st.warning("Não foi possível gerar o simulado. Verifique os dados.")
        return

    # Aplica a sessao do simulado. Nome do aluno vem do campo da tela inicial.
    nome = (st.session_state.get("campo_nome") or "").strip()
    if not nome:
        st.warning(
            "Preencha o nome do aluno no campo acima antes de gerar o simulado."
        )
        return

    st.session_state.aluno = nome
    st.session_state.modulo = fase_ini
    st.session_state.questoes = questoes
    st.session_state.indice = 0
    st.session_state.respondidas = 0
    st.session_state.acertos = 0
    st.session_state.erros = 0
    st.session_state.registros_erro = []
    st.session_state.ja_respondida = False
    st.session_state.ultimo_acerto = None
    st.session_state.pdf_bytes = None
    st.session_state.modo_simulado = True
    st.session_state.fases_simulado = (
        f"Fase {fase_ini}" if fase_ini == fase_fim
        else f"Fases {fase_ini} a {fase_fim}"
    )
    st.session_state.saidas_tela = 0  # zera o contador para este simulado
    # Seguranca: destrava a senha imediatamente. Para gerar outro simulado,
    # o instrutor precisara digitar a senha novamente.
    st.session_state.senha_liberada = False
    st.session_state.tela = "quiz"
    st.rerun()

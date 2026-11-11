"""Tela do quiz: renderizacao das questoes, respostas e feedback."""

from __future__ import annotations

import streamlit as st

from app import config
from app.services.imagens import preparar_imagem, preparar_imagem_questao
from app.ui.seguranca import render_detector_visibilidade, sincronizar_saidas_tela

RAIZ = config.RAIZ
LETRAS = config.LETRAS


def _marcar_alternativa(chave: str, indice: int) -> None:
    """Guarda a alternativa selecionada (mutuamente exclusiva)."""
    st.session_state[chave] = indice


def _navegacao_pos_resposta() -> None:
    """Feedback (sem revelar a correta) + botoes Proxima/Terminar."""
    indice = st.session_state.indice
    questoes = st.session_state.questoes

    if st.session_state.get("ultimo_acerto"):
        st.success("✅ Resposta correta!")
    else:
        st.error("❌ Resposta incorreta.")

    col_a, col_b = st.columns(2)
    tem_proxima = indice < len(questoes) - 1
    with col_a:
        if tem_proxima:
            if st.button("Próxima pergunta", use_container_width=True):
                st.session_state.indice += 1
                st.session_state.ja_respondida = False
                st.session_state.ultimo_acerto = None
                st.rerun()
        else:
            st.info("Esta foi a última pergunta.")
    with col_b:
        if st.button(
            "Terminar e emitir relatório",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.tela = "relatorio"
            st.rerun()


def _registrar_resposta(questao: dict, indice_escolhido: int) -> None:
    """Atualiza contadores e registra o erro (se houver)."""
    correta = questao["correta"]
    acertou = indice_escolhido == correta

    st.session_state.respondidas += 1
    if acertou:
        st.session_state.acertos += 1
    else:
        st.session_state.erros += 1
        # No simulado usamos o numero sequencial; no quiz normal, o do banco.
        if st.session_state.get("modo_simulado"):
            numero_exibir = questao.get("numero_exibicao", questao["numero"])
        else:
            numero_exibir = questao["numero"]
        st.session_state.registros_erro.append(
            {
                "numero": numero_exibir,
                "enunciado": questao["enunciado"],
                "imagem": questao.get("imagem"),
                "resposta_aluno": questao["alternativas"][indice_escolhido],
                "resposta_correta": questao["alternativas"][correta],
            }
        )

    st.session_state.ultimo_acerto = acertou
    st.session_state.ja_respondida = True


def _tela_quiz_alternativas_ilustradas(questao: dict, numero) -> None:
    """Layout especial para questoes cujas ALTERNATIVAS tem figura propria.

    Usado SOMENTE quando a questao possui o campo opcional
    `imagens_alternativas` (dict letra -> caminho). Questoes sem esse campo
    seguem o fluxo tradicional de tela_quiz() e nao passam por aqui.
    """
    imgs_alt = questao.get("imagens_alternativas") or {}
    principal = questao.get("imagem")
    tem_principal = bool(principal) and (RAIZ / principal).exists()

    # Enunciado destacado.
    st.markdown(f"**{questao['enunciado']}**")

    # Figura principal de referencia (nao vinculada a nenhuma alternativa),
    # separada do bloco de alternativas.
    if tem_principal:
        st.caption("Figura de referência:")
        largura_p, altura_p = config.FIGURA_ALTERNATIVA_PRINCIPAL
        img_principal = preparar_imagem(RAIZ / principal, largura_p, altura_p)
        st.image(img_principal, width="content")

    st.write("")

    chave_sel = f"alt_sel_{numero}"
    alternativas = questao["alternativas"]

    # Alternativas ilustradas, uma por linha (empilham no celular).
    for i, texto in enumerate(alternativas):
        letra = LETRAS[i]
        caminho_alt = imgs_alt.get(letra)
        tem_img_alt = bool(caminho_alt) and (RAIZ / caminho_alt).exists()

        with st.container(border=True):
            if tem_img_alt:
                # PC: letra+radio a esquerda, figura a direita (empilha no mobile).
                col_marca, col_img = st.columns([2, 3], gap="small")
                with col_marca:
                    st.radio(
                        f"Alternativa {letra}",
                        options=[letra],
                        index=(0 if st.session_state.get(chave_sel) == i else None),
                        key=f"alt_radio_{numero}_{letra}",
                        disabled=st.session_state.ja_respondida,
                        on_change=_marcar_alternativa,
                        args=(chave_sel, i),
                    )
                with col_img:
                    largura_a, altura_a = config.FIGURA_ALTERNATIVA_IMAGEM
                    img_alt = preparar_imagem(RAIZ / caminho_alt, largura_a, altura_a)
                    st.image(img_alt, width="content")
            else:
                # Alternativa apenas textual (ex.: "Nenhuma das alternativas").
                st.radio(
                    f"{letra}) {texto}",
                    options=[letra],
                    index=(0 if st.session_state.get(chave_sel) == i else None),
                    key=f"alt_radio_{numero}_{letra}",
                    disabled=st.session_state.ja_respondida,
                    on_change=_marcar_alternativa,
                    args=(chave_sel, i),
                )

    st.divider()

    if not st.session_state.ja_respondida:
        if st.button("Confirmar resposta", type="primary", use_container_width=True):
            escolhida = st.session_state.get(chave_sel)
            if escolhida is None:
                st.warning("Selecione uma alternativa antes de confirmar.")
                return
            _registrar_resposta(questao, escolhida)
            st.rerun()
        return

    _navegacao_pos_resposta()


def tela_quiz() -> None:
    questoes = st.session_state.questoes
    indice = st.session_state.indice

    # No simulado: monitora troca de aba/app (apenas registra, nao impede).
    simulado_ativo = st.session_state.get("modo_simulado")
    if simulado_ativo:
        render_detector_visibilidade()
        sincronizar_saidas_tela()

    if not questoes or indice >= len(questoes):
        st.session_state.tela = "relatorio"
        st.rerun()
        return

    questao = questoes[indice]
    # No simulado exibimos numero sequencial (1, 2, 3...); no quiz normal,
    # o numero real da questao no banco.
    simulado = st.session_state.get("modo_simulado")
    if simulado:
        numero = questao.get("numero_exibicao", indice + 1)
        titulo = f"### Simulado — Questão {numero}"
    else:
        numero = questao["numero"]
        titulo = f"### Fase {st.session_state.modulo} — Questão {numero}"

    alternativas = questao["alternativas"]
    tem_imagem = bool(questao.get("imagem")) and (RAIZ / questao["imagem"]).exists()

    st.markdown(titulo)
    if simulado_ativo and int(st.session_state.get("saidas_tela", 0) or 0) > 0:
        st.warning(
            "⚠️ Detectamos que você saiu da tela do simulado. "
            "Isso está sendo registrado no relatório."
        )
    st.caption(
        f"Aluno: {st.session_state.aluno}  |  "
        f"Questão {indice + 1} de {len(questoes)}"
    )
    st.progress((indice) / len(questoes))
    st.divider()

    # DESVIO OPCIONAL: questoes com figuras individuais nas alternativas usam
    # um layout dedicado. Questoes sem o campo seguem o fluxo tradicional.
    if questao.get("imagens_alternativas"):
        _tela_quiz_alternativas_ilustradas(questao, numero)
        return

    # Layout: no PC, enunciado a esquerda e figura a direita; no celular as
    # colunas empilham automaticamente (comportamento nativo do Streamlit).
    if tem_imagem:
        col_texto, col_img = st.columns([3, 2], gap="large")
    else:
        col_texto, col_img = st.container(), None

    alternativa_escolhida = None

    with col_texto:
        st.markdown(f"**{questao['enunciado']}**")
        st.write("")
        rotulos = [f"{LETRAS[i]}) {t}" for i, t in enumerate(alternativas)]
        alternativa_escolhida = st.radio(
            "Selecione sua resposta:",
            options=list(range(len(alternativas))),
            format_func=lambda i: rotulos[i],
            index=None,
            key=f"radio_{numero}",
            disabled=st.session_state.ja_respondida,
        )

        if col_img is not None:
            with col_img:
                imagem = preparar_imagem_questao(RAIZ / questao["imagem"])
                st.image(
                    imagem,
                    caption='Figura da questao',
                    width=(
                        'stretch'
                        if imagem.width > config.FIGURA_LARGURA_STRETCH_PX
                        else 'content'
                    ),
                )

    st.divider()

    if not st.session_state.ja_respondida:
        if st.button("Confirmar resposta", type="primary", use_container_width=True):
            if alternativa_escolhida is None:
                st.warning("Selecione uma alternativa antes de confirmar.")
                return
            _registrar_resposta(questao, alternativa_escolhida)
            st.rerun()
        return

    # Ja respondida: apenas o feedback (sem revelar a resposta correta).
    if st.session_state.get("ultimo_acerto"):
        st.success("✅ Resposta correta!")
    else:
        st.error("❌ Resposta incorreta.")

    col_a, col_b = st.columns(2)
    tem_proxima = indice < len(questoes) - 1
    with col_a:
        if tem_proxima:
            if st.button("Próxima pergunta", use_container_width=True):
                st.session_state.indice += 1
                st.session_state.ja_respondida = False
                st.session_state.ultimo_acerto = None
                st.rerun()
        else:
            st.info("Esta foi a última pergunta.")
    with col_b:
        if st.button(
            "Terminar e emitir relatório",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.tela = "relatorio"
            st.rerun()

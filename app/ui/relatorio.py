"""Telas finais: relatorio de desempenho e sessao encerrada."""

from __future__ import annotations

import streamlit as st
from PIL import Image

from app import config
from app.services.imagens import largura_relatorio
from app.services.pdf import gerar_pdf, nome_arquivo_pdf
from app.ui.estado import reiniciar

RAIZ = config.RAIZ


def _dados_relatorio() -> dict:
    """Empacota o estado da sessao nos dados que o gerador de PDF espera."""
    return {
        "aluno": st.session_state.aluno,
        "modulo": st.session_state.modulo,
        "respondidas": st.session_state.respondidas,
        "acertos": st.session_state.acertos,
        "erros": st.session_state.erros,
        "modo_simulado": bool(st.session_state.get("modo_simulado")),
        "fases_simulado": st.session_state.get("fases_simulado", ""),
        "saidas_tela": int(st.session_state.get("saidas_tela", 0) or 0),
        "registros_erro": st.session_state.registros_erro,
    }


def _nome_arquivo_pdf() -> str:
    return nome_arquivo_pdf(
        st.session_state.aluno,
        st.session_state.modulo,
        bool(st.session_state.get('modo_simulado')),
    )


def _botoes_finais() -> None:
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Reiniciar", use_container_width=True):
            reiniciar()
            st.rerun()
    with col_b:
        if st.button("Encerrar", type="primary", use_container_width=True):
            st.session_state.tela = "encerrado"
            st.rerun()

    # No simulado, oferece saida para a tela inicial (volta a pedir senha).
    if st.session_state.get("modo_simulado"):
        if st.button(
            "🔚 Sair do simulado (voltar ao início)",
            use_container_width=True,
        ):
            reiniciar()  # limpa a sessao: senha volta a ser exigida
            st.rerun()


def tela_relatorio() -> None:
    st.title("📊 Relatório de Desempenho")
    st.markdown(f"**Aluno:** {st.session_state.aluno}")
    if st.session_state.get("modo_simulado"):
        st.markdown(f"**Simulado:** {st.session_state.get('fases_simulado', '')}")
    else:
        st.markdown(f"**Fase:** {st.session_state.modulo}")
    st.divider()

    respondidas = st.session_state.respondidas
    acertos = st.session_state.acertos
    erros = st.session_state.erros

    if respondidas == 0:
        st.warning("Nenhuma questão foi respondida.")
        _botoes_finais()
        return

    porcentagem = (acertos / respondidas) * 100
    col1, col2, col3 = st.columns(3)
    col1.metric("Desempenho", f"{porcentagem:.1f}%")
    col2.metric("Acertos", acertos)
    col3.metric("Erros", erros)

    # Evidencia de comportamento (somente no simulado).
    if st.session_state.get("modo_simulado"):
        saidas = int(st.session_state.get("saidas_tela", 0) or 0)
        if saidas > 0:
            st.warning(
                f"⚠️ Registro de monitoramento: o aluno saiu da tela do "
                f"simulado **{saidas} vez(es)**."
            )
        else:
            st.info(
                "✅ Monitoramento: o aluno permaneceu na tela durante todo "
                "o simulado."
            )
    st.divider()

    if erros == 0:
        st.success("Parabéns! Você acertou todas as questões respondidas.")
    else:
        st.subheader("Revisão das questões incorretas")
        for registro in st.session_state.registros_erro:
            with st.container(border=True):
                st.markdown(f"**Questão {registro['numero']}**")
                st.markdown(f"*Enunciado:* {registro['enunciado']}")

                if registro.get("imagem") and (RAIZ / registro["imagem"]).exists():
                    caminho = RAIZ / registro["imagem"]

                    with Image.open(caminho) as arquivo:
                        largura, altura = arquivo.size

                    largura_final = largura_relatorio(largura, altura)

                    st.image(str(caminho), width=largura_final)

                st.markdown(f"❌ **Sua resposta:** {registro['resposta_aluno']}")
                st.markdown(
                    f"✅ **Resposta correta:** {registro['resposta_correta']}"
                )

    st.divider()

    # Geracao/Download do PDF.
    if st.session_state.pdf_bytes is None:
        st.session_state.pdf_bytes = gerar_pdf(_dados_relatorio())
    st.download_button(
        "📄 Baixar relatório em PDF",
        data=st.session_state.pdf_bytes,
        file_name=_nome_arquivo_pdf(),
        mime="application/pdf",
        use_container_width=True,
    )

    _botoes_finais()


def tela_encerrado() -> None:
    st.title("🎵 Quiz MSA")
    st.success("Sessão encerrada. Você já pode fechar esta aba.")
    if st.button("Iniciar novamente", use_container_width=True):
        reiniciar()
        st.rerun()

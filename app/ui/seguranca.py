"""Seguranca/controle da sessao: senha do instrutor e monitor de troca de aba.

Nao contem regras de negocio de quiz; apenas mecanismos de suporte:
    senha_instrutor_confere  -> valida a senha do instrutor (secrets.toml)
    render_detector_visibilidade -> JS que conta saidas de tela (Page Visibility)
    sincronizar_saidas_tela  -> le o hash 'saidas=N' da URL para o session_state
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components


def senha_instrutor_confere(tentativa: str) -> bool:
    """Compara a senha digitada com a guardada em .streamlit/secrets.toml.

    Sem secrets configurado, nao autoriza (seguro por padrao).
    """
    try:
        senha_correta = str(st.secrets.get("senha_instrutor", ""))
    except Exception:
        return False
    if not senha_correta:
        return False
    return tentativa == senha_correta


def render_detector_visibilidade() -> None:
    """Conta quantas vezes a pagina ficou oculta (aluno saiu da tela).

    Estrategia: o JavaScript acumula a contagem no localStorage do navegador e
    grava o valor na URL (hash). O Python le esse hash via st.query_params e
    sincroniza para o session_state. Nao bloqueia nada: apenas registra.

    Limitacao honesta: o navegador nao permite IMPEDIR a troca de aba, apenas
    detecta. O registro serve como evidencia para o professor no relatorio.
    """
    components.html(
        """<div id="silent"></div>
        <script>
        (function () {
            const CHAVE = "quiz_msa_saidas_tela";
            try {
                if (localStorage.getItem(CHAVE) === null) {
                    localStorage.setItem(CHAVE, "0");
                }
                function contar() {
                    let n = parseInt(localStorage.getItem(CHAVE) || "0", 10);
                    n += 1;
                    localStorage.setItem(CHAVE, String(n));
                    // Publica a contagem na URL do frame pai para o Python ler.
                    try {
                        const base = window.parent.location.href.split("#")[0];
                        window.parent.location.hash = "saidas=" + n;
                    } catch (e) {}
                }
                document.addEventListener("visibilitychange", function () {
                    if (document.visibilityState === "hidden") { contar(); }
                });
                window.addEventListener("blur", function () {
                    const agora = Date.now();
                    const ultimo = parseInt(localStorage.getItem(CHAVE + "_ts") || "0", 10);
                    if (agora - ultimo > 500) {
                        localStorage.setItem(CHAVE + "_ts", String(agora));
                        contar();
                    }
                });
                // Repassa o valor atual para a URL assim que carrega.
                const atual = localStorage.getItem(CHAVE) || "0";
                try {
                    window.parent.location.hash = "saidas=" + atual;
                } catch (e) {}
            } catch (e) {}
        })();
        </script>""",
        height=0,
        width=0,
    )


def sincronizar_saidas_tela() -> None:
    """Le o hash 'saidas=N' da URL e guarda no session_state (so aumenta)."""
    try:
        params = st.query_params
        valor = params.get("saidas")
        if valor is not None:
            n = int(str(valor).split("=")[-1] if "=" in str(valor) else valor)
            atual = int(st.session_state.get("saidas_tela", 0) or 0)
            if n > atual:
                st.session_state.saidas_tela = n
    except Exception:
        pass

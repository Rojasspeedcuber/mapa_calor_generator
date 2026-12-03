import io

import matplotlib.pyplot as plt
import streamlit as st

from mapa_calor_iss_recife import ler_csv, gerar_mapa, validar_colunas, formatar_reais, TITULO_PADRAO


def main():
    st.set_page_config(page_title="Gerador de Mapa de Calor do ISS", layout="wide")

    st.title("Gerador de Mapa de Calor do ISS - Recife")
    st.write(
        "Envie um arquivo CSV (separador `;`) com as colunas **BAIRRO**, **QTD_NOTAS** e **VALOR_ISS** "
        "para gerar o mapa de calor por bairro."
    )

    arquivo = st.file_uploader("Arquivo CSV", type=["csv"])

    if arquivo is None:
        st.info("Aguardando o upload do arquivo CSV.")
        return

    try:
        iss = ler_csv(arquivo.getvalue())
        validar_colunas(iss)
    except Exception as erro:
        st.error(f"Não foi possível ler o CSV: {erro}")
        return

    with st.expander("Dados enviados", expanded=False):
        st.dataframe(iss, width="stretch")

    opcoes_nomes = {
        "Apenas os 10 maiores": "maiores",
        "Todos os bairros": "todos",
        "Nenhum": "nenhum",
    }
    escolha_nomes = st.radio("Nomes dos bairros no mapa", list(opcoes_nomes), horizontal=True)

    titulo = st.text_input("Título do mapa", value=TITULO_PADRAO)

    with st.spinner("Gerando mapa..."):
        fig, nao_encontrados = gerar_mapa(
            iss,
            nomes=opcoes_nomes[escolha_nomes],
            titulo=titulo.strip() or TITULO_PADRAO,
        )

    if not nao_encontrados.empty:
        total = formatar_reais(nao_encontrados["VALOR_ISS"].sum(), None)
        st.warning(
            f"{len(nao_encontrados)} bairros do CSV não foram encontrados no mapa, "
            f"somando {total} em ISS que não aparecem no mapa."
        )
        with st.expander("Ver bairros não encontrados"):
            st.dataframe(
                nao_encontrados.rename(
                    columns={"CHAVE": "Bairro (normalizado)", "QTD_NOTAS": "Qtd. notas", "VALOR_ISS": "Valor do ISS"}
                ),
                width="stretch",
                hide_index=True,
            )

    st.pyplot(fig, width="stretch")

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    st.download_button(
        label="Baixar mapa (PNG)",
        data=buffer.getvalue(),
        file_name="mapa_calor_iss_recife.png",
        mime="image/png",
    )


main()

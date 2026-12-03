import io
import unicodedata
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LogNorm
from matplotlib.ticker import FuncFormatter

BASE_DIR = Path(__file__).parent
CSV_PATH = BASE_DIR / "data" / "bairro_iss_homolog.csv"
GEOJSON_PATH = BASE_DIR / "data" / "bairros-do-recife.geojson"
SAIDA_PATH = BASE_DIR / "mapa_calor_iss_recife.png"

TITULO_PADRAO = "Mapa de calor do ISS por bairro - Recife"

IGNORAR = {"NAO IDENTIFICADO", "TESTE"}
ALIASES = {
    "STO AMARO": "SANTO AMARO",
    "PARANAMIRIM": "PARNAMIRIM",
    "SANTO ANTNIO": "SANTO ANTONIO",
    "SANTA ANTONIO": "SANTO ANTONIO",
    "STO ANTONIO": "SANTO ANTONIO",
    "ENCRIZILHADA": "ENCRUZILHADA",
    "CAMPO GRRANDE": "CAMPO GRANDE",
    "BOA VIAJEM": "BOA VIAGEM",
    "BOA VIAGEM/ RECIFE / PE": "BOA VIAGEM",
    "BOBA VISTA": "BOA VISTA",
    "BOA VISTA - RECIFE, PE": "BOA VISTA",
    "'- BOA VISTA - RECIFE, PE": "BOA VISTA",
    "CODEIRO": "CORDEIRO",
    "COREDIRO": "CORDEIRO",
    "VARZRA": "VARZEA",
    "VARZEA - RECIFE/PE": "VARZEA",
    "CIADE UNIVERSITARIA": "CIDADE UNIVERSITARIA",
    "AGUA FRIAR": "AGUA FRIA",
    "ALTO STA TEREZINHA": "ALTO SANTA TEREZINHA",
    "BAIRRO DAS GRACAS": "GRACAS",
    "FREG DAS GRACAS": "GRACAS",
    "GRACA": "GRACAS",
    "ENGENHO DO MEIO RECIFE": "ENGENHO DO MEIO",
    "ILHA DO RETIRO RECIFE": "ILHA DO RETIRO",
    "IMBIREIBEIRA": "IMBIRIBEIRA",
    "TAMARINEIRARE": "TAMARINEIRA",
    "BEBERIBE RECIFE": "BEBERIBE",
    "PINA - RECIFE/PE": "PINA",
}
COLUNAS_OBRIGATORIAS = {"BAIRRO", "QTD_NOTAS", "VALOR_ISS"}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.upper().split())


def ler_csv(conteudo):
    try:
        return pd.read_csv(io.BytesIO(conteudo), sep=";", encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(io.BytesIO(conteudo), sep=";", encoding="cp1252")


def validar_colunas(iss):
    faltando = COLUNAS_OBRIGATORIAS - set(iss.columns)
    if faltando:
        raise ValueError("Colunas ausentes no CSV: " + ", ".join(sorted(faltando)))


def formatar_reais(valor, _):
    return f"R$ {valor:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")


def preparar_iss(iss_bruto):
    iss = iss_bruto.copy()
    iss["CHAVE"] = iss["BAIRRO"].map(normalizar).replace(ALIASES)
    iss = iss[~iss["CHAVE"].isin(IGNORAR)]
    return iss.groupby("CHAVE", as_index=False)[["QTD_NOTAS", "VALOR_ISS"]].sum()


def gerar_mapa(iss_bruto, caminho_geojson=GEOJSON_PATH, nomes="maiores", titulo=TITULO_PADRAO):
    iss = preparar_iss(iss_bruto)

    bairros = gpd.read_file(caminho_geojson)
    bairros["CHAVE"] = bairros["EBAIRRNOME"].map(normalizar)
    nao_encontrados = iss[~iss["CHAVE"].isin(bairros["CHAVE"])].sort_values("VALOR_ISS", ascending=False)
    bairros = bairros.merge(iss, on="CHAVE", how="left")

    com_dados = bairros["VALOR_ISS"].notna()
    bairros["VALOR_PLOT"] = bairros["VALOR_ISS"].clip(lower=1)

    valor_min = bairros.loc[com_dados, "VALOR_PLOT"].min()
    valor_max = bairros.loc[com_dados, "VALOR_PLOT"].max()
    norm = LogNorm(vmin=valor_min, vmax=valor_max)
    cmap = plt.get_cmap("YlOrRd")

    fig, ax = plt.subplots(figsize=(12, 12))

    bairros[~com_dados].plot(ax=ax, color="#e6e6e6", edgecolor="white", linewidth=0.5)
    bairros[com_dados].plot(
        ax=ax,
        column="VALOR_PLOT",
        cmap=cmap,
        norm=norm,
        edgecolor="white",
        linewidth=0.5,
    )

    if nomes == "todos":
        rotulos = bairros
    elif nomes == "maiores":
        rotulos = bairros[com_dados].nlargest(10, "VALOR_ISS")
    else:
        rotulos = bairros.iloc[0:0]

    for _, linha in rotulos.iterrows():
        ponto = linha.geometry.representative_point()
        ax.annotate(
            linha["EBAIRRNOME"].title(),
            xy=(ponto.x, ponto.y),
            ha="center",
            fontsize=6 if nomes == "todos" else 8,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.7, lw=0),
        )

    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.02)
    cbar.set_label("Valor do ISS (escala logarítmica)")
    cbar.formatter = FuncFormatter(formatar_reais)
    cbar.update_ticks()

    ax.set_title(titulo, fontsize=16, fontweight="bold")
    ax.set_axis_off()

    return fig, nao_encontrados


def main():
    iss = ler_csv(CSV_PATH.read_bytes())
    validar_colunas(iss)
    fig, nao_encontrados = gerar_mapa(iss)

    if not nao_encontrados.empty:
        print(f"{len(nao_encontrados)} bairros do CSV sem correspondência no mapa:")
        print(nao_encontrados.to_string(index=False))

    fig.savefig(SAIDA_PATH, dpi=200, bbox_inches="tight")
    print(f"Mapa salvo em: {SAIDA_PATH}")
    plt.show()


if __name__ == "__main__":
    main()

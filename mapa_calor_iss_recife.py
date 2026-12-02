import unicodedata

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LogNorm
from matplotlib.ticker import FuncFormatter

CSV_PATH = "bairro_iss_homolog.csv"
GEOJSON_PATH = "bairros-do-recife.geojson"
SAIDA_PATH = "mapa_calor_iss_recife.png"

IGNORAR = {"NAO IDENTIFICADO", "TESTE"}
ALIASES = {"STO AMARO": "SANTO AMARO"}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.upper().split())


def ler_csv(caminho):
    try:
        return pd.read_csv(caminho, sep=";", encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(caminho, sep=";", encoding="cp1252")


def formatar_reais(valor, _):
    return f"R$ {valor:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    iss = ler_csv(CSV_PATH)
    iss["CHAVE"] = iss["BAIRRO"].map(normalizar).replace(ALIASES)
    iss = iss[~iss["CHAVE"].isin(IGNORAR)]
    iss = iss.groupby("CHAVE", as_index=False)[["QTD_NOTAS", "VALOR_ISS"]].sum()

    bairros = gpd.read_file(GEOJSON_PATH)
    bairros["CHAVE"] = bairros["EBAIRRNOME"].map(normalizar)
    bairros = bairros.merge(iss, on="CHAVE", how="left")

    nao_encontrados = set(iss["CHAVE"]) - set(bairros["CHAVE"])
    if nao_encontrados:
        print("Bairros do CSV sem correspondência no mapa:", ", ".join(sorted(nao_encontrados)))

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

    for _, linha in bairros[com_dados].nlargest(10, "VALOR_ISS").iterrows():
        ponto = linha.geometry.representative_point()
        ax.annotate(
            linha["EBAIRRNOME"].title(),
            xy=(ponto.x, ponto.y),
            ha="center",
            fontsize=8,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.7, lw=0),
        )

    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.02)
    cbar.set_label("Valor do ISS (escala logarítmica)")
    cbar.formatter = FuncFormatter(formatar_reais)
    cbar.update_ticks()

    ax.set_title("Mapa de calor do ISS por bairro - Recife", fontsize=16, fontweight="bold")
    ax.set_axis_off()

    fig.savefig(SAIDA_PATH, dpi=200, bbox_inches="tight")
    print(f"Mapa salvo em: {SAIDA_PATH}")
    plt.show()


if __name__ == "__main__":
    main()

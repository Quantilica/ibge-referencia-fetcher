"""Constantes da API de dados abertos do IBGE usadas pelo fetcher."""

from __future__ import annotations

SOURCE_ID = "ibge-referencia"

API_HOST = "servicodados.ibge.gov.br"
API_BASE = f"https://{API_HOST}/api"

LOCALIDADES_URL = f"{API_BASE}/v1/localidades"
"""API de localidades (v1); ``view=nivelado`` devolve uma linha por localidade."""

MALHAS_URL = f"{API_BASE}/v3/malhas/estados"
"""API de malhas (v3); uma malha municipal por UF."""

CNAE_SUBCLASSES_URL = f"{API_BASE}/v2/cnae/subclasses"
"""API de classificações da CONCLA (v2): subclasses da CNAE."""

# O ``+`` de ``vnd.geo+json`` vai codificado (``%2B``): sem isso o servidor lê um
# espaço e devolve a malha em SVG, não em GeoJSON.
MALHAS_QUERY = (
    "formato=application/vnd.geo%2Bjson&intrarregiao=municipio&qualidade=minima"
)

UF_CODES: dict[str, str] = {
    "RO": "11",
    "AC": "12",
    "AM": "13",
    "RR": "14",
    "PA": "15",
    "AP": "16",
    "TO": "17",
    "MA": "21",
    "PI": "22",
    "CE": "23",
    "RN": "24",
    "PB": "25",
    "PE": "26",
    "AL": "27",
    "SE": "28",
    "BA": "29",
    "MG": "31",
    "ES": "32",
    "RJ": "33",
    "SP": "35",
    "PR": "41",
    "SC": "42",
    "RS": "43",
    "MS": "50",
    "MT": "51",
    "GO": "52",
    "DF": "53",
}
"""Código IBGE (2 dígitos) de cada UF, pela sigla."""

UFS: tuple[str, ...] = tuple(UF_CODES)
"""Siglas das 27 UFs, na ordem do código IBGE."""

MALHA_BASE_ID = "malha-municipios"
"""Prefixo do nome do bruto de cada malha (``malha-municipios-<uf>@AAAAMMDD.json``)."""

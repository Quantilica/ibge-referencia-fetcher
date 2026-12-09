"""Coletor e conversor Lake Hive das referências territoriais e classificações do IBGE (municípios, distritos, estados, países, malhas e CNAE)."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ibge-referencia-fetcher")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = ["__version__"]

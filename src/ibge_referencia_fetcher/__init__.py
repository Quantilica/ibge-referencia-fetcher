"""Coletor e conversor Lake Hive das referências territoriais do IBGE."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ibge-referencia-fetcher")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = ["__version__"]

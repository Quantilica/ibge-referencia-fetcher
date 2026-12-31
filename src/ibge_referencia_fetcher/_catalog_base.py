"""Shared types and helper constructors for ibge-referencia-fetcher catalogs."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from quantilica.core import catalog


@dataclass(frozen=True)
class DatasetEntry(catalog.DatasetEntry):
    """Represents a single dataset entry to be downloaded."""

    source: str = "ibge-referencia"


static_dataset = partial(catalog.static_dataset, entry_cls=DatasetEntry)

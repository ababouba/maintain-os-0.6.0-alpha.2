"""Importers and exporters registry for bulk operations."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

__all__ = ["exporters", "importers", "register_exporter", "register_importer"]

ImporterFn = Callable[[Session, dict[str, Any]], str]
ExporterFn = Callable[[Session, dict[str, Any]], list[dict[str, Any]]]

importers: dict[str, ImporterFn] = {}
exporters: dict[str, ExporterFn] = {}


def register_importer(entity_type: str, importer: ImporterFn) -> None:
    importers[entity_type] = importer


def register_exporter(entity_type: str, exporter: ExporterFn) -> None:
    exporters[entity_type] = exporter

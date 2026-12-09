"""Generic API schemas derived from the ORM models.

Most resources in a CMMS are "records with a lifecycle": the same columns are
exposed for create, update and read.  Writing three nearly identical Pydantic
models per table would add thousands of lines of boilerplate and let the
contract drift from the database.  Instead the kernel derives the three
schemas from the mapped columns and lets each module override fields,
requiredness and validation where the domain needs it.

Explicit schemas are still used (and preferred) for request bodies that are
not a plain projection of a table: transitions, simulations, logins, imports.
"""

from __future__ import annotations

import base64
import binascii
import datetime as dt
import enum
import json
import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Annotated, Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, create_model
from pydantic.fields import FieldInfo
from sqlalchemy import JSON, DateTime, Numeric, String, Text, Uuid
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import ColumnProperty, Inspectable, Mapper

from cmms.platform.kernel.db import Base, JSONVariant
from cmms.platform.kernel.errors import ValidationError

__all__ = [
    "ApiModel",
    "Cursor",
    "FieldOverride",
    "JsonDecimal",
    "Page",
    "SchemaSet",
    "SchemaSpec",
    "decode_cursor",
    "encode_cursor",
    "make_schemas",
    "snapshot",
]

T = TypeVar("T")

#: Decimal serialized as a JSON string so money and measurements never lose
#: precision in the browser (CON-074).
JsonDecimal = Annotated[Decimal, PlainSerializer(lambda v: format(v, "f"), return_type=str, when_used="json")]

#: Columns that are never accepted from clients.
SYSTEM_COLUMNS = frozenset(
    {
        "id",
        "tenant_id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
        "version",
        "deleted_at",
        "deleted_by",
    }
)


class ApiModel(BaseModel):
    """Base class for every request/response schema."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
        extra="forbid",
        use_enum_values=False,
    )


class Page(BaseModel, Generic[T]):  # noqa: UP046 - Generic[T] keeps compatibility with pydantic 2.7
    """Cursor-paginated collection (keyset pagination, stable under inserts)."""

    items: list[T]
    next_cursor: str | None = None
    total: int | None = None


class Cursor(BaseModel):
    """Opaque keyset cursor."""

    sort: Any = None
    id: uuid.UUID


def encode_cursor(sort_value: Any, identifier: uuid.UUID) -> str:
    payload = {"s": _jsonable(sort_value), "i": str(identifier)}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(value: str) -> Cursor:
    try:
        padded = value + "=" * (-len(value) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode()))
        return Cursor(sort=data.get("s"), id=uuid.UUID(data["i"]))
    except (ValueError, KeyError, TypeError, binascii.Error) as exc:
        raise ValidationError("Invalid pagination cursor.", errors=[{"field": "cursor", "code": "invalid"}]) from exc


def _jsonable(value: Any) -> Any:
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, dt.datetime | dt.date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, str):
        return [_jsonable(v) for v in value]
    return value


def snapshot(instance: Any, *, exclude: Iterable[str] = ()) -> dict[str, Any]:
    """JSON-safe snapshot of a mapped instance (used for audit before/after)."""
    mapper: Mapper[Any] = instance.__mapper__  # type: ignore[attr-defined]
    skip = set(exclude)
    result: dict[str, Any] = {}
    for prop in mapper.column_attrs:
        key = prop.key
        if key in skip:
            continue
        result[key] = _jsonable(getattr(instance, key, None))
    return result


def _column_python_type(column: Any) -> Any:
    col_type = column.type
    if isinstance(col_type, SAEnum):
        return col_type.enum_class or str
    if isinstance(col_type, JSON | JSONVariant):
        return Any
    try:
        python_type = col_type.python_type
    except NotImplementedError:  # pragma: no cover - exotic types
        return Any
    if python_type in (dict, list):
        return Any
    if python_type is Decimal:
        return JsonDecimal
    if python_type is dt.datetime:
        return dt.datetime
    return python_type


@dataclass(frozen=True, slots=True)
class FieldOverride:
    """Per-field customization of a derived schema."""

    type: Any = None
    required: bool | None = None
    default: Any = FieldInfo.default
    description: str | None = None
    readonly: bool = False  # accepted on read, never on create/update
    exclude: bool = False  # omitted from all three schemas
    create_only: bool = False  # accepted on create, immutable afterwards
    ge: float | None = None
    le: float | None = None
    gt: float | None = None
    lt: float | None = None
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None
    examples: list[Any] | None = None


@dataclass(frozen=True)
class SchemaSpec:
    """Declarative description of create/update/read schemas for one model."""

    model: type[Any]
    name: str | None = None
    fields: Mapping[str, FieldOverride] = field(default_factory=dict)
    create_exclude: frozenset[str] = frozenset()
    update_exclude: frozenset[str] = frozenset()
    read_exclude: frozenset[str] = frozenset()
    create_required: frozenset[str] = frozenset()
    create_optional: frozenset[str] = frozenset()
    doc: str = ""
    create_validators: Mapping[str, Any] = field(default_factory=dict)
    update_validators: Mapping[str, Any] = field(default_factory=dict)
    read_validators: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SchemaSet:
    """The three derived schemas plus their model."""

    model: type[Any]
    create: type[ApiModel]
    update: type[ApiModel]
    read: type[ApiModel]

    @property
    def name(self) -> str:
        return str(self.model.__name__)


def _mapped_columns(model: type[Any]) -> list[Any]:
    mapper = model.__mapper__  # type: ignore[attr-defined]
    columns: list[Any] = []
    for prop in mapper.column_attrs:
        assert isinstance(prop, ColumnProperty)
        columns.extend(prop.columns)
    return columns


def _field_info(column: Any, override: FieldOverride, *, required: bool, for_create: bool) -> Any:
    kwargs: dict[str, Any] = {}
    if override.description:
        kwargs["description"] = override.description
    if override.examples:
        kwargs["examples"] = override.examples
    if override.ge is not None:
        kwargs["ge"] = override.ge
    if override.le is not None:
        kwargs["le"] = override.le
    if override.gt is not None:
        kwargs["gt"] = override.gt
    if override.lt is not None:
        kwargs["lt"] = override.lt
    if override.min_length is not None:
        kwargs["min_length"] = override.min_length
    if override.max_length is not None:
        kwargs["max_length"] = override.max_length
    elif isinstance(column.type, String | Text) and getattr(column.type, "length", None):
        kwargs["max_length"] = column.type.length
    if override.pattern is not None:
        kwargs["pattern"] = override.pattern
    if required:
        return Field(..., **kwargs)
    if override.default is not FieldInfo.default:
        return Field(default=override.default, **kwargs)
    return Field(default=None, **kwargs)


def make_schemas(spec: SchemaSpec) -> SchemaSet:
    """Derive ``create``/``update``/``read`` schemas from ``spec.model``."""
    model = spec.model
    name = spec.name or model.__name__
    columns = _mapped_columns(model)

    create_fields: dict[str, Any] = {}
    update_fields: dict[str, Any] = {}
    read_fields: dict[str, Any] = {}

    for column in columns:
        key = column.key
        override = spec.fields.get(key, FieldOverride())
        if override.exclude:
            continue
        annotation = override.type or _column_python_type(column)
        nullable = bool(column.nullable)

        # ---- read -------------------------------------------------------
        if key not in spec.read_exclude:
            read_fields[key] = (annotation | None if nullable else annotation, Field(default=None if nullable else ...))

        if key in SYSTEM_COLUMNS or override.readonly:
            continue

        # ---- create -----------------------------------------------------
        if key not in spec.create_exclude:
            has_default = column.default is not None or column.server_default is not None
            required = not nullable and not has_default
            if key in spec.create_required:
                required = True
            if key in spec.create_optional:
                required = False
            if override.required is not None:
                required = override.required
            ann = annotation if required else (annotation | None)
            create_fields[key] = (ann, _field_info(column, override, required=required, for_create=True))

        # ---- update -----------------------------------------------------
        if key not in spec.update_exclude and not override.create_only:
            update_fields[key] = (
                annotation | None,
                _field_info(column, override, required=False, for_create=False),
            )

    create_model_cls = create_model(  # type: ignore[call-overload]
        f"{name}Create",
        __base__=ApiModel,
        __doc__=spec.doc or f"Create payload for {name}.",
        __validators__=dict(spec.create_validators),
        **create_fields,
    )
    update_model_cls = create_model(  # type: ignore[call-overload]
        f"{name}Update",
        __base__=ApiModel,
        __doc__=f"Partial update payload for {name}. Every field is optional.",
        __validators__=dict(spec.update_validators),
        **update_fields,
    )
    read_model_cls = create_model(  # type: ignore[call-overload]
        f"{name}Read",
        __base__=ApiModel,
        __doc__=f"Representation of {name} returned by the API.",
        __validators__=dict(spec.read_validators),
        **read_fields,
    )
    return SchemaSet(model=model, create=create_model_cls, update=update_model_cls, read=read_model_cls)


def model_columns(model: type[Base] | Any) -> dict[str, Any]:
    """Map of column key -> column for a mapped class."""
    return {column.key: column for column in _mapped_columns(model)}


def is_uuid_column(column: Any) -> bool:
    return isinstance(column.type, Uuid)


def is_datetime_column(column: Any) -> bool:
    return isinstance(column.type, DateTime)


def is_numeric_column(column: Any) -> bool:
    return isinstance(column.type, Numeric)


def coerce_sort_value(column: Any, value: Any) -> Any:
    """Convert a cursor sort value back to the column's Python type."""
    if value is None:
        return None
    if is_uuid_column(column):
        return uuid.UUID(str(value))
    if is_datetime_column(column):
        return dt.datetime.fromisoformat(str(value))
    if is_numeric_column(column):
        return Decimal(str(value))
    return value


ValidatorFactory = Callable[..., Any]


def inspectable_columns(obj: Inspectable) -> list[str]:  # pragma: no cover - helper
    return [prop.key for prop in obj.__mapper__.column_attrs]  # type: ignore[attr-defined]

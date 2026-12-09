"""Persistence kernel: declarative base, mixins, engine/session, tenant guard.

Design notes
------------
* One ``Base`` and one metadata object for the whole monolith.  Every module
  registers its tables on this metadata through its ``domain.models``.
* Tenant isolation is enforced twice (REQ-PLT-030, REQ-SEC-003): PostgreSQL
  row-level security policies (see ``migrations``) and an application-level
  guard that injects ``tenant_id`` criteria into every statement and rejects
  cross-tenant writes.  The application guard is what makes SQLite test runs
  and non-PostgreSQL deployments safe too.
* Timestamps are always aware UTC (CON-073) via :class:`UTCDateTime`.
"""

from __future__ import annotations

import enum
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    TypeDecorator,
    Uuid,
    create_engine,
    event,
    or_,
    select,
    text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    declared_attr,
    mapped_column,
    sessionmaker,
    with_loader_criteria,
)
from sqlalchemy.pool import StaticPool

from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ForbiddenError
from cmms.platform.kernel.ids import new_id

__all__ = [
    "ActorMixin",
    "Base",
    "IdMixin",
    "JSONVariant",
    "JsonDict",
    "JsonList",
    "SoftDeleteMixin",
    "TenantMixin",
    "TimestampMixin",
    "UTCDateTime",
    "VersionMixin",
    "enum_col",
    "get_engine",
    "get_session_factory",
    "session_scope",
    "tenant_scoped_tables",
]

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class UTCDateTime(TypeDecorator[datetime]):
    """``DateTime`` that always yields aware UTC datetimes.

    SQLite drops timezone information; this decorator restores it so that
    application code never compares naive and aware values.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class JSONVariant(TypeDecorator[Any]):
    """JSON on every dialect, JSONB on PostgreSQL."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB

            return JSONB()
        return JSON()


#: Canonical annotations for JSON columns (see ``Base.type_annotation_map``).
JsonDict = dict[str, Any]
JsonList = list[Any]


def enum_col(enum_cls: type[enum.Enum], length: int = 40) -> SAEnum[Any]:
    """Portable enum column: a checked VARCHAR on every dialect.

    Values are the enum *values* (which equal the names for the ``StrEnum``
    types used across the codebase), so the database is readable and
    migrations never depend on native PostgreSQL enum types.
    """
    return SAEnum(
        enum_cls,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        length=length,
        values_callable=lambda cls: [member.value for member in cls],
    )


class Base(DeclarativeBase):
    """Declarative base shared by every module."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)

    # Generic aliases are matched exactly by SQLAlchemy, so every JSON shape
    # used by the models is listed.  Models use ``dict[str, Any]`` and
    # ``list[Any]`` (exported as ``JsonDict`` / ``JsonList``) unless a narrower
    # alias is declared here.
    type_annotation_map = {
        dict[str, Any]: JSONVariant,
        dict[str, str]: JSONVariant,
        dict[str, int]: JSONVariant,
        dict[str, float]: JSONVariant,
        dict[str, object]: JSONVariant,
        dict[Any, Any]: JSONVariant,
        list[Any]: JSONVariant,
        list[str]: JSONVariant,
        list[int]: JSONVariant,
        list[float]: JSONVariant,
        list[dict[str, Any]]: JSONVariant,
        list[uuid.UUID]: JSONVariant,
        Decimal: Numeric(18, 6),
        datetime: UTCDateTime,
        date: Date,
        uuid.UUID: Uuid(as_uuid=True),
        str: String(255),
    }

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        pk = getattr(self, "id", None)
        return f"<{type(self).__name__} id={pk}>"


class IdMixin:
    """Immutable UUIDv7 primary key (REQ-PLT-020)."""

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_id)


class TimestampMixin:
    """Record-time stamps (transaction time)."""

    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class TenantMixin:
    """Marks a table as tenant-scoped; RLS and the app guard apply to it."""

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


class ActorMixin:
    """Who created / last changed the row (denormalized attribution)."""

    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)


class VersionMixin:
    """Optimistic concurrency counter used for ETags (REQ-PLT-013)."""

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    @declared_attr
    def __mapper_args__(cls) -> dict[str, Any]:  # noqa: N805
        return {"version_id_col": cls.__table__.c.version}


class SoftDeleteMixin:
    """Soft delete marker (REQ-PLT-121); hard delete only via retention jobs."""

    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True, index=True)
    deleted_by: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)


# ---------------------------------------------------------------------------
# Engine and session management
# ---------------------------------------------------------------------------
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None
_engine_url: str | None = None


def _configure_sqlite(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


def create_db_engine(url: str, *, echo: bool = False, pool_size: int = 10, max_overflow: int = 20) -> Engine:
    """Create an engine with dialect-appropriate pooling."""
    kwargs: dict[str, Any] = {"echo": echo, "future": True, "pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url or url.endswith("sqlite://"):
            kwargs["poolclass"] = StaticPool
    else:
        kwargs["pool_size"] = pool_size
        kwargs["max_overflow"] = max_overflow
    engine = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        _configure_sqlite(engine)
    return engine


def configure_engine(url: str, **kwargs: Any) -> Engine:
    """(Re)configure the process-wide engine and session factory."""
    global _engine, _session_factory, _engine_url
    if _engine is not None:
        _engine.dispose()
    _engine = create_db_engine(url, **kwargs)
    _engine_url = url
    _session_factory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        from cmms.config import get_settings

        settings = get_settings()
        configure_engine(
            settings.database_url,
            echo=settings.database_echo,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
        )
    assert _engine is not None
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    if _session_factory is None:
        get_engine()
    assert _session_factory is not None
    return _session_factory


def dispose_engine() -> None:
    """Dispose the engine (used by tests and graceful shutdown)."""
    global _engine, _session_factory, _engine_url
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
    _engine_url = None


def engine_url() -> str | None:
    return _engine_url


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session scope for jobs, seeds and tests."""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Tenant guard (defense in depth next to PostgreSQL RLS)
# ---------------------------------------------------------------------------
def _active_tenant() -> uuid.UUID | None:
    return ctx.current_tenant_id()


@event.listens_for(Session, "do_orm_execute")
def _inject_tenant_criteria(execute_state: Any) -> None:
    """Add ``tenant_id = :current`` to every SELECT/UPDATE/DELETE."""
    if execute_state.is_column_load or execute_state.is_relationship_load:
        return
    if execute_state.execution_options.get("skip_tenant_filter"):
        return
    if not (execute_state.is_select or execute_state.is_update or execute_state.is_delete):
        return
    tenant_id = _active_tenant()
    if tenant_id is None:
        return
    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(
            TenantMixin,
            lambda cls: cls.tenant_id == tenant_id,  # type: ignore[no-untyped-call]
            include_aliases=True,
        )
    )


@event.listens_for(Session, "before_flush")
def _guard_tenant_writes(session: Session, *_args: Any) -> None:
    """Stamp new rows with the active tenant and reject cross-tenant writes."""
    if session.info.get("skip_tenant_guard"):
        return
    tenant_id = _active_tenant()
    for instance in session.new:
        if not isinstance(instance, TenantMixin):
            continue
        if instance.tenant_id is None:  # type: ignore[attr-defined]
            if tenant_id is None:
                raise ForbiddenError(f"Cannot create {type(instance).__name__} without a tenant context.")
            instance.tenant_id = tenant_id  # type: ignore[attr-defined]
        elif tenant_id is not None and instance.tenant_id != tenant_id:  # type: ignore[attr-defined]
            raise ForbiddenError(f"Cross-tenant write rejected for {type(instance).__name__}.")
    if tenant_id is None:
        return
    for instance in session.dirty:
        if not isinstance(instance, TenantMixin):
            continue
        history = instance.__dict__.get("tenant_id")
        if history is not None and history != tenant_id:
            raise ForbiddenError(f"Cross-tenant update rejected for {type(instance).__name__}.")


@event.listens_for(Session, "after_begin")
def _set_postgres_tenant(session: Session, transaction: Any, connection: Any) -> None:
    """Publish the tenant to PostgreSQL so RLS policies can see it."""
    if connection.dialect.name != "postgresql":
        return
    tenant_id = _active_tenant()
    if tenant_id is not None:
        connection.execute(text("SELECT set_config('app.tenant_id', :value, true)"), {"value": str(tenant_id)})
    elif session.info.get("bypass_rls"):
        connection.execute(text("SELECT set_config('app.bypass_rls', 'on', true)"))


def tenant_scoped_tables() -> list[str]:
    """Names of every table that carries ``tenant_id`` (RLS + test generator)."""
    return sorted(table.name for table in Base.metadata.tables.values() if "tenant_id" in table.c)


def ilike_any(columns: list[Any], term: str) -> Any:
    """Case-insensitive OR search across columns."""
    pattern = f"%{term}%"
    return or_(*[col.ilike(pattern) for col in columns])


def select_all(model: type[Any]) -> Any:
    """``SELECT * FROM model`` (tenant criteria are injected by the guard)."""
    return select(model)

"""Units registry and deterministic conversion (CON-074, REQ-PLT-111).

Every stored measurement carries an explicit unit.  SI is the internal
canonical form; conversions are pure functions of the registry and never call
an external service.  Units are identified by stable ASCII codes (``degC``,
``m3/s``, ``mm/s`` ...) so that they survive serialization in JSON, MQTT and
Sparkplug payloads.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from math import isfinite

from cmms.platform.kernel.errors import ValidationError

__all__ = ["Quantity", "convert", "dimension_of", "is_known_unit", "normalize_unit", "units_for_dimension"]


@dataclass(frozen=True, slots=True)
class UnitDef:
    """Definition of one unit relative to its SI base unit."""

    code: str
    dimension: str
    factor: Decimal
    offset: Decimal = Decimal(0)
    display: str = ""


def _u(code: str, dimension: str, factor: str, offset: str = "0", display: str = "") -> UnitDef:
    return UnitDef(
        code=code, dimension=dimension, factor=Decimal(factor), offset=Decimal(offset), display=display or code
    )


UNITS: dict[str, UnitDef] = {
    u.code: u
    for u in [
        # dimensionless
        _u("1", "ratio", "1", display=""),
        _u("%", "ratio", "0.01", display="%"),
        _u("ppm", "ratio", "0.000001", display="ppm"),
        # length
        _u("m", "length", "1"),
        _u("mm", "length", "0.001"),
        _u("um", "length", "0.000001", display="µm"),
        _u("km", "length", "1000"),
        _u("ft", "length", "0.3048"),
        _u("in", "length", "0.0254"),
        # mass
        _u("kg", "mass", "1"),
        _u("g", "mass", "0.001"),
        _u("t", "mass", "1000", display="t"),
        _u("lb", "mass", "0.45359237"),
        # time
        _u("s", "time", "1"),
        _u("ms", "time", "0.001"),
        _u("min", "time", "60"),
        _u("h", "time", "3600"),
        _u("d", "time", "86400"),
        # temperature (affine)
        _u("K", "temperature", "1"),
        _u("degC", "temperature", "1", "273.15", "°C"),
        _u("degF", "temperature", "0.5555555555555556", "255.3722222222222", "°F"),
        # pressure
        _u("Pa", "pressure", "1"),
        _u("kPa", "pressure", "1000"),
        _u("MPa", "pressure", "1000000"),
        _u("bar", "pressure", "100000"),
        _u("psi", "pressure", "6894.757293168"),
        # flow
        _u("m3/s", "flow", "1"),
        _u("m3/h", "flow", "0.0002777777777777778"),
        _u("L/min", "flow", "0.000016666666666666667"),
        _u("L/s", "flow", "0.001"),
        _u("gpm", "flow", "0.0000630901964"),
        # vibration / acceleration
        _u("mm/s", "velocity", "0.001"),
        _u("m/s", "velocity", "1"),
        _u("in/s", "velocity", "0.0254"),
        _u("m/s2", "acceleration", "1"),
        _u("g", "acceleration", "9.80665"),
        _u("mm/s2", "acceleration", "0.001"),
        # electrical
        _u("V", "voltage", "1"),
        _u("kV", "voltage", "1000"),
        _u("mV", "voltage", "0.001"),
        _u("A", "current", "1"),
        _u("mA", "current", "0.001"),
        _u("W", "power", "1"),
        _u("kW", "power", "1000"),
        _u("MW", "power", "1000000"),
        _u("hp", "power", "745.6998715822702"),
        _u("J", "energy", "1"),
        _u("kWh", "energy", "3600000"),
        _u("MWh", "energy", "3600000000"),
        # rotational
        _u("Hz", "frequency", "1"),
        _u("rpm", "frequency", "0.016666666666666666"),
        # discrete counters
        _u("count", "count", "1"),
        _u("cycles", "count", "1"),
        _u("starts", "count", "1"),
        # currency is handled by the finance module; not a physical unit
    ]
}

_ALIASES: dict[str, str] = {
    "c": "degC",
    "°c": "degC",
    "celsius": "degC",
    "f": "degF",
    "°f": "degF",
    "fahrenheit": "degF",
    "lpm": "L/min",
    "m3s": "m3/s",
    "m3h": "m3/h",
    "mms": "mm/s",
    "percent": "%",
    "hours": "h",
    "hour": "h",
    "minutes": "min",
    "seconds": "s",
    "days": "d",
    "rpm.": "rpm",
    "none": "1",
    "": "1",
}


@dataclass(frozen=True, slots=True)
class Quantity:
    """A numeric value with an explicit unit."""

    value: Decimal
    unit: str

    def __post_init__(self) -> None:
        if not isfinite(float(self.value)):
            raise ValidationError("quantity value must be finite")
        if not is_known_unit(self.unit):
            raise ValidationError(f"unknown unit: {self.unit!r}", errors=[{"field": "unit", "code": "unknown_unit"}])

    def to(self, unit: str) -> Quantity:
        """Convert to another unit of the same dimension."""
        return Quantity(convert(self.value, self.unit, unit), unit)

    def si(self) -> Quantity:
        """Convert to the SI base unit of the dimension."""
        definition = UNITS[self.unit]
        base = next(
            u.code for u in UNITS.values() if u.dimension == definition.dimension and u.factor == 1 and u.offset == 0
        )
        return self.to(base)

    def as_float(self) -> float:
        return float(self.value)


def normalize_unit(unit: str) -> str:
    """Return the canonical code for a unit string."""
    if unit is None:  # pragma: no cover - defensive
        raise ValidationError("unit is required")
    candidate = unit.strip()
    canonical = _ALIASES.get(candidate.lower(), candidate)
    if canonical not in UNITS:
        raise ValidationError(f"unknown unit: {unit!r}", errors=[{"field": "unit", "code": "unknown_unit"}])
    return canonical


def is_known_unit(unit: str) -> bool:
    try:
        normalize_unit(unit)
    except ValidationError:
        return False
    return True


def dimension_of(unit: str) -> str:
    return UNITS[normalize_unit(unit)].dimension


def units_for_dimension(dimension: str) -> list[str]:
    return sorted(u.code for u in UNITS.values() if u.dimension == dimension)


def convert(value: Decimal | float | int, from_unit: str, to_unit: str) -> Decimal:
    """Convert ``value`` between two units of the same dimension.

    Affine units (temperature) are converted through their SI base.
    """
    src = UNITS[normalize_unit(from_unit)]
    dst = UNITS[normalize_unit(to_unit)]
    if src.dimension != dst.dimension:
        raise ValidationError(
            f"cannot convert {src.code} ({src.dimension}) to {dst.code} ({dst.dimension})",
            errors=[{"field": "unit", "code": "dimension_mismatch"}],
        )
    amount = Decimal(str(value))
    base = amount * src.factor + src.offset
    if dst.factor == 1 and dst.offset == 0:
        return base
    return (base - dst.offset) / dst.factor

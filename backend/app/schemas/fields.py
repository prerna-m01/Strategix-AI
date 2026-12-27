"""Field types shared by the create/update schemas. Limits match the
columns they are stored in, so bad input is a clear 422 instead of a
database error."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints, ValidationInfo


def _text(max_length: int):
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)


Code = Annotated[str, _text(50)]
Name = Annotated[str, _text(255)]
Category = Annotated[str, _text(100)]
Status = Annotated[str, _text(50)]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]
# Numeric(14, 2)
Amount = Annotated[Decimal, Field(ge=0, lt=10**12, decimal_places=2)]


def not_before(start_field: str):
    """Validator for an end date: not before the date in `start_field`."""

    def check(value: date | None, info: ValidationInfo) -> date | None:
        start = info.data.get(start_field)
        if value is not None and start is not None and value < start:
            raise ValueError("The end date cannot be before the start date.")
        return value

    return check

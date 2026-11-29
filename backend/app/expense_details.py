from decimal import Decimal
from typing import Annotated

from pydantic import Field, StrictInt, ValidationError

from .schemas import Odometer, Payload, Text

PositiveDecimal = Annotated[Decimal, Field(gt=0, le=100_000, max_digits=8, decimal_places=3)]


class Fuel(Payload):
    liters: PositiveDecimal | None = None
    price_per_liter: PositiveDecimal | None = None
    fuel_type: Text = ""
    mileage: Odometer | None = None
    station: Text = ""


class Repair(Payload):
    item: Text = ""
    workshop: Text = ""
    fault: Text = ""
    mileage: Odometer | None = None


class Maintenance(Payload):
    item: Text = ""
    mileage: Odometer | None = None
    next_mileage: Odometer | None = None


class Tires(Payload):
    tire_model: Text = ""
    quantity: Annotated[StrictInt, Field(ge=1, le=50)] | None = None
    location: Text = ""


class Toll(Payload):
    section: Text = ""
    station: Text = ""


DETAILS = {"fuel": Fuel, "repair": Repair, "maintenance": Maintenance, "tires": Tires, "toll": Toll}


def validate_details(code, details):
    model = DETAILS.get(code, Payload)
    try:
        parsed = model.model_validate(details)
    except ValidationError as exc:
        fields = "、".join(".".join(map(str, e["loc"])) for e in exc.errors())
        raise ValueError(f"费用扩展字段不正确：{fields}") from exc
    if isinstance(parsed, Maintenance) and parsed.mileage is not None and parsed.next_mileage is not None:
        if parsed.next_mileage <= parsed.mileage:
            raise ValueError("下次保养里程应大于本次保养里程")
    return parsed.model_dump(mode="json", exclude_defaults=True, exclude_none=True)

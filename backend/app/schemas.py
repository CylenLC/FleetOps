from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

Text = Annotated[str, Field(max_length=200)]
Note = Annotated[str, Field(max_length=2000)]
Name = Annotated[str, Field(min_length=1, max_length=150)]
Username = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_.-]{1,63}$")]
Password = Annotated[str, Field(min_length=10, max_length=128)]
Id = Annotated[int, Field(gt=0)]
Fen = Annotated[StrictInt, Field(ge=1, le=100_000_000_000)]
NonnegativeFen = Annotated[StrictInt, Field(ge=0, le=100_000_000_000)]
Odometer = Annotated[StrictInt, Field(ge=0, le=20_000_000)]
Files = Annotated[list[str], Field(max_length=9)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Credentials(Payload):
    model_config = ConfigDict(str_strip_whitespace=False)
    username: Annotated[str, Field(min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


class PasswordChange(Payload):
    model_config = ConfigDict(str_strip_whitespace=False)
    old_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: Password


class ResetPassword(Payload):
    model_config = ConfigDict(str_strip_whitespace=False)
    password: Password


class WechatCode(Payload):
    code: Annotated[str, Field(min_length=1, max_length=400)]


class WechatBind(WechatCode):
    model_config = ConfigDict(str_strip_whitespace=False)
    password: Annotated[str, Field(min_length=1, max_length=128)]


class VehicleInput(Payload):
    plate: Annotated[str, Field(min_length=2, max_length=24)]
    brand: Text = ""
    model: Text = ""
    kind: Text = ""
    capacity_kg: Annotated[StrictInt, Field(ge=1, le=500_000)] | None = None
    purchased_on: date | None = None
    initial_km: Odometer = 0
    current_km: Odometer = 0
    status: Literal["active", "repair", "inactive"] = "active"
    note: Note = ""

    @field_validator("plate")
    @classmethod
    def normalize_plate(cls, value):
        return value.upper().replace(" ", "")

    @model_validator(mode="after")
    def check_odometer(self):
        if self.current_km < self.initial_km:
            raise ValueError("当前里程不能低于初始里程")
        return self


class DriverInput(Payload):
    name: Name
    phone: Annotated[str, Field(pattern=r"^[+0-9][0-9 -]{5,30}$")]
    hired_on: date | None = None
    note: Note = ""
    active: bool = True


class DriverCreate(DriverInput):
    username: Username
    password: Password

    @field_validator("password", mode="before")
    @classmethod
    def preserve_password(cls, value):
        if isinstance(value, str) and value != value.strip():
            raise ValueError("密码首尾不能包含空格")
        return value


class AssignmentInput(Payload):
    vehicle_id: Id | None = None


class CustomerInput(Payload):
    name: Name
    phone: Annotated[str, Field(max_length=32)] = ""
    note: Note = ""
    active: bool = True


class CategoryInput(Payload):
    name: Annotated[str, Field(min_length=1, max_length=100)]
    active: bool = True


class CompanyInput(Payload):
    name: Name
    phone: Annotated[str, Field(max_length=32)] = ""
    address: Text = ""


class IncomeInput(Payload):
    reference: Annotated[str, Field(min_length=1, max_length=64)]
    vehicle_id: Id
    driver_id: Id | None = None
    customer_id: Id
    trip_date: date
    origin: Text = ""
    destination: Text = ""
    base_fen: NonnegativeFen
    extra_fen: NonnegativeFen = 0
    note: Note = ""
    attachment_ids: Files = Field(default_factory=list)

    @model_validator(mode="after")
    def check_total(self):
        if not 0 < self.base_fen + self.extra_fen <= 100_000_000_000:
            raise ValueError("运输收入合计金额超出允许范围")
        return self


class PaymentInput(Payload):
    paid_on: date
    method: Annotated[str, Field(min_length=1, max_length=50)]
    note: Note = ""


class ReceiptInput(PaymentInput):
    amount_fen: Fen
    reference: Annotated[str, Field(min_length=1, max_length=100)]


class ExpenseInput(Payload):
    vehicle_id: Id
    driver_id: Id | None = None
    category_id: Id
    amount_fen: Fen
    occurred_on: date
    payment: Literal["driver", "company", "fuel_card", "etc"]
    note: Note = ""
    details: dict = Field(default_factory=dict)
    attachment_ids: Files = Field(default_factory=list)
    submit: bool = False
    corrects_id: Id | None = None


class ExpenseEdit(ExpenseInput):
    revision: Annotated[int, Field(ge=1)]


class Revision(Payload):
    revision: Annotated[int, Field(ge=1)]


class Decision(Revision):
    action: Literal["approve", "reject"]
    note: Note = ""

    @model_validator(mode="after")
    def check_reason(self):
        if self.action == "reject" and not self.note:
            raise ValueError("请填写驳回原因")
        return self


class Reversal(Payload):
    reason: Annotated[str, Field(min_length=1, max_length=2000)]


class PaymentReversal(Reversal):
    reversed_on: date

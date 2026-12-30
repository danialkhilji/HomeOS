from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator


class BirthdayCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    month: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=31)

    @model_validator(mode="after")
    def check_real_date(self) -> "BirthdayCreate":
        # Checked against a leap year, so 29 February is allowed but 31 April isn't
        try:
            date(2000, self.month, self.day)
        except ValueError:
            raise ValueError(f"{self.day}/{self.month} isn't a real date") from None
        return self


class BirthdayResponse(BaseModel):
    id: int
    name: str
    month: int
    day: int
    created_at: datetime

    model_config = {"from_attributes": True}


class UpcomingBirthdayResponse(BaseModel):
    id: int
    name: str
    month: int
    day: int
    days_until: int

    model_config = {"from_attributes": True}

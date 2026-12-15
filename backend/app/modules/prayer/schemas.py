from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

# AlAdhan calculation methods (https://api.aladhan.com/v1/methods), minus 99 which needs custom angles
CALCULATION_METHODS: dict[int, str] = {
    0: "Shia Ithna-Ashari, Leva Institute, Qum",
    1: "University of Islamic Sciences, Karachi",
    2: "Islamic Society of North America (ISNA)",
    3: "Muslim World League",
    4: "Umm Al-Qura University, Makkah",
    5: "Egyptian General Authority of Survey",
    7: "Institute of Geophysics, University of Tehran",
    8: "Gulf Region",
    9: "Kuwait",
    10: "Qatar",
    11: "Majlis Ugama Islam Singapura, Singapore",
    12: "Union Organization Islamic de France",
    13: "Diyanet İşleri Başkanlığı, Turkey (experimental)",
    14: "Spiritual Administration of Muslims of Russia",
    15: "Moonsighting Committee Worldwide (Moonsighting.com)",
    16: "Dubai (experimental)",
    17: "Jabatan Kemajuan Islam Malaysia (JAKIM)",
    18: "Tunisia",
    19: "Algeria",
    20: "Kementerian Agama Republik Indonesia",
    21: "Morocco",
    22: "Comunidade Islamica de Lisboa",
    23: "Ministry of Awqaf, Islamic Affairs and Holy Places, Jordan",
}

MAX_OFFSET_MINUTES = 60

Offset = Annotated[int, Field(ge=-MAX_OFFSET_MINUTES, le=MAX_OFFSET_MINUTES)]


class PrayerTime(BaseModel):
    name: str
    time: str


class PrayerTimesResponse(BaseModel):
    prayers: list[PrayerTime]
    current_prayer: str | None = None
    hijri_date: str | None = None
    # Method AlAdhan actually used, so Settings can show what Auto picked
    method_name: str | None = None


class PrayerSettingsSchema(BaseModel):
    # None = Auto, AlAdhan picks the nearest authority for the location
    method: int | None = None
    # 0 = Standard (Shafi, Maliki, Hanbali), 1 = Hanafi; only changes Asr
    school: Literal[0, 1] = 0
    fajr_offset: Offset = 0
    dhuhr_offset: Offset = 0
    asr_offset: Offset = 0
    maghrib_offset: Offset = 0
    isha_offset: Offset = 0

    model_config = {"from_attributes": True}

    @field_validator("method")
    @classmethod
    def method_must_be_known(cls, value: int | None) -> int | None:
        if value is not None and value not in CALCULATION_METHODS:
            raise ValueError("Unknown calculation method")
        return value


class CalculationMethod(BaseModel):
    id: int
    name: str

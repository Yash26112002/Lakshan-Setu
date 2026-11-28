"""One medicine row of a prescription, as the doctor fills it in on the Prescribe panel."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RxItem:
    medicine: str
    strength: str = ""
    dose_count: str = "1"
    form: str = "tablet"
    frequency: str = ""
    timing: str = ""
    duration_days: int | None = None
    duration_weeks: int | None = None

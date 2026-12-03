"""Strict Pydantic schemas used by the Day 01 maintenance analyser."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MaintenanceCategory = Literal[
    "HVAC",
    "Electrical",
    "Plumbing",
    "Elevators",
    "Fire & Life Safety",
    "Structural",
    "Cleaning & Housekeeping",
    "Security & Access",
    "Other",
]


class MaintenanceRequestAnalysis(BaseModel):
    """Validated fields extracted from an untrusted maintenance request."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    property_name: str | None = Field(
        description=(
            "Extract only the property or building name explicitly stated in the request. "
            "Do not infer it; use null if it is not stated."
        )
    )
    location_detail: str | None = Field(
        description=(
            "Extract only the stated building, floor, zone, suite, or area. "
            "Do not infer it; use null if it is not stated."
        )
    )
    asset: str | None = Field(
        description=(
            "Extract only the equipment or asset and asset tag explicitly stated. "
            "Do not infer it; use null if neither is stated."
        )
    )
    category: MaintenanceCategory = Field(
        description=(
            "Classify the reported issue using one allowed category, based only on "
            "facts stated in the request."
        )
    )
    issue_summary: str = Field(
        description=(
            "Summarize only the issue facts stated by the reporter; do not infer "
            "causes or add unstated details."
        )
    )
    impact_summary: str = Field(
        description=(
            "Summarize only operational, occupant, or safety impacts stated in the "
            "request. If none are stated, use 'Not stated in request'."
        )
    )
    urgency_indicators: list[str] = Field(
        description=(
            "List urgency or safety indicators explicitly stated in the request; "
            "do not infer risk. Use an empty list if none are stated."
        )
    )
    missing_information: list[str] = Field(
        description=(
            "List missing operational details needed for triage or follow-up, such as "
            "the building/property name, floor or zone, asset tag, or reporter contact. "
            "Include only details that are absent or unclear."
        )
    )
    needs_clarification: bool = Field(
        description=(
            "Set true when the property, location, or issue details are ambiguous or "
            "missing enough to prevent reliable triage; otherwise set false."
        )
    )


class MaintenanceRequestInput(BaseModel):
    """Validated raw maintenance request submitted for analysis."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    raw_text: str = Field(
        min_length=1,
        max_length=4000,
        description="Untrusted maintenance request text, between 1 and 4000 characters.",
    )

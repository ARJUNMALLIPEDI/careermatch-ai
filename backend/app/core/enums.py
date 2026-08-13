"""Shared enums.

Kept separate from both `models/` and `schemas/` so neither layer has to
import from the other just to share an enum -- both `Application` (ORM)
and `ApplicationCreate`/`ApplicationUpdate` (Pydantic) import from here.
"""
import enum


class ApplicationStatus(enum.StrEnum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEWING = "interviewing"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"

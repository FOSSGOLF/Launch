import json
from pathlib import Path

from .types import (
    FROM_UNIT,
    TO_UNIT,
    ClubChanged,
    SessionState,
    SetClub,
    SetShotTags,
    Shot,
    ShotGone,
    ShotMessage,
    ShotProcessing,
    Tags,
    UnitStatus,
    WhichShot,
    schema,
)

__all__ = [
    "FROM_UNIT", "TO_UNIT", "ClubChanged", "SessionState", "SetClub", "SetShotTags", "Shot",
    "ShotGone", "ShotMessage", "ShotProcessing", "Tags", "UnitStatus", "WhichShot", "schema",
    "SCHEMA_FILE", "schema_text",
]

SCHEMA_FILE = Path(__file__).with_name("messages.schema.json")


def schema_text() -> str:
    return json.dumps(schema(), indent=1, ensure_ascii=False) + "\n"

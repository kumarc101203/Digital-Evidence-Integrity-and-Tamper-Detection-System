"""Case model: the 13 evidence fields from the B1 specification."""
from __future__ import annotations

from dataclasses import dataclass, asdict, fields


@dataclass
class Evidence:
    """One evidence record with the 13 specified fields."""
    case_id: str
    evidence_id: str
    source: str
    examiner: str
    acquisition_utc: str
    timezone: str
    original_name: str
    stored_name: str
    byte_size: int
    media_type: str
    sha256: str
    sha512: str
    notes: str = ""

    def to_dict(self) -> dict:
        """Return the record as a plain dict."""
        return asdict(self)


EVIDENCE_FIELDS = [f.name for f in fields(Evidence)]

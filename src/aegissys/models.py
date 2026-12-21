"""Normalized records produced by local read-only collectors."""

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

Scalar = str | int | float | bool | None
Row = dict[str, Scalar]


@dataclass(frozen=True)
class CollectionError:
    code: str
    message: str


@dataclass(frozen=True)
class Evidence:
    source: str
    data: list[Row]
    error: CollectionError | None = None
    target: Literal["localhost"] = "localhost"
    id: str = field(default_factory=lambda: str(uuid4()))
    collected_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def collection_status(self) -> Literal["ok", "error"]:
        return "error" if self.error else "ok"

    def to_dict(self) -> dict:
        result = asdict(self)
        result.update(
            collected_at=self.collected_at.isoformat(), collection_status=self.collection_status
        )
        return result

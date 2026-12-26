from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import Enum, auto

from src.domain.broadcast_day import JST

LEASE = timedelta(minutes=30)
RECOVERY_AGE = timedelta(hours=3)

UNFINISHED_STATUSES = ("creating", "producing")


@dataclass(frozen=True)
class ProductionRight:
    generation: int
    lease_expires_at: datetime


class ProductionRefusal(Enum):
    FINISHED = auto()
    HELD = auto()


def broadcast_time(requested: datetime | None, collected_at: datetime) -> datetime:
    return requested or collected_at


def broadcast_day(broadcasted_at: datetime) -> date:
    return broadcasted_at.astimezone(JST).date()


def broadcast_day_bounds(day: date) -> tuple[datetime, datetime]:
    first = datetime.combine(day, time(), tzinfo=JST).astimezone(UTC)
    return first, first + timedelta(days=1)


def must_skip(book_count: int) -> bool:
    return book_count == 0


def _is_held(lease_expires_at: datetime | None, now: datetime) -> bool:
    return lease_expires_at is not None and now < lease_expires_at


def take_production_right(
    status: str, generation: int, lease_expires_at: datetime | None, now: datetime
) -> ProductionRight | ProductionRefusal:
    if status not in UNFINISHED_STATUSES:
        return ProductionRefusal.FINISHED
    if _is_held(lease_expires_at, now):
        return ProductionRefusal.HELD
    return ProductionRight(generation=generation + 1, lease_expires_at=now + LEASE)


def may_finish(status: str, generation: int, held_generation: int) -> bool:
    return status == "producing" and generation == held_generation


def is_abandoned(
    status: str, created_at: datetime, lease_expires_at: datetime | None, now: datetime
) -> bool:
    return (
        status in UNFINISHED_STATUSES
        and not _is_held(lease_expires_at, now)
        and now - created_at >= RECOVERY_AGE
    )

from datetime import UTC, date, datetime, timedelta

import pytest

from src.domain.show_production import (
    LEASE,
    RECOVERY_AGE,
    ProductionRefusal,
    ProductionRight,
    broadcast_day,
    broadcast_day_bounds,
    broadcast_time,
    is_abandoned,
    may_finish,
    must_skip,
    take_production_right,
)

NOW = datetime(2026, 12, 26, 3, 0, tzinfo=UTC)
A_SECOND = timedelta(seconds=1)


# 番組対象日
@pytest.mark.parametrize(
    ("broadcasted_at", "expected"),
    [
        (datetime(2026, 12, 26, 14, 59, 59, tzinfo=UTC), date(2026, 12, 26)),
        (datetime(2026, 12, 26, 15, 0, 0, tzinfo=UTC), date(2026, 12, 27)),
    ],
)
def test_broadcast_day_is_the_japanese_day(
    broadcasted_at: datetime, expected: date
) -> None:
    assert broadcast_day(broadcasted_at) == expected


def test_a_requested_time_wins_over_the_time_of_the_collection() -> None:
    requested = datetime(2026, 12, 23, 15, 0, tzinfo=UTC)

    assert broadcast_time(requested, NOW) == requested


def test_a_show_is_for_the_time_of_the_collection_without_a_request() -> None:
    assert broadcast_time(None, NOW) == NOW


def test_broadcast_day_bounds_hold_exactly_the_moments_of_that_day() -> None:
    first, after_last = broadcast_day_bounds(date(2026, 12, 26))

    assert first == datetime(2026, 12, 25, 15, 0, tzinfo=UTC)
    assert after_last == datetime(2026, 12, 26, 15, 0, tzinfo=UTC)


# 該当なし
@pytest.mark.parametrize(("book_count", "expected"), [(0, True), (1, False)])
def test_only_a_day_without_books_is_skipped(book_count: int, expected: bool) -> None:
    assert must_skip(book_count) is expected


# 制作権を取る
def test_a_waiting_show_gives_the_first_production_right() -> None:
    assert take_production_right("creating", 0, None, NOW) == ProductionRight(
        generation=1, lease_expires_at=NOW + LEASE
    )


@pytest.mark.parametrize("status", ["created", "skipped", "failed"])
def test_a_finished_show_is_never_produced_again(status: str) -> None:
    refusal = take_production_right(status, 1, None, NOW)

    assert refusal is ProductionRefusal.FINISHED


def test_a_show_that_another_run_is_producing_is_refused() -> None:
    refusal = take_production_right("producing", 1, NOW + A_SECOND, NOW)

    assert refusal is ProductionRefusal.HELD


@pytest.mark.parametrize("lease_expires_at", [NOW, NOW - A_SECOND, None])
def test_an_expired_or_returned_right_is_taken_with_the_next_generation(
    lease_expires_at: datetime | None,
) -> None:
    assert take_production_right(
        "producing", 1, lease_expires_at, NOW
    ) == ProductionRight(generation=2, lease_expires_at=NOW + LEASE)


# 制作を終える
def test_the_run_that_holds_the_latest_generation_may_finish() -> None:
    assert may_finish("producing", 2, held_generation=2)


def test_a_run_with_an_older_generation_may_not_finish() -> None:
    assert not may_finish("producing", 2, held_generation=1)


@pytest.mark.parametrize("status", ["creating", "created", "skipped", "failed"])
def test_nobody_may_finish_a_show_that_is_not_being_produced(status: str) -> None:
    assert not may_finish(status, 1, held_generation=1)


# 回収
@pytest.mark.parametrize("status", ["creating", "producing"])
def test_an_unfinished_show_is_abandoned_after_the_recovery_age(status: str) -> None:
    assert is_abandoned(status, NOW - RECOVERY_AGE, None, NOW)
    assert not is_abandoned(status, NOW - RECOVERY_AGE + A_SECOND, None, NOW)


def test_a_show_with_a_valid_right_is_not_abandoned() -> None:
    old = NOW - RECOVERY_AGE

    assert not is_abandoned("producing", old, NOW + A_SECOND, NOW)
    assert is_abandoned("producing", old, NOW, NOW)


@pytest.mark.parametrize("status", ["created", "skipped", "failed"])
def test_a_finished_show_is_never_abandoned(status: str) -> None:
    assert not is_abandoned(status, NOW - RECOVERY_AGE, None, NOW)

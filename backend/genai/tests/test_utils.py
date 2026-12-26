import pytest

from src import utils


@pytest.mark.parametrize(
    ("value", "expected"),
    [(utils.new_id(), True), ("not-a-uuid", False), ("", False)],
)
def test_is_valid_uuid(value, expected):
    assert utils.is_valid_uuid(value) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [("2026-12-26T00:00:00+09:00", True), ("not-a-date", False), ("", False)],
)
def test_is_valid_iso_format(value, expected):
    assert utils.is_valid_iso_format(value) is expected

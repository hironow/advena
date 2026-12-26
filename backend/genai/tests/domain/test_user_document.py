import pytest

from src.domain.user_document import upgrade_keyword


@pytest.mark.parametrize(
    ("saved", "expected"),
    [
        ({"text": "AI"}, {"text": "AI", "updated_at": None, "version": 1}),
        ({"version": 0, "updated_at": "then"}, {"updated_at": "then", "version": 1}),
        ({"version": 1}, {"version": 1}),
    ],
)
def test_upgrade_keyword(saved, expected):
    assert upgrade_keyword(saved) == expected

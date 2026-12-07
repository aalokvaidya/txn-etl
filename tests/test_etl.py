import pytest

from app.etl import validate


def row(**changes):
    base = {"txn_id": "T1", "account_id": "A1", "amount": "10.00",
            "txn_date": "2026-12-01"}
    return {**base, **changes}


def test_good_row_passes():
    good, bad = validate([row()])
    assert len(good) == 1 and not bad


@pytest.mark.parametrize("changes, reason", [
    ({"account_id": ""}, "missing id"),
    ({"txn_id": "X" * 21}, "id too long"),
    ({"amount": "-5"}, "bad amount"),
    ({"amount": "abc"}, "bad amount"),
    ({"amount": "NaN"}, "bad amount"),
    ({"amount": "1.999"}, "bad amount"),
    ({"txn_date": "2026-13-40"}, "bad date"),
])
def test_bad_rows_rejected(changes, reason):
    good, bad = validate([row(**changes)])
    assert not good
    assert bad[0]["reason"] == reason


def test_duplicate_rejected():
    good, bad = validate([row(), row()])
    assert len(good) == 1
    assert bad[0]["reason"] == "duplicate txn_id"

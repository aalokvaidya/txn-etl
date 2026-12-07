"""Mini ETL: read transactions from CSV, validate, load into Oracle."""
import argparse
import csv
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def check_row(row, seen_ids):
    """Return a reject reason, or None if the row is good."""
    txn_id = (row.get("txn_id") or "").strip()
    account_id = (row.get("account_id") or "").strip()
    if not txn_id or not account_id:
        return "missing id"
    if len(txn_id) > 20 or len(account_id) > 20:
        return "id too long"
    if txn_id in seen_ids:
        return "duplicate txn_id"
    try:
        amount = Decimal((row.get("amount") or "").strip())
    except InvalidOperation:
        return "bad amount"
    if not amount.is_finite() or not 0 < amount < Decimal(10_000_000_000):
        return "bad amount"
    if amount != amount.quantize(Decimal("0.01")):
        return "bad amount"
    try:
        datetime.strptime((row.get("txn_date") or "").strip(), "%Y-%m-%d")
    except ValueError:
        return "bad date"
    return None


def validate(rows):
    good, bad, seen = [], [], set()
    for row in rows:
        reason = check_row(row, seen)
        if reason:
            raw = ",".join(str(v or "") for v in row.values())
            bad.append({"raw_row": raw[:400], "reason": reason})
            continue
        txn_id = row["txn_id"].strip()
        seen.add(txn_id)
        good.append({
            "txn_id": txn_id,
            "account_id": row["account_id"].strip(),
            "amount": Decimal(row["amount"].strip()),
            "txn_date": datetime.strptime(row["txn_date"].strip(), "%Y-%m-%d"),
        })
    return good, bad


def load(good, bad):
    import oracledb  # imported here so tests and dry runs don't need it

    with oracledb.connect(user=os.environ["DB_USER"],
                          password=os.environ["DB_PASSWORD"],
                          dsn=os.environ["DB_DSN"]) as conn:
        with conn.cursor() as cur:
            if good:
                # MERGE makes reruns safe: existing txn_ids are skipped
                cur.executemany(
                    """MERGE INTO transactions t
                       USING (SELECT :txn_id AS txn_id FROM dual) s
                       ON (t.txn_id = s.txn_id)
                       WHEN NOT MATCHED THEN
                         INSERT (txn_id, account_id, amount, txn_date)
                         VALUES (:txn_id, :account_id, :amount, :txn_date)""",
                    good)
            if bad:
                cur.executemany(
                    "INSERT INTO txn_rejects (raw_row, reason) "
                    "VALUES (:raw_row, :reason)", bad)
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    good, bad = validate(read_rows(args.csv_path))
    print(f"good={len(good)} rejected={len(bad)}")
    for item in bad:
        print(f"  {item['reason']}: {item['raw_row']}")
    if not args.dry_run:
        load(good, bad)
        print("load complete")


if __name__ == "__main__":
    main()

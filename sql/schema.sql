-- Run once as etl_app
CREATE TABLE transactions (
    txn_id     VARCHAR2(20 CHAR) PRIMARY KEY,
    account_id VARCHAR2(20 CHAR) NOT NULL,
    amount     NUMBER(12,2)      NOT NULL,
    txn_date   DATE              NOT NULL,
    loaded_at  TIMESTAMP DEFAULT SYSTIMESTAMP
);

CREATE TABLE txn_rejects (
    reject_id   NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    raw_row     VARCHAR2(400 CHAR),
    reason      VARCHAR2(50 CHAR),
    rejected_at TIMESTAMP DEFAULT SYSTIMESTAMP
);

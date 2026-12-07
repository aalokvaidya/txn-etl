-- Run once as SYSTEM inside your pluggable database. Change the password.
CREATE USER etl_app IDENTIFIED BY "ChangeMe_123" QUOTA 100M ON users;
GRANT CREATE SESSION, CREATE TABLE, CREATE SEQUENCE TO etl_app;

# Al Ahly Fan Store

A student project built with Flask and MySQL. Payments are simulated.

## Setup on Windows

1. Install Python 3.10+ and MySQL 8.0.16+.
2. In MySQL Workbench, run `database_DDL.sql` once, then `database_DML.sql` once.
3. Open Command Prompt in the `website` folder and run these commands.

```cmd
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

4. Set `DB_USER` and `DB_PASSWORD` in `.env`. Keep this file off GitHub.

## Run the store

From the `website` folder, run `.venv\Scripts\python.exe app.py` and open http://127.0.0.1:5000.

## Test accounts

| Role | Email | Password |
|---|---|---|
| Admin | admin@alahly.test | Admin123! |
| Customer | mariam@example.com | Customer123! |

Use `AHLY10` at checkout for 10% off.

# Installation guide

Follow the setup steps in the [README](../README.md#setup). This page gives extra help.

## PostgreSQL

1. Download PostgreSQL 15 or newer from https://www.postgresql.org/download/ and install it.
2. Remember the password you choose for the `postgres` user.
3. On Windows, PostgreSQL starts by itself. To check, open **Services** and look for `postgresql`.

You do not need to create a database. `python -m src.setup_database` does that.

## Settings in `.env`

| Setting | Meaning |
|---|---|
| `DB_HOST`, `DB_PORT` | Where PostgreSQL runs, normally `localhost` and `5432` |
| `DB_NAME` | The project's database |
| `DB_USER`, `DB_PASSWORD` | The project's own login. Setup creates it with this password |
| `DB_TEST_NAME` | Database for tests only. Must end in `_test_db` |
| `DB_ADMIN_USER`, `DB_ADMIN_PASSWORD` | Admin login, used only during setup. Clear the password afterwards |
| `MQTT_HOST`, `MQTT_PORT`, `MQTT_TOPIC` | Where simulated readings arrive |

Changing `DB_PASSWORD` later does not change it in PostgreSQL. Also run this as an administrator:

```sql
ALTER ROLE smart_energy_app PASSWORD 'your_new_password';
```

## If you have no admin login

Ask your administrator to run `database/01_create_database.sql`. Then run:

```
python -m src.setup_database --skip-create
```

## Problems

| Message | What to do |
|---|---|
| `Could not connect to PostgreSQL` | Check that PostgreSQL is running, and check `.env` |
| `Admin login failed` | Set `DB_ADMIN_PASSWORD` in `.env` |
| `Setting ... is missing` | Copy `.env.example` to `.env` |
| `The tables do not exist yet` | Run `python -m src.setup_database` |
| `No module named ...` | Activate the environment and run `pip install -r requirements.txt` |
| PowerShell refuses to run `Activate.ps1` | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then try again |
| Port 8501 is in use | `streamlit run main.py --server.port 8502` |

## Security tip

If PostgreSQL lets you log in without a password, its `pg_hba.conf` file uses `trust`. Any program on the computer can then open every database. Changing `trust` to `scram-sha-256` and reloading PostgreSQL makes it ask for passwords. First make sure you know the `postgres` password, and check that your other projects use passwords.

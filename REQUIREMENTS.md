# Requirements and how to run

## 1. Install first

| Software | Version needed | Tested with |
|---|---|---|
| Python | 3.12 or newer | 3.12.3 |
| PostgreSQL | 15 or newer | 18.1 |
| Web browser | Any modern one | |

For live readings only: internet access and [Wokwi](https://wokwi.com), which runs in the browser. No real ESP32 is needed.

## 2. Python packages

`pip install -r requirements.txt` installs all of these.

| Package | Version | Used for |
|---|---|---|
| streamlit | 1.69.0 | Dashboard |
| pandas | 3.1.2 | Data analysis |
| plotly | 7.3.0 | Charts |
| psycopg[binary] | 3.3.11 | PostgreSQL connection |
| python-dotenv | 1.2.5 | Reading `.env` |
| paho-mqtt | 2.2.0 | Receiving Wokwi readings |
| tzdata | Any | Time zones on Windows |
| pytest | 9.2.0 | Tests only |

## 3. First-time setup

Run these in the project's main folder, with PostgreSQL running.

**Windows PowerShell**

```powershell
py -m venv .venv-win
.venv-win\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**Linux or WSL**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and set:

- `DB_PASSWORD`: choose any strong password
- `DB_ADMIN_PASSWORD`: your PostgreSQL `postgres` password

Then create the database and import the data:

```
python -m src.setup_database
```

## 4. Start the application

Activate the environment, then start the dashboard:

| System | Activate |
|---|---|
| Windows | `.venv-win\Scripts\Activate.ps1` |
| Linux or WSL | `source .venv/bin/activate` |

```
streamlit run main.py
```

Open http://localhost:8501. Press **Ctrl+C** in the terminal to stop.

## 5. Live readings (optional)

1. In a second terminal, activate the environment and run `python -m src.monitoring`.
2. Press **Play** in Wokwi. See the [Wokwi guide](docs/ESP32_WOKWI_GUIDE.md) for the setup.

## 6. Run the tests (optional)

```
python -m pytest
```

Something not working? See the [installation guide](docs/INSTALLATION_GUIDE.md).

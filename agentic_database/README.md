# Mini-ERP SQL Assistant

CS306 Project Part 2, Agentic Database Systems · **Group 41** · Hayrettin Can Akgül (34091), Mahir İnan (34096)

A web application on our MySQL project database. The user asks a question in plain language, an
AI agent writes a `SELECT` query for it, and the user reviews, edits and runs that query. Queries
can also be written by hand. The agent never executes anything. This is a separate application
from Part 1 and does not use MongoDB.

## Setup

Requirements: Python 3.10+, MySQL 8 and an [OpenRouter](https://openrouter.ai/) API key.

1. Install the packages: `pip install -r requirements.txt`
2. Open `database.sql` in MySQL Workbench and run all of it. **It drops and recreates `mini_erp_db`.**
3. In `create_readonly_user.sql`, replace `YOUR_DATABASE_PASSWORD` with a password and run the file as root.
4. Enter the OpenRouter key and the password from step 3 in the **SETTINGS** section at the top of
   `main.py`. Alternatively, copy `.env.example` to `.env` and fill it in; values in `.env` win.
5. Start the application and open http://127.0.0.1:5001:

```
python main.py
```

To try another model, change `MODEL_NAME` in `main.py` and restart.

## Files

| File | Purpose |
|---|---|
| `main.py` | Settings, web routes, entry point |
| `agent.py` | Sends the question and schema to OpenRouter and checks the reply |
| `prompts/system_prompt.txt` | The agent's system prompt; `{schema}` is replaced with the live schema |
| `sql_guard.py` | Accepts only a single read-only `SELECT` |
| `database.py` | Reads the schema and runs queries with the read-only account |
| `templates/`, `static/` | User interface |
| `database.sql` | Creates and fills the whole database |
| `create_readonly_user.sql` | Creates the `SELECT`-only account |

## How writes are prevented

1. The MySQL account has only the `SELECT` privilege.
2. `sql_guard.py` rejects anything except one `SELECT` (or `WITH ... SELECT`) before execution.
3. Each query runs in a `READ ONLY` transaction, with a 15-second limit. At most 1000 rows are shown.

"""CS306 Project Part 2 - Agentic Database Systems (Group 41).

Start the whole application with:   python main.py
"""
import os

from dotenv import load_dotenv

load_dotenv()  # optional: reads a local .env file if there is one

# ======================================================================
#  SETTINGS  -  edit this section only
# ======================================================================
# Each value is read from the environment / .env file if it is defined
# there; otherwise the default written here is used.

# --- OpenRouter ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "YOUR_OPENROUTER_API_KEY")
MODEL_NAME = "nvidia/nemotron-3-ultra-550b-a55b:free"

# --- MySQL (use the read-only account, never root) ---
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "mini_erp_reader")
DB_PASSWORD = os.getenv("DB_PASSWORD", "YOUR_DATABASE_PASSWORD")
DB_NAME = os.getenv("DB_NAME", "mini_erp_db")

# --- Web interface ---
APP_PORT = 5001
# ======================================================================

from flask import Flask, jsonify, render_template, request  # noqa: E402
from mysql.connector import Error as MySQLError  # noqa: E402

from agent import AgentError, SqlAgent  # noqa: E402
from database import Database  # noqa: E402
from sql_guard import UnsafeQueryError, check_select_only  # noqa: E402

app = Flask(__name__)
database = Database(DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME)
agent = SqlAgent(OPENROUTER_API_KEY, MODEL_NAME)


@app.get("/")
def index():
    return render_template("index.html", model=MODEL_NAME, db_name=DB_NAME)


@app.get("/api/status")
def status():
    """Connection info and table list shown in the side panel."""
    try:
        return jsonify(ok=True, user=DB_USER, read_only=database.is_read_only(),
                       tables=database.tables())
    except MySQLError as error:
        return jsonify(ok=False, error=f"Cannot connect to MySQL: {error}")


@app.post("/api/generate")
def generate():
    """Question -> SQL. The query is only returned here, never executed."""
    question = read_text("question")
    if not question:
        return jsonify(error="Please type a question first."), 400
    try:
        schema = database.schema()
    except MySQLError as error:
        return jsonify(error=f"Cannot read the database schema: {error}"), 503
    try:
        return jsonify(agent.generate(question, schema))
    except AgentError as error:
        return jsonify(error=str(error)), 502


@app.post("/api/run")
def run():
    """Runs the query in the editor. Called only by the Run button."""
    sql = read_text("sql")
    try:
        check_select_only(sql)
    except UnsafeQueryError as error:
        return jsonify(error=f"Query rejected: {error}"), 400
    try:
        return jsonify(database.run_select(sql))
    except MySQLError as error:
        return jsonify(error=f"MySQL error: {error}"), 400


def read_text(field):
    """Read one text field from the JSON body ('' if it is missing)."""
    data = request.get_json(silent=True)
    value = data.get(field) if isinstance(data, dict) else None
    return value.strip() if isinstance(value, str) else ""


@app.errorhandler(500)
def server_error(_):
    return jsonify(error="Unexpected server error. See the terminal for details."), 500


if __name__ == "__main__":
    print(f"\n  Mini-ERP SQL Assistant is running: http://127.0.0.1:{APP_PORT}")
    print("  Press Ctrl+C to stop.\n")
    app.run(host="127.0.0.1", port=APP_PORT)

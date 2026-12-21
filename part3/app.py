"""Mini-ERP web application - CS306 Group 41.

Flask backend connecting one web UI to:
  * MySQL   (mini_erp_db)    -> Work Orders, Customers pages
  * MongoDB (mini_erp_nosql) -> Quality Inspections page + activity logs

Run:  python app.py   then open http://127.0.0.1:5000
"""
import os
from datetime import date, datetime
from decimal import Decimal

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, render_template  # noqa: E402
from mysql.connector import Error as MySQLError  # noqa: E402
from pymongo.errors import PyMongoError  # noqa: E402

from db import mongo_db, query  # noqa: E402
from routes import customers, inspections, work_orders  # noqa: E402

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-only-change-me")

app.register_blueprint(work_orders.bp)
app.register_blueprint(customers.bp)
app.register_blueprint(inspections.bp)


@app.template_filter("fmt_date")
def fmt_date(value, with_time=False):
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y %H:%M" if with_time else "%d %b %Y")
    if isinstance(value, date):
        return value.strftime("%d %b %Y")
    return value or "-"


@app.template_filter("money")
def money(value):
    if isinstance(value, (int, float, Decimal)):
        return f"₺{value:,.2f}"
    return value


@app.route("/")
def dashboard():
    stats = {"mysql_ok": True, "mongo_ok": True}
    try:
        stats["status_counts"] = {r["status"]: r["n"] for r in query(
            "SELECT status, COUNT(*) AS n FROM Work_Orders GROUP BY status")}
        stats["work_orders"] = sum(stats["status_counts"].values())
        stats["customers"] = query("SELECT COUNT(*) AS n FROM Customers", one=True)["n"]
        stats["products"] = query("SELECT COUNT(*) AS n FROM Products", one=True)["n"]
        stats["upcoming"] = query("""
            SELECT w.work_order_id, w.scheduled_date, w.target_quantity, w.status,
                   p.name AS product_name, l.name AS line_name
            FROM Work_Orders w JOIN Products p ON p.product_id=w.product_id
            JOIN Production_Lines l ON l.line_id=w.line_id
            WHERE w.status IN ('Planned','In Progress')
            ORDER BY w.scheduled_date LIMIT 5""")
    except MySQLError as e:
        stats.update(mysql_ok=False, mysql_error=str(e), status_counts={}, work_orders=0,
                     customers=0, products=0, upcoming=[])
    try:
        db = mongo_db()
        stats["inspections"] = db.quality_inspections.count_documents({})
        stats["failed"] = db.quality_inspections.count_documents({"result": "Fail"})
        stats["logs"] = list(db.activity_logs.find().sort("timestamp", -1).limit(8))
    except PyMongoError as e:
        stats.update(mongo_ok=False, mongo_error=str(e), inspections=0, failed=0, logs=[])
    return render_template("dashboard.html", s=stats)


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(500)
def server_error(_):
    return render_template("error.html", code=500,
                           message="Unexpected server error. Check that MySQL and MongoDB are running."), 500


def init_mongo():
    """Seed MongoDB automatically on first run so the app works without manual inserts."""
    from database.seed_mongo import seed
    try:
        inserted = seed(mongo_db())
        if inserted:
            print(f"[init] MongoDB seeded with {inserted} sample inspections.")
    except PyMongoError as e:
        print(f"[init] WARNING: MongoDB not reachable ({e}).")


if __name__ == "__main__":
    init_mongo()
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1", port=int(os.getenv("PORT", "5000")))

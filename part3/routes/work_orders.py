"""Work Orders page (MySQL) - CRUD on the Work_Orders table.
Implemented by: Hayrettin Can Akgul
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from mysql.connector import Error as MySQLError
from pymongo.errors import PyMongoError

from db import execute, log_activity, mongo_db, query
from routes.validators import required_text, to_date, to_int

bp = Blueprint("work_orders", __name__, url_prefix="/work-orders")

STATUSES = ["Planned", "In Progress", "Completed", "Cancelled"]


def _lookups():
    products = query("SELECT product_id, name FROM Products ORDER BY name")
    lines = query("SELECT line_id, name, daily_capacity FROM Production_Lines ORDER BY line_id")
    return products, lines


def _validate(form, is_new):
    errors = []
    data = {}
    if is_new:
        data["work_order_id"] = to_int(form.get("work_order_id"), "Work order ID", errors, 1, 99999999)
    d = to_date(form.get("scheduled_date"), "Scheduled date", errors)
    data["scheduled_date"] = d.date() if d else None
    data["target_quantity"] = to_int(form.get("target_quantity"), "Target quantity", errors, 1, 100000)
    data["status"] = required_text(form.get("status"), "Status", errors)
    if data["status"] and data["status"] not in STATUSES:
        errors.append("Status must be one of: " + ", ".join(STATUSES) + ".")
    data["product_id"] = to_int(form.get("product_id"), "Product", errors, 1)
    data["line_id"] = to_int(form.get("line_id"), "Production line", errors, 1)

    # referential checks against the database
    if data["product_id"] and not query("SELECT 1 FROM Products WHERE product_id=%s", (data["product_id"],)):
        errors.append("Selected product does not exist.")
    if data["line_id"] and not query("SELECT 1 FROM Production_Lines WHERE line_id=%s", (data["line_id"],)):
        errors.append("Selected production line does not exist.")
    if is_new and data.get("work_order_id") and query(
            "SELECT 1 FROM Work_Orders WHERE work_order_id=%s", (data["work_order_id"],)):
        errors.append(f"Work order #{data['work_order_id']} already exists.")
    return data, errors


@bp.route("/")
def list_orders():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    line_id = request.args.get("line_id", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    sql = """
        SELECT w.*, p.name AS product_name, l.name AS line_name,
               (SELECT COUNT(*) FROM Stoppage_Logs s WHERE s.work_order_id = w.work_order_id) AS stoppages
        FROM Work_Orders w
        JOIN Products p ON p.product_id = w.product_id
        JOIN Production_Lines l ON l.line_id = w.line_id
        WHERE 1=1"""
    params = []
    if q:
        sql += " AND (p.name LIKE %s OR CAST(w.work_order_id AS CHAR) LIKE %s)"
        params += [f"%{q}%", f"%{q}%"]
    if status:
        sql += " AND w.status = %s"
        params.append(status)
    if line_id:
        sql += " AND w.line_id = %s"
        params.append(line_id)
    if date_from:
        sql += " AND w.scheduled_date >= %s"
        params.append(date_from)
    if date_to:
        sql += " AND w.scheduled_date <= %s"
        params.append(date_to)
    sql += " ORDER BY w.scheduled_date DESC, w.work_order_id DESC"

    try:
        orders = query(sql, params)
        _, lines = _lookups()
    except MySQLError as e:
        flash(f"MySQL error: {e.msg}", "danger")
        orders, lines = [], []
    return render_template("work_orders/list.html", orders=orders, lines=lines, statuses=STATUSES,
                           filters=dict(q=q, status=status, line_id=line_id,
                                        date_from=date_from, date_to=date_to))


@bp.route("/new", methods=["GET", "POST"])
def create():
    products, lines = _lookups()
    if request.method == "POST":
        data, errors = _validate(request.form, is_new=True)
        if not errors:
            try:
                execute("""INSERT INTO Work_Orders
                           (work_order_id, scheduled_date, target_quantity, status, product_id, line_id)
                           VALUES (%s, %s, %s, %s, %s, %s)""",
                        (data["work_order_id"], data["scheduled_date"], data["target_quantity"],
                         data["status"], data["product_id"], data["line_id"]))
                log_activity("CREATE", "Work Order", data["work_order_id"],
                             f"{data['target_quantity']} units, status {data['status']}")
                flash(f"Work order #{data['work_order_id']} was created.", "success")
                return redirect(url_for("work_orders.list_orders"))
            except MySQLError as e:
                errors.append(f"Database error: {e.msg}")
        for err in errors:
            flash(err, "danger")
        return render_template("work_orders/form.html", order=request.form, products=products,
                               lines=lines, statuses=STATUSES, is_new=True), 400
    next_id = query("SELECT COALESCE(MAX(work_order_id), 1000) + 1 AS n FROM Work_Orders", one=True)["n"]
    return render_template("work_orders/form.html", order={"work_order_id": next_id, "status": "Planned"},
                           products=products, lines=lines, statuses=STATUSES, is_new=True)


@bp.route("/<int:work_order_id>/edit", methods=["GET", "POST"])
def edit(work_order_id):
    order = query("SELECT * FROM Work_Orders WHERE work_order_id=%s", (work_order_id,), one=True)
    if not order:
        flash(f"Work order #{work_order_id} not found.", "danger")
        return redirect(url_for("work_orders.list_orders"))
    products, lines = _lookups()
    if request.method == "POST":
        data, errors = _validate(request.form, is_new=False)
        if not errors:
            try:
                execute("""UPDATE Work_Orders SET scheduled_date=%s, target_quantity=%s, status=%s,
                           product_id=%s, line_id=%s WHERE work_order_id=%s""",
                        (data["scheduled_date"], data["target_quantity"], data["status"],
                         data["product_id"], data["line_id"], work_order_id))
                log_activity("UPDATE", "Work Order", work_order_id, f"status {data['status']}")
                flash(f"Work order #{work_order_id} was updated.", "success")
                return redirect(url_for("work_orders.list_orders"))
            except MySQLError as e:
                errors.append(f"Database error: {e.msg}")
        for err in errors:
            flash(err, "danger")
        form = dict(request.form)
        form["work_order_id"] = work_order_id
        return render_template("work_orders/form.html", order=form, products=products, lines=lines,
                               statuses=STATUSES, is_new=False), 400
    order["scheduled_date"] = order["scheduled_date"].isoformat()
    return render_template("work_orders/form.html", order=order, products=products, lines=lines,
                           statuses=STATUSES, is_new=False)


@bp.route("/<int:work_order_id>/delete", methods=["POST"])
def delete(work_order_id):
    # Cross-database RESTRICT: do not orphan an inspection document.
    try:
        linked = mongo_db().quality_inspections.count_documents(
            {"work_order_id": work_order_id})
    except PyMongoError:
        flash("Work order was not deleted: MongoDB is unavailable, so linked inspections cannot be checked.", "danger")
        return redirect(url_for("work_orders.list_orders"))
    if linked:
        flash(f"Work order #{work_order_id} has {linked} linked quality inspection(s) in MongoDB and cannot be deleted. Delete or reassign the inspections first.", "danger")
        return redirect(url_for("work_orders.list_orders"))
    try:
        # Stoppage_Logs rows are removed automatically (ON DELETE CASCADE)
        if execute("DELETE FROM Work_Orders WHERE work_order_id=%s", (work_order_id,)):
            log_activity("DELETE", "Work Order", work_order_id)
            flash(f"Work order #{work_order_id} was deleted (with its stoppage logs).", "success")
        else:
            flash(f"Work order #{work_order_id} not found.", "warning")
    except MySQLError as e:
        flash(f"Could not delete: {e.msg}", "danger")
    return redirect(url_for("work_orders.list_orders"))

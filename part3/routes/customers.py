"""Customers page (MySQL) - CRUD on the Customers table.
Implemented by: Mahir Inan
"""
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from mysql.connector import Error as MySQLError

from db import execute, log_activity, query
from routes.validators import required_text, to_int

bp = Blueprint("customers", __name__, url_prefix="/customers")

PHONE_RE = re.compile(r"^\+?[0-9][0-9 ()-]{6,24}$")
SORTS = {
    "name": "c.company_name ASC",
    "orders": "order_count DESC, c.company_name ASC",
    "id": "c.customer_id ASC",
}


def _validate(form, is_new, current_id=None):
    errors = []
    data = {}
    if is_new:
        data["customer_id"] = to_int(form.get("customer_id"), "Customer ID", errors, 1, 99999999)
    data["company_name"] = required_text(form.get("company_name"), "Company name", errors, 2, 150)
    data["address"] = required_text(form.get("address"), "Address", errors, 5, 255)
    data["phone_number"] = required_text(form.get("phone_number"), "Phone number", errors, 7, 30)
    if data["phone_number"] and not PHONE_RE.match(data["phone_number"]):
        errors.append("Phone number may contain only digits, spaces, '+', '-', '(' and ')'.")

    own_id = data.get("customer_id") if is_new else current_id
    if is_new and own_id and query("SELECT 1 FROM Customers WHERE customer_id=%s", (own_id,)):
        errors.append(f"Customer ID {own_id} already exists.")
    if data["company_name"] and query(
            "SELECT 1 FROM Customers WHERE company_name=%s AND customer_id<>%s",
            (data["company_name"], own_id or 0)):
        errors.append("Another customer already uses this company name.")
    if data["phone_number"] and query(
            "SELECT 1 FROM Customers WHERE phone_number=%s AND customer_id<>%s",
            (data["phone_number"], own_id or 0)):
        errors.append("Another customer already uses this phone number.")
    return data, errors


@bp.route("/")
def list_customers():
    q = request.args.get("q", "").strip()
    has_orders = request.args.get("has_orders", "")
    sort = request.args.get("sort", "name")
    sql = """
        SELECT c.*, COUNT(s.order_id) AS order_count, MAX(s.order_date) AS last_order
        FROM Customers c LEFT JOIN Sales_Orders s ON s.customer_id = c.customer_id
        WHERE 1=1"""
    params = []
    if q:
        sql += " AND (c.company_name LIKE %s OR c.address LIKE %s OR c.phone_number LIKE %s)"
        params += [f"%{q}%"] * 3
    sql += " GROUP BY c.customer_id"
    if has_orders == "yes":
        sql += " HAVING order_count > 0"
    elif has_orders == "no":
        sql += " HAVING order_count = 0"
    sql += " ORDER BY " + SORTS.get(sort, SORTS["name"])
    try:
        customers = query(sql, params)
    except MySQLError as e:
        flash(f"MySQL error: {e.msg}", "danger")
        customers = []
    return render_template("customers/list.html", customers=customers,
                           filters=dict(q=q, has_orders=has_orders, sort=sort))


@bp.route("/<int:customer_id>")
def detail(customer_id):
    customer = query("SELECT * FROM Customers WHERE customer_id=%s", (customer_id,), one=True)
    if not customer:
        flash(f"Customer {customer_id} not found.", "danger")
        return redirect(url_for("customers.list_customers"))
    orders = query("""
        SELECT s.order_id, s.order_date, s.shipment_status,
               COUNT(oi.product_id) AS item_count,
               COALESCE(SUM(oi.ordered_quantity * p.unit_price * (1 - oi.discount_rate/100)), 0) AS total
        FROM Sales_Orders s
        LEFT JOIN Order_Items oi ON oi.order_id = s.order_id
        LEFT JOIN Products p ON p.product_id = oi.product_id
        WHERE s.customer_id = %s
        GROUP BY s.order_id ORDER BY s.order_date DESC""", (customer_id,))
    return render_template("customers/detail.html", customer=customer, orders=orders)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        data, errors = _validate(request.form, is_new=True)
        if not errors:
            try:
                execute("""INSERT INTO Customers (customer_id, company_name, address, phone_number)
                           VALUES (%s, %s, %s, %s)""",
                        (data["customer_id"], data["company_name"], data["address"], data["phone_number"]))
                log_activity("CREATE", "Customer", data["customer_id"], data["company_name"])
                flash(f"Customer '{data['company_name']}' was created.", "success")
                return redirect(url_for("customers.list_customers"))
            except MySQLError as e:
                errors.append(f"Database error: {e.msg}")
        for err in errors:
            flash(err, "danger")
        return render_template("customers/form.html", customer=request.form, is_new=True), 400
    next_id = query("SELECT COALESCE(MAX(customer_id), 0) + 1 AS n FROM Customers", one=True)["n"]
    return render_template("customers/form.html", customer={"customer_id": next_id}, is_new=True)


@bp.route("/<int:customer_id>/edit", methods=["GET", "POST"])
def edit(customer_id):
    customer = query("SELECT * FROM Customers WHERE customer_id=%s", (customer_id,), one=True)
    if not customer:
        flash(f"Customer {customer_id} not found.", "danger")
        return redirect(url_for("customers.list_customers"))
    if request.method == "POST":
        data, errors = _validate(request.form, is_new=False, current_id=customer_id)
        if not errors:
            try:
                execute("""UPDATE Customers SET company_name=%s, address=%s, phone_number=%s
                           WHERE customer_id=%s""",
                        (data["company_name"], data["address"], data["phone_number"], customer_id))
                log_activity("UPDATE", "Customer", customer_id, data["company_name"])
                flash(f"Customer '{data['company_name']}' was updated.", "success")
                return redirect(url_for("customers.list_customers"))
            except MySQLError as e:
                errors.append(f"Database error: {e.msg}")
        for err in errors:
            flash(err, "danger")
        form = dict(request.form)
        form["customer_id"] = customer_id
        return render_template("customers/form.html", customer=form, is_new=False), 400
    return render_template("customers/form.html", customer=customer, is_new=False)


@bp.route("/<int:customer_id>/delete", methods=["POST"])
def delete(customer_id):
    try:
        if execute("DELETE FROM Customers WHERE customer_id=%s", (customer_id,)):
            log_activity("DELETE", "Customer", customer_id)
            flash(f"Customer {customer_id} was deleted.", "success")
        else:
            flash(f"Customer {customer_id} not found.", "warning")
    except MySQLError as e:
        if e.errno == 1451:  # FK RESTRICT: customer still has sales orders
            flash("This customer has sales orders, so it cannot be deleted "
                  "(Sales_Orders.customer_id is ON DELETE RESTRICT).", "danger")
        else:
            flash(f"Could not delete: {e.msg}", "danger")
    return redirect(url_for("customers.list_customers"))

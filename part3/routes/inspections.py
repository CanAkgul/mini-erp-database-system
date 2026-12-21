"""Quality Inspections page (MongoDB) - CRUD on the `quality_inspections` collection.

Each inspection document references a MySQL work order (work_order_id) and embeds a
variable-length list of defects and free-form tags, which is why a document store fits it.
Implemented by: Hayrettin Can Akgul & Mahir Inan (NoSQL component)
"""
import re
from datetime import datetime

from bson import ObjectId, json_util
from bson.errors import InvalidId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymongo.errors import PyMongoError

from db import log_activity, mongo_db, query
from routes.validators import required_text, to_int

bp = Blueprint("inspections", __name__, url_prefix="/inspections")

RESULTS = ["Pass", "Conditional", "Fail"]
DEFECT_TYPES = ["Scratch", "Dent", "Weld Crack", "Paint Bubble", "Misalignment",
                "Missing Part", "Wrong Dimension", "Loose Screw", "Color Mismatch", "Other"]
SEVERITIES = ["Low", "Medium", "High"]


def collection():
    return mongo_db().quality_inspections


def _oid(inspection_id):
    try:
        return ObjectId(inspection_id)
    except (InvalidId, TypeError):
        return None


def _validate(form):
    """Validate the form and build the MongoDB document."""
    errors = []
    work_order_id = to_int(form.get("work_order_id"), "Work order", errors, 1)
    wo = None
    if work_order_id:
        # cross-database check: the work order must exist in MySQL
        wo = query("""SELECT w.work_order_id, p.name AS product_name, l.name AS line_name
                      FROM Work_Orders w JOIN Products p ON p.product_id=w.product_id
                      JOIN Production_Lines l ON l.line_id=w.line_id
                      WHERE w.work_order_id=%s""", (work_order_id,), one=True)
        if not wo:
            errors.append(f"Work order #{work_order_id} does not exist in MySQL.")

    inspector = required_text(form.get("inspector"), "Inspector", errors, 2, 100)
    inspected_at = None
    try:
        inspected_at = datetime.strptime(form.get("inspected_at", ""), "%Y-%m-%dT%H:%M")
        if inspected_at > datetime.now():
            errors.append("Inspection time cannot be in the future.")
    except ValueError:
        errors.append("Inspection date/time must be valid.")

    sample_size = to_int(form.get("sample_size"), "Sample size", errors, 1, 10000)
    passed_units = to_int(form.get("passed_units"), "Passed units", errors, 0, 10000)
    if sample_size is not None and passed_units is not None and passed_units > sample_size:
        errors.append("Passed units cannot be greater than the sample size.")

    result = form.get("result", "")
    if result not in RESULTS:
        errors.append("Result must be Pass, Conditional or Fail.")

    defects = []
    types = form.getlist("defect_type")
    counts = form.getlist("defect_count")
    sevs = form.getlist("defect_severity")
    for i, (d_type, d_count, d_sev) in enumerate(zip(types, counts, sevs), start=1):
        if not d_type and not d_count:
            continue  # empty row
        if d_type not in DEFECT_TYPES:
            errors.append(f"Defect row {i}: choose a valid defect type.")
        if d_sev not in SEVERITIES:
            errors.append(f"Defect row {i}: choose a valid severity.")
        cnt = to_int(d_count, f"Defect row {i} count", errors, 1, 10000)
        defects.append({"type": d_type, "count": cnt, "severity": d_sev})
    if result == "Pass" and any(d["severity"] == "High" for d in defects):
        errors.append("An inspection with a High severity defect cannot have result 'Pass'.")

    tags = sorted({t.strip().lower() for t in form.get("tags", "").split(",") if t.strip()})
    notes = (form.get("notes") or "").strip()
    if len(notes) > 1000:
        errors.append("Notes must be at most 1000 characters.")

    doc = {
        "work_order_id": work_order_id,
        "product_name": wo["product_name"] if wo else None,
        "line_name": wo["line_name"] if wo else None,
        "inspector": inspector,
        "inspected_at": inspected_at,
        "sample_size": sample_size,
        "passed_units": passed_units,
        "pass_rate": round(passed_units / sample_size * 100, 1) if sample_size and passed_units is not None else None,
        "result": result,
        "defects": defects,
        "rework_required": form.get("rework_required") == "on",
        "tags": tags,
        "notes": notes,
    }
    return doc, errors


def _form_values(doc):
    """Convert a stored document into values for the HTML form."""
    values = dict(doc)
    values["_id"] = str(doc.get("_id", ""))
    if isinstance(doc.get("inspected_at"), datetime):
        values["inspected_at"] = doc["inspected_at"].strftime("%Y-%m-%dT%H:%M")
    values["tags"] = ", ".join(doc.get("tags", []))
    return values


def _render_form(values, is_new, status=200):
    work_orders = query("""SELECT w.work_order_id, p.name AS product_name FROM Work_Orders w
                           JOIN Products p ON p.product_id=w.product_id ORDER BY w.work_order_id DESC""")
    return render_template("inspections/form.html", insp=values, is_new=is_new, results=RESULTS,
                           defect_types=DEFECT_TYPES, severities=SEVERITIES,
                           work_orders=work_orders), status


@bp.route("/")
def list_inspections():
    q = request.args.get("q", "").strip()
    result = request.args.get("result", "")
    defect_type = request.args.get("defect_type", "")
    work_order_id = request.args.get("work_order_id", "").strip()
    rework = request.args.get("rework", "")

    mongo_filter = {}
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        mongo_filter["$or"] = [{"inspector": rx}, {"notes": rx}, {"tags": rx}, {"product_name": rx}]
    if result:
        mongo_filter["result"] = result
    if defect_type:
        mongo_filter["defects.type"] = defect_type          # query inside the embedded array
    if work_order_id.isdigit():
        mongo_filter["work_order_id"] = int(work_order_id)
    if rework in ("yes", "no"):
        mongo_filter["rework_required"] = rework == "yes"

    try:
        docs = list(collection().find(mongo_filter).sort("inspected_at", -1))
    except PyMongoError as e:
        flash(f"MongoDB error: {e}", "danger")
        docs = []
    return render_template("inspections/list.html", inspections=docs, results=RESULTS,
                           defect_types=DEFECT_TYPES, mongo_filter=mongo_filter,
                           filters=dict(q=q, result=result, defect_type=defect_type,
                                        work_order_id=work_order_id, rework=rework))


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        doc, errors = _validate(request.form)
        if not errors:
            try:
                doc["created_at"] = doc["updated_at"] = datetime.now()
                new_id = collection().insert_one(doc).inserted_id
                log_activity("CREATE", "Inspection", new_id, f"WO #{doc['work_order_id']} - {doc['result']}")
                flash(f"Inspection for work order #{doc['work_order_id']} was saved to MongoDB (_id {new_id}).",
                      "success")
                return redirect(url_for("inspections.list_inspections"))
            except PyMongoError as e:
                errors.append(f"MongoDB error: {e}")
        for err in errors:
            flash(err, "danger")
        values = request.form.to_dict()
        values["defects"] = [{"type": t, "count": c, "severity": s} for t, c, s in
                             zip(request.form.getlist("defect_type"), request.form.getlist("defect_count"),
                                 request.form.getlist("defect_severity"))]
        values["rework_required"] = request.form.get("rework_required") == "on"
        return _render_form(values, True, 400)
    return _render_form({"inspected_at": datetime.now().strftime("%Y-%m-%dT%H:%M"),
                         "work_order_id": request.args.get("work_order_id", ""),
                         "result": "Pass", "defects": []}, True)


@bp.route("/<inspection_id>")
def detail(inspection_id):
    doc = collection().find_one({"_id": _oid(inspection_id)}) if _oid(inspection_id) else None
    if not doc:
        flash("Inspection not found.", "danger")
        return redirect(url_for("inspections.list_inspections"))
    doc_json = json_util.dumps(doc, indent=2, json_options=json_util.RELAXED_JSON_OPTIONS, ensure_ascii=False)
    return render_template("inspections/detail.html", insp=doc, doc_json=doc_json)


@bp.route("/<inspection_id>/edit", methods=["GET", "POST"])
def edit(inspection_id):
    oid = _oid(inspection_id)
    doc = collection().find_one({"_id": oid}) if oid else None
    if not doc:
        flash("Inspection not found.", "danger")
        return redirect(url_for("inspections.list_inspections"))
    if request.method == "POST":
        new_doc, errors = _validate(request.form)
        if not errors:
            try:
                new_doc["updated_at"] = datetime.now()
                collection().update_one({"_id": oid}, {"$set": new_doc})
                log_activity("UPDATE", "Inspection", oid, f"WO #{new_doc['work_order_id']} - {new_doc['result']}")
                flash("Inspection was updated in MongoDB.", "success")
                return redirect(url_for("inspections.list_inspections"))
            except PyMongoError as e:
                errors.append(f"MongoDB error: {e}")
        for err in errors:
            flash(err, "danger")
        values = request.form.to_dict()
        values["_id"] = inspection_id
        values["defects"] = [{"type": t, "count": c, "severity": s} for t, c, s in
                             zip(request.form.getlist("defect_type"), request.form.getlist("defect_count"),
                                 request.form.getlist("defect_severity"))]
        values["rework_required"] = request.form.get("rework_required") == "on"
        return _render_form(values, False, 400)
    return _render_form(_form_values(doc), False)


@bp.route("/<inspection_id>/delete", methods=["POST"])
def delete(inspection_id):
    oid = _oid(inspection_id)
    try:
        res = collection().delete_one({"_id": oid}) if oid else None
        if res and res.deleted_count:
            log_activity("DELETE", "Inspection", oid)
            flash("Inspection was deleted from MongoDB.", "success")
        else:
            flash("Inspection not found.", "warning")
    except PyMongoError as e:
        flash(f"MongoDB error: {e}", "danger")
    return redirect(url_for("inspections.list_inspections"))

"""MongoDB initialization script for the Mini-ERP NoSQL component.

Creates the `quality_inspections` collection (with a $jsonSchema validator and indexes),
the `activity_logs` collection, and inserts sample documents.

Usage (from the project folder):
    python database/seed_mongo.py          # initialize only if not initialized
    python database/seed_mongo.py --reset  # explicitly reset both collections
The app seeds only when the inspection collection is first created.
"""
import argparse
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from pymongo import ASCENDING, DESCENDING  # noqa: E402
from pymongo.errors import CollectionInvalid, OperationFailure  # noqa: E402

INSPECTION_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["work_order_id", "inspector", "inspected_at", "sample_size",
                     "passed_units", "result", "defects"],
        "properties": {
            "work_order_id": {"bsonType": "int", "minimum": 1},
            "product_name": {"bsonType": ["string", "null"]},
            "line_name": {"bsonType": ["string", "null"]},
            "inspector": {"bsonType": "string", "minLength": 2},
            "inspected_at": {"bsonType": "date"},
            "sample_size": {"bsonType": "int", "minimum": 1},
            "passed_units": {"bsonType": "int", "minimum": 0},
            "pass_rate": {"bsonType": ["double", "int"]},
            "result": {"enum": ["Pass", "Conditional", "Fail"]},
            "defects": {
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["type", "count", "severity"],
                    "properties": {
                        "type": {"bsonType": "string"},
                        "count": {"bsonType": "int", "minimum": 1},
                        "severity": {"enum": ["Low", "Medium", "High"]},
                    },
                },
            },
            "rework_required": {"bsonType": "bool"},
            "tags": {"bsonType": "array", "items": {"bsonType": "string"}},
            "notes": {"bsonType": "string"},
        },
    }
}

# (work_order_id, product, line, inspector, days_ago, hour, sample, passed, result, defects, rework, tags, notes)
_RAW = [
    (1001, "Steel Office Chair", "Line A - Metal Works", "Deniz Koc", 40, 11, 50, 48, "Pass",
     [("Scratch", 2, "Low")], False, ["final", "chairs"], "Minor scratches on 2 armrests, polished on site."),
    (1001, "Steel Office Chair", "Line A - Metal Works", "Selin Yildiz", 40, 16, 30, 26, "Conditional",
     [("Loose Screw", 3, "Medium"), ("Scratch", 1, "Low")], True, ["in-process", "chairs"],
     "Screw torque on base too low after foam shortage stop."),
    (1002, "Oak Dining Table", "Line B - Woodshop", "Deniz Koc", 39, 14, 20, 20, "Pass",
     [], False, ["final", "wood"], "All tables within tolerance."),
    (1003, "Aluminium Bike Frame", "Line A - Metal Works", "Selin Yildiz", 37, 10, 40, 31, "Fail",
     [("Weld Crack", 6, "High"), ("Wrong Dimension", 3, "Medium")], True, ["welding", "critical"],
     "Weld cracks on head tube. Batch quarantined, welder re-calibration requested."),
    (1004, "Kids Scooter", "Line C - Assembly", "Deniz Koc", 32, 15, 60, 57, "Pass",
     [("Missing Part", 1, "Medium"), ("Scratch", 2, "Low")], False, ["final"],
     "One scooter missing brake cap, fixed before packing."),
    (1006, "Industrial Shelf Unit", "Line A - Metal Works", "Selin Yildiz", 22, 9, 40, 34, "Conditional",
     [("Dent", 4, "Medium"), ("Misalignment", 2, "Low")], True, ["in-process", "after-power-outage"],
     "Dents caused by press restart after power outage."),
    (1007, "Tool Cabinet", "Line D - Painting", "Selin Yildiz", 18, 12, 35, 27, "Fail",
     [("Color Mismatch", 5, "High"), ("Paint Bubble", 3, "Medium")], True, ["painting", "critical"],
     "Wrong RAL shade after line purge. Repaint required."),
    (1007, "Tool Cabinet", "Line D - Painting", "Deniz Koc", 17, 10, 35, 33, "Pass",
     [("Paint Bubble", 2, "Low")], False, ["painting", "re-inspection"],
     "Re-inspection after repaint: acceptable."),
    (1008, "Oak Dining Table", "Line B - Woodshop", "Deniz Koc", 10, 13, 15, 14, "Pass",
     [("Scratch", 1, "Low")], False, ["in-process", "wood"], "Surface finish good."),
    (1006, "Industrial Shelf Unit", "Line A - Metal Works", "Deniz Koc", 6, 15, 50, 47, "Pass",
     [("Loose Screw", 3, "Low")], False, ["final"], "Screws re-tightened at packing station."),
]


def sample_inspections(now=None):
    now = now or datetime(2026, 12, 12)  # match the supplied SQL/JSON sample timeline
    docs = []
    for (wo, product, line, inspector, days, hour, sample, passed, result, defects, rework,
         tags, notes) in _RAW:
        ts = (now - timedelta(days=days)).replace(hour=hour, minute=0)
        docs.append({
            "work_order_id": wo,
            "product_name": product,
            "line_name": line,
            "inspector": inspector,
            "inspected_at": ts,
            "sample_size": sample,
            "passed_units": passed,
            "pass_rate": round(passed / sample * 100, 1),
            "result": result,
            "defects": [{"type": t, "count": c, "severity": s} for t, c, s in defects],
            "rework_required": rework,
            "tags": tags,
            "notes": notes,
            "created_at": ts,
            "updated_at": ts,
        })
    return docs


def seed(db, reset=False):
    """Create collections/indexes and insert sample data. Returns number of inspections inserted."""
    if reset:
        db.quality_inspections.drop()
        db.activity_logs.drop()
    created = False
    if "quality_inspections" not in db.list_collection_names():
        try:
            db.create_collection("quality_inspections", validator=INSPECTION_SCHEMA)
            created = True
        except CollectionInvalid:
            pass  # another initializer already created the collection
        except OperationFailure as exc:
            if exc.code != 48:  # NamespaceExists
                raise
    col = db.quality_inspections
    col.create_index([("work_order_id", ASCENDING)])
    col.create_index([("inspected_at", DESCENDING)])
    col.create_index([("defects.type", ASCENDING)])
    db.activity_logs.create_index([("timestamp", DESCENDING)])

    # An existing but empty collection is deliberate user data, not first run.
    if not created:
        return 0
    docs = sample_inspections()
    col.insert_many(docs)
    db.activity_logs.insert_many([{
        "action": "CREATE", "entity": "Inspection", "entity_id": str(d["_id"]),
        "details": f"WO #{d['work_order_id']} - {d['result']} (sample data)", "timestamp": d["created_at"],
    } for d in docs])
    return len(docs)


if __name__ == "__main__":
    from db import MONGO_DB_NAME, mongo_db

    parser = argparse.ArgumentParser(description="Initialize the Mini-ERP sample collections.")
    parser.add_argument("--reset", action="store_true", help="Drop both collections and recreate sample data.")
    args = parser.parse_args()
    n = seed(mongo_db(), reset=args.reset)
    print(f"MongoDB database '{MONGO_DB_NAME}' initialised: {n} inspections inserted.")

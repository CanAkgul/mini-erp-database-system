# Mini-ERP – CS306 Project Part 1 (MongoDB Database Application)

**Group 41** · Hayrettin Can Akgül (34091) · Mahir İnan (34096)

A web application for our *Enterprise Production Planning, Inventory Control and Order
Fulfillment (Mini-ERP)* database. One Flask backend serves a single web interface that
works on **two databases**:

| Database | Name | Used by |
|---|---|---|
| MySQL (relational) | `mini_erp_db` | Work Orders page, Customers page, Dashboard |
| MongoDB (NoSQL) | `mini_erp_nosql` | Quality Inspections page, activity log on the Dashboard |

---

## 1. Database design

### 1.1 Relational part (MySQL)
The 13 tables from Phase 2 (`Products`, `Raw_Materials`, `Suppliers`, `Production_Lines`,
`Employees`, `Line_Managers`, `BOM`, `Supply_Agreements`, `Work_Orders`, `Stoppage_Logs`,
`Customers`, `Sales_Orders`, `Order_Items`) are unchanged. `database/mysql_init.sql` creates
them and fills every table with sample data (8 products, 4 lines, 12 employees, 14 work
orders, 8 stoppage logs, 8 customers, 8 sales orders, ...).

### 1.2 NoSQL component (MongoDB)
Quality-control inspections are a good fit for a document store: every inspection has a
**different number of defects**, free-form **tags** and **notes**, and the structure may
grow later (photos, measurements...). Storing this in MySQL would need extra tables and
joins; in MongoDB one inspection is one self-contained document.

**Collection `quality_inspections`** (with a `$jsonSchema` validator and indexes on
`work_order_id`, `inspected_at`, `defects.type`):

```json
{
  "_id":            ObjectId("..."),
  "work_order_id":  1007,                      // int  – references MySQL Work_Orders
  "product_name":   "Tool Cabinet",            // string – snapshot from MySQL
  "line_name":      "Line D - Painting",       // string – snapshot from MySQL
  "inspector":      "Selin Yildiz",            // string
  "inspected_at":   ISODate("2026-11-24T12:00:00Z"), // date
  "sample_size":    35,                        // int
  "passed_units":   27,                        // int
  "pass_rate":      77.1,                      // double (computed)
  "result":         "Fail",                    // enum: Pass | Conditional | Fail
  "defects": [                                 // embedded array of sub-documents
    { "type": "Color Mismatch", "count": 5, "severity": "High" },
    { "type": "Paint Bubble",   "count": 3, "severity": "Medium" }
  ],
  "rework_required": true,                     // bool
  "tags":  ["painting", "critical"],           // array of strings
  "notes": "Wrong RAL shade after line purge.",// string
  "created_at": ISODate("..."), "updated_at": ISODate("...")
}
```

**Collection `activity_logs`**: every create/update/delete made through the web app
(on MySQL or MongoDB) writes a log document:
`{ action: "UPDATE", entity: "Work Order", entity_id: "1006", details: "...", timestamp: ISODate(...) }`.
The latest entries are shown on the Dashboard.

---

## 2. Implementation

* **Backend:** Python 3, Flask (one blueprint per page)
* **MySQL driver:** `mysql-connector-python` (parameterised queries only)
* **MongoDB driver:** `pymongo`
* **Frontend:** Jinja2 templates, Bootstrap 5.3 + Bootstrap Icons (bundled in `static/vendor`,
  so the UI works offline), custom theme in `static/style.css`, `static/app.js`.

How it connects:

* `db.py` reads the connection settings from environment variables / `.env`
  (`MYSQL_*`, `MONGO_URI`, `MONGO_DB`) and offers `query()` / `execute()` helpers for MySQL
  and `mongo_db()` for MongoDB.
* The **Quality Inspections** page uses both databases: the work-order dropdown is filled
  from MySQL, and before saving an inspection the backend checks in MySQL that the work
  order exists, then stores the document in MongoDB.
* On start-up `app.py` creates the MongoDB collections, validator and indexes and inserts
  the sample data only when the collection is first created (`database/seed_mongo.py`).

Validation and messages:

* Client side: HTML5 constraints + Bootstrap validation styles (`app.js`) – the form is not
  submitted while a field is invalid.
* Server side: every form is validated again in Python (types, ranges, allowed values,
  unique name/phone, existing foreign keys, *passed units ≤ sample size*, *a High severity
  defect cannot be "Pass"*, *inspection time not in the future*...). Errors are shown as red
  alerts and the form keeps the entered values; successes are shown as green alerts.
* Database errors are caught and shown, e.g. deleting a customer that still has sales orders
  is refused by MySQL (`ON DELETE RESTRICT`) and the UI explains why.
* Cross-database deletion protection: a work order cannot be deleted while any MongoDB
  quality inspection references it. Deletion is also refused when MongoDB is unavailable.
  The backend checks MongoDB before executing the SQL DELETE. This is a simple
  application-level check for the demo; it is not a distributed transaction and does
  not guarantee consistency during simultaneous cross-database writes.
  Previous product and line names in inspections are historical snapshots.
* Every delete asks for confirmation in a modal dialog.

```
Group_41/
├── app.py                 # Flask app, dashboard, first-run seeding
├── db.py                  # MySQL + MongoDB connection helpers
├── routes/
│   ├── work_orders.py     # Work Orders CRUD (MySQL)
│   ├── customers.py       # Customers CRUD (MySQL)
│   ├── inspections.py     # Quality Inspections CRUD (MongoDB)
│   └── validators.py
├── templates/             # Jinja2 pages
├── static/                # CSS, JS, Bootstrap
├── database/
│   ├── mysql_init.sql     # MySQL schema + sample data
│   ├── seed_mongo.py      # MongoDB collections, validator, indexes + sample data
│   └── mongo_export/quality_inspections.json   # mongoexport of the sample data
├── requirements.txt
└── .env.example
```

---

## 3. Setup instructions

Requirements: Python 3.10+, MySQL 8 (running), MongoDB 6+ (local or Atlas).

```bash
# 1) install Python packages
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2) configure connections
cp .env.example .env              # Windows: copy .env.example .env
#    then edit .env: MYSQL_USER / MYSQL_PASSWORD, MONGO_URI

# 3) create + fill the MySQL database (drops and recreates mini_erp_db)
mysql -u root -p < database/mysql_init.sql
#    (or open the file in MySQL Workbench and run it)

# 4) create + fill MongoDB (optional – app.py also does this on first initialization)
python database/seed_mongo.py     # initializes collections only if not already initialized

# 5) run
python app.py
#    open http://127.0.0.1:5000
```

No records have to be inserted by hand. **Warning:** step 3 drops and recreates the MySQL database. To deliberately reset both
databases to the sample state, execute step 3 and then run
`python database/seed_mongo.py --reset`. Both operations replace existing data.
The normal startup and seed command never repopulate an existing empty inspection collection. The MongoDB data can also be imported in MongoDB Compass from
`database/mongo_export/quality_inspections.json`.

---

## 4. Pages and CRUD operations

| Page | DB | Create | Read (search / filter) | Update | Delete |
|---|---|---|---|---|---|
| Work Orders | MySQL `Work_Orders` | New work order form (product & line dropdowns from MySQL) | Search by order # / product, filter by status, line, date range; shows stoppage count | Edit form | Confirm modal; blocked while referenced by MongoDB inspections; otherwise stoppage logs are removed by `ON DELETE CASCADE` |
| Customers | MySQL `Customers` | New customer form | Search company / address / phone, filter with/without orders, sort; detail page with sales orders and totals | Edit form | Confirm modal; refused with a message if the customer has sales orders |
| Quality Inspections | MongoDB `quality_inspections` | Form with dynamic defect rows (embedded array) | Search inspector / product / notes / tags, filter by result, defect type (`defects.type`), work order, rework; raw document view | Edit form (`$set`) | Confirm modal (`delete_one`) |

Dashboard: record counts from both databases, upcoming work orders (MySQL) and the latest
activity log entries (MongoDB).

---

## 5. Individual contributions

| Member | Pages / functionality |
|---|---|
| **Hayrettin Can Akgül** | Work Orders page (MySQL CRUD, search & filters), Dashboard, MySQL sample data |
| **Mahir İnan** | Customers page (MySQL CRUD, search/sort, customer detail with sales orders, FK-restrict error handling) |
| **Both** | Quality Inspections page and MongoDB design (collections, validator, seed script), common layout/theme |

---

## 6. AI usage
AI tools (Claude) were used to help generate the UI theme, Flask boilerplate and sample
data. The project was adapted to the Phase 2 schema. ChatGPT was additionally used to review the ZIP,
implement the cross-database deletion guard and initialization fix, and prepare the integration
test evidence. Claude was used to re-run the required checks on the final version (Section 7).

---

## 7. Testing and verification

The screenshots were captured on **20 December 2026** against actual local
**MySQL 8.4.13** and **MongoDB 7.0.14** servers using the browser interface
and direct Python database queries. They were taken on a development revision
that also contained automated test code and in-process locking, which were removed
before submission; the CRUD routes and queries shown in the screenshots are unchanged.

**Re-check of the submitted version (20 December 2026).** The six required MongoDB
operations were run again on exactly this version through the Flask application's HTTP
routes (Flask test client, not a browser), against MongoDB 7.0 and MariaDB 10.11
(MySQL-compatible) with freshly loaded sample data. All 6 passed:

| Test | What was checked | Result |
|---|---|---|
| Retrieve | Inspections page lists the 10 sample documents; `count_documents({})` = 10 | Pass |
| Insert | Form POST stores a new document; `pass_rate` = 90.0 | Pass |
| Search and filter | Search + `result` + `defects.type` filter returns exactly 1 row | Pass |
| Update | `passed_units` 18 → 19, `pass_rate` 95.0, same `_id` | Pass |
| Invalid input | 21 passed units for sample size 20 → HTTP 400 and error message; stored value unchanged | Pass |
| Delete | `delete_one`; a new query for that `_id` returns 0 documents | Pass |
The test run used a disposable sample database; temporary test records were removed.

### Required MongoDB test cases

| Test | Result / short explanation | Web interface evidence | Direct MongoDB query evidence |
|---|---|---|---|
| Retrieve records | The 10 sample inspection documents were displayed. | [List](evidence/07-mongo-retrieve.png) | [Document count](evidence/db-retrieve.png) |
| Insert | A new inspection for temporary work order #1015 was submitted through the form; 18/20 passed, giving 90.0%. | [Insert success](evidence/08-mongo-insert.png) | [Stored document](evidence/db-insert.png) |
| Search and filter | Search by test inspector, Conditional result and embedded Scratch defect returned exactly one matching record. | [Filtered list](evidence/09-mongo-search-filter.png) | [Matching document](evidence/db-search-and-filter.png) |
| Update | Passed units changed to 19/20 (95.0%) and the stored document retained the same ObjectId. | [Updated inspection](evidence/10-mongo-update.png) | [Updated document](evidence/db-update.png) |
| Delete | A confirmation dialog was displayed, then the inspection was deleted. A fresh MongoDB query found zero documents with that ObjectId. | [Confirmation](evidence/13-mongo-delete-confirm.png), [Success](evidence/14-mongo-deleted.png) | [Count = 0](evidence/db-delete.png) |
| Invalid input | Entering 21 passed units for a sample size of 20 was rejected in the browser; a direct invalid POST was also rejected with HTTP 400. The saved values remained unchanged. | [Validation message](evidence/11-mongo-invalid.png) | [Unchanged values](evidence/db-invalid-input-rejected.png) |

The `db-*.png` images are screenshots of the real PyMongo query results rendered as
readable transcripts, **not** screenshots of MongoDB Compass. The original
machine-readable query results are in [mongodb-query-results.json](evidence/mongodb-query-results.json).
The application also exposes the stored MongoDB document in each inspection's detail view.

### Additional MySQL and integrity checks

- [Dashboard](evidence/01-dashboard.png): both database connections succeeded.
- [Customer creation and filtering](evidence/02-customer-create-read.png),
  [update](evidence/03-customer-update.png), [duplicate rejection](evidence/04-customer-invalid.png)
  and [foreign key RESTRICT](evidence/05-customer-restrict.png). Deletion was verified using a direct SQL query.
- [Work order creation and filtering](evidence/06-work-order-create.png); the edited quantity
  and status were independently checked in MySQL.
- [Cross-database restriction](evidence/12-cross-db-restrict.png): a work order linked
  to a MongoDB inspection could not be deleted. After removing that inspection,
  [deletion](evidence/15-work-order-delete.png) succeeded and a dependent stoppage
  record was removed by MySQL's ON DELETE CASCADE.
- [Initialization regression](evidence/db-empty-collection-remains-empty.png):
  an isolated temporary MongoDB database was initialized, all its inspections were
  deleted, and a second call to the startup seed function inserted zero documents.
  The temporary database was dropped after the test.

### Reproduce the test evidence manually

After following Section 3, open the web application and MongoDB Compass.
On the Quality Inspections page, display existing records, create an inspection,
search/filter by its inspector and defect type, update it, attempt invalid input,
and delete it after confirming. Verify the stored values and the final absence of
the document in MongoDB Compass. Use a new temporary inspection so that the
original sample records are preserved.

For an instructor asking specifically for MongoDB Compass, open the configured
MongoDB database in Compass, select `quality_inspections`, repeat the six
required operations and filter by the new document's `_id` to observe each change.
The supplied direct-query evidence already demonstrates actual persistent MongoDB
storage without requiring Compass.

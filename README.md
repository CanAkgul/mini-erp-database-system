# Mini-ERP Database System

**CS 306 – Database Systems | Sabancı University | Group 41**

A relational database design for a small manufacturing company: production planning, inventory control and order fulfillment, implemented in **MySQL**, extended in Part 3 with a **MongoDB** component and a Flask web application that works on both databases.

## What the system models

| Area | Tables |
|---|---|
| Products and materials | `Products`, `Raw_Materials`, `BOM` |
| Purchasing | `Suppliers`, `Supply_Agreements` |
| Production | `Production_Lines`, `Employees`, `Line_Managers`, `Work_Orders`, `Stoppage_Logs` |
| Sales | `Customers`, `Sales_Orders`, `Order_Items` |

13 tables and 14 foreign keys in total.

### Relationships at a glance

- **Products ↔ Raw_Materials** (M:N) through `BOM`, which stores the quantity of each material a product needs.
- **Suppliers ↔ Raw_Materials** (M:N) through `Supply_Agreements`, with unit cost and lead time.
- **Sales_Orders ↔ Products** (M:N) through `Order_Items`, with ordered quantity and discount rate.
- **Customers → Sales_Orders** (1:N).
- **Production_Lines → Employees** (1:N), and a recursive `supervisor_id` makes `Employees` a supervision hierarchy.
- **Production_Lines ↔ Employees** (1:1) through `Line_Managers`: each line has one manager, and a person manages at most one line.
- **Work_Orders** connect a product to a production line.
- **Stoppage_Logs** is a weak entity identified by `(work_order_id, log_number)`.

Delete and update rules are chosen per relationship: `CASCADE` for dependent rows (for example a work order's stoppage logs), `RESTRICT` where deleting would lose business history (for example a product that has work orders), and `SET NULL` for an employee's supervisor.

## Repository contents

| Path | Description |
|---|---|
| `schema.sql` | Phase 2: database creation script (schema only) |
| `part3/` | Part 3: Flask web application on MySQL + MongoDB (see [`part3/README.md`](part3/README.md)) |
| `part3/database/mysql_init.sql` | Part 3: full MySQL script, the 13 tables plus sample data for every table |
| `part3/database/seed_mongo.py` | Part 3: creates and fills the MongoDB collections (`quality_inspections`, `activity_logs`) |
| `part3/evidence/` | Part 3: screenshots and query results used as test evidence |
| `docs/CS306_Phase2_Report_Group41.docx` | Phase 2 report |
| `docs/CS306_Phase2_Project_Description.pdf` | Phase 2 project description |
| `docs/CS306_Part3_NoSQL_Project_Description.pdf` | Part 3 (NoSQL / MongoDB) project description |

## Part 3: MongoDB web application

One Flask backend serves a single web interface on two databases:

| Database | Name | Used by |
|---|---|---|
| MySQL (relational) | `mini_erp_db` | Work Orders page, Customers page, Dashboard |
| MongoDB (NoSQL) | `mini_erp_nosql` | Quality Inspections page, activity log on the Dashboard |

Quality inspections live in MongoDB because each one has a different number of embedded defects, free-form tags and notes. Each inspection references a MySQL work order by `work_order_id`, and a work order cannot be deleted while inspections still point to it. Every page supports create, read (search and filter), update and delete.

## How to run

**Phase 2 schema only.** Requires MySQL 8.0 or newer.

```bash
mysql -u <user> -p < schema.sql
```

This creates the `mini_erp_db` database and all 13 tables. In MySQL Workbench, open the file and run it with the lightning-bolt button.

**Part 3 web application.** Requires Python 3.10+, MySQL 8 and MongoDB 6+.

```bash
cd part3
pip install -r requirements.txt
cp .env.example .env                 # then put your own MySQL password and MongoDB URI in .env
mysql -u root -p < database/mysql_init.sql
python database/seed_mongo.py
python app.py                        # open http://127.0.0.1:5000
```

`.env` is ignored by git, so local passwords stay out of the repository. Full details are in [`part3/README.md`](part3/README.md).

## Status

- [x] Phase 2: relational schema with keys and constraints
- [x] Part 3: sample data for all 13 tables (`part3/database/mysql_init.sql`)
- [x] Part 3: MongoDB collections and a Flask web app with CRUD on both databases

## Authors

Group 41, CS 306, Sabancı University.

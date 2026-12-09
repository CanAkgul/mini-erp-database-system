# Mini-ERP Database System

**CS 306 – Database Systems | Sabancı University | Group 41**

A relational database design for a small manufacturing company: production planning, inventory control and order fulfillment, implemented in **MySQL**.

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

| File | Description |
|---|---|
| `schema.sql` | Database creation script (schema only) |
| `docs/CS306_Phase2_Report_Group41.docx` | Phase 2 report |
| `docs/CS306_Phase2_Project_Description.pdf` | Phase 2 project description |

## How to run

Requires MySQL 8.0 or newer.

```bash
mysql -u <user> -p < schema.sql
```

This creates the `mini_erp_db` database and all 13 tables. In MySQL Workbench, open the file and run it with the lightning-bolt button.

## Status

- [x] Phase 2: relational schema with keys and constraints
- [ ] Sample data (`INSERT` statements)
- [ ] Queries, views and triggers

## Authors

Group 41, CS 306, Sabancı University.

CREATE DATABASE IF NOT EXISTS mini_erp_db;
USE mini_erp_db;

-- 1. Products Entity Table
CREATE TABLE Products (
    product_id INT,
    name VARCHAR(150) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    PRIMARY KEY (product_id)
);

-- 2. Raw Materials Entity Table
CREATE TABLE Raw_Materials (
    material_id INT,
    name VARCHAR(150) NOT NULL UNIQUE,
    measurement_unit VARCHAR(50) NOT NULL,
    current_stock_level DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    PRIMARY KEY (material_id)
);

-- 3. Suppliers Entity Table
CREATE TABLE Suppliers (
    supplier_id INT,
    company_name VARCHAR(150) NOT NULL UNIQUE,
    city VARCHAR(100) NOT NULL,
    phone_number VARCHAR(30) NOT NULL UNIQUE,
    PRIMARY KEY (supplier_id)
);

-- 4. Production Lines Entity Table
CREATE TABLE Production_Lines (
    line_id INT,
    name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(150) NOT NULL,
    daily_capacity INT NOT NULL,
    PRIMARY KEY (line_id)
);

-- 5. Employees Entity Table (Includes 1:N Works_In with Production_Lines and 1:N Recursive Supervises)
CREATE TABLE Employees (
    employee_id INT,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(100) NOT NULL,
    salary DECIMAL(10, 2) NOT NULL,
    line_id INT NOT NULL,
    supervisor_id INT,
    PRIMARY KEY (employee_id),
    FOREIGN KEY (line_id) REFERENCES Production_Lines(line_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (supervisor_id) REFERENCES Employees(employee_id)
        ON DELETE SET NULL ON UPDATE CASCADE
);

-- 6. Line_Managers Table (Represents 1:1 / Key-Constrained Manages Relationship between Employees and Production_Lines)
CREATE TABLE Line_Managers (
    line_id INT,
    manager_id INT NOT NULL UNIQUE,
    start_date DATE NOT NULL,
    PRIMARY KEY (line_id),
    FOREIGN KEY (line_id) REFERENCES Production_Lines(line_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (manager_id) REFERENCES Employees(employee_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 7. Bill of Materials (BOM) Table (M:N Relationship between Products and Raw_Materials)
CREATE TABLE BOM (
    product_id INT,
    material_id INT,
    required_quantity DECIMAL(10, 2) NOT NULL,
    PRIMARY KEY (product_id, material_id),
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (material_id) REFERENCES Raw_Materials(material_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 8. Supply Agreements Table (M:N Relationship between Suppliers and Raw_Materials)
CREATE TABLE Supply_Agreements (
    supplier_id INT,
    material_id INT,
    unit_cost DECIMAL(10, 2) NOT NULL,
    lead_time_days INT NOT NULL,
    PRIMARY KEY (supplier_id, material_id),
    FOREIGN KEY (supplier_id) REFERENCES Suppliers(supplier_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (material_id) REFERENCES Raw_Materials(material_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

-- 9. Work Orders Entity Table (Includes 1:N Produces with Products and 1:N Runs_On with Production_Lines)
CREATE TABLE Work_Orders (
    work_order_id INT,
    scheduled_date DATE NOT NULL,
    target_quantity INT NOT NULL,
    status VARCHAR(50) NOT NULL,
    product_id INT NOT NULL,
    line_id INT NOT NULL,
    PRIMARY KEY (work_order_id),
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (line_id) REFERENCES Production_Lines(line_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 10. Stoppage Logs Weak Entity Table (Identified by Work_Orders via Has_Stoppage)
CREATE TABLE Stoppage_Logs (
    work_order_id INT,
    log_number INT,
    stoppage_reason VARCHAR(255) NOT NULL,
    start_time DATETIME NOT NULL,
    duration_minutes INT NOT NULL,
    PRIMARY KEY (work_order_id, log_number),
    FOREIGN KEY (work_order_id) REFERENCES Work_Orders(work_order_id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

-- 11. Customers Entity Table
CREATE TABLE Customers (
    customer_id INT,
    company_name VARCHAR(150) NOT NULL UNIQUE,
    address VARCHAR(255) NOT NULL,
    phone_number VARCHAR(30) NOT NULL UNIQUE,
    PRIMARY KEY (customer_id)
);

-- 12. Sales Orders Entity Table (Includes 1:N Places Relationship with Customers)
CREATE TABLE Sales_Orders (
    order_id INT,
    order_date DATE NOT NULL,
    shipment_status VARCHAR(50) NOT NULL,
    customer_id INT NOT NULL,
    PRIMARY KEY (order_id),
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 13. Order Items Table (M:N Relationship between Sales_Orders and Products)
CREATE TABLE Order_Items (
    order_id INT,
    product_id INT,
    ordered_quantity INT NOT NULL,
    discount_rate DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    PRIMARY KEY (order_id, product_id),
    FOREIGN KEY (order_id) REFERENCES Sales_Orders(order_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

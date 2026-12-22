-- CS306 Group 41 - Mini-ERP
-- Creates and fills the entire project database (tables, constraints, sample data).
-- Open this file in MySQL Workbench and run all of it. It drops and recreates mini_erp_db.
DROP DATABASE IF EXISTS mini_erp_db;
CREATE DATABASE mini_erp_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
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


-- =====================================================================
-- SAMPLE DATA
-- =====================================================================

INSERT INTO Products (product_id, name, category, unit_price) VALUES
(1, 'Steel Office Chair', 'Furniture', 1450.00),
(2, 'Oak Dining Table', 'Furniture', 6200.00),
(3, 'Aluminium Bike Frame', 'Sports', 3800.00),
(4, 'Industrial Shelf Unit', 'Storage', 2100.00),
(5, 'Ergonomic Desk', 'Furniture', 4750.00),
(6, 'Tool Cabinet', 'Storage', 3350.00),
(7, 'Kids Scooter', 'Sports', 990.00),
(8, 'Metal Bed Frame', 'Furniture', 5100.00);

INSERT INTO Raw_Materials (material_id, name, measurement_unit, current_stock_level) VALUES
(1, 'Steel Sheet', 'kg', 5200.00),
(2, 'Oak Timber', 'm3', 85.50),
(3, 'Aluminium Tube', 'm', 1900.00),
(4, 'Polyurethane Foam', 'kg', 640.00),
(5, 'Screws M6', 'pcs', 48000.00),
(6, 'Powder Paint', 'kg', 410.00),
(7, 'Rubber Wheel', 'pcs', 1250.00),
(8, 'Fabric Upholstery', 'm2', 980.00);

INSERT INTO Suppliers (supplier_id, company_name, city, phone_number) VALUES
(1, 'Anadolu Celik A.S.', 'Kocaeli', '+90 262 555 1010'),
(2, 'Karadeniz Kereste Ltd.', 'Trabzon', '+90 462 555 2020'),
(3, 'Ege Aluminyum', 'Izmir', '+90 232 555 3030'),
(4, 'Marmara Kimya', 'Istanbul', '+90 216 555 4040'),
(5, 'Bursa Baglanti Elemanlari', 'Bursa', '+90 224 555 5050');

INSERT INTO Production_Lines (line_id, name, location, daily_capacity) VALUES
(1, 'Line A - Metal Works', 'Hall 1', 400),
(2, 'Line B - Woodshop', 'Hall 2', 150),
(3, 'Line C - Assembly', 'Hall 3', 600),
(4, 'Line D - Painting', 'Hall 1', 500);

-- Supervisors first (supervisor_id NULL), then their subordinates
INSERT INTO Employees (employee_id, full_name, role, salary, line_id, supervisor_id) VALUES
(1, 'Ahmet Yilmaz', 'Line Manager', 62000.00, 1, NULL),
(2, 'Elif Kaya', 'Line Manager', 61000.00, 2, NULL),
(3, 'Mehmet Demir', 'Line Manager', 60500.00, 3, NULL),
(4, 'Zeynep Sahin', 'Line Manager', 59000.00, 4, NULL),
(5, 'Burak Celik', 'Technician', 38000.00, 1, 1),
(6, 'Ayse Ozturk', 'Operator', 32000.00, 1, 1),
(7, 'Can Arslan', 'Operator', 31500.00, 2, 2),
(8, 'Deniz Koc', 'Quality Inspector', 40000.00, 3, 3),
(9, 'Emre Aydin', 'Operator', 31000.00, 3, 3),
(10, 'Selin Yildiz', 'Quality Inspector', 40500.00, 4, 4),
(11, 'Mert Polat', 'Technician', 37500.00, 4, 10),
(12, 'Gizem Aksoy', 'Operator', 30500.00, 2, 7);

INSERT INTO Line_Managers (line_id, manager_id, start_date) VALUES
(1, 1, '2021-03-01'),
(2, 2, '2022-01-15'),
(3, 3, '2020-09-01'),
(4, 4, '2023-06-12');

INSERT INTO BOM (product_id, material_id, required_quantity) VALUES
(1, 1, 6.50), (1, 4, 1.20), (1, 5, 24), (1, 8, 1.10), (1, 7, 5),
(2, 2, 0.12), (2, 5, 32),
(3, 3, 4.80), (3, 6, 0.40),
(4, 1, 18.00), (4, 5, 48), (4, 6, 0.90),
(5, 1, 9.00), (5, 2, 0.05), (5, 5, 36),
(6, 1, 22.00), (6, 6, 1.10), (6, 7, 4),
(7, 3, 1.60), (7, 7, 2),
(8, 1, 25.00), (8, 5, 40), (8, 6, 1.00);

INSERT INTO Supply_Agreements (supplier_id, material_id, unit_cost, lead_time_days) VALUES
(1, 1, 28.50, 7),
(2, 2, 9500.00, 14),
(3, 3, 61.00, 10),
(4, 4, 85.00, 5),
(4, 6, 140.00, 4),
(5, 5, 0.35, 3),
(5, 7, 42.00, 6),
(1, 3, 64.00, 12),
(4, 8, 120.00, 9);

INSERT INTO Work_Orders (work_order_id, scheduled_date, target_quantity, status, product_id, line_id) VALUES
(1001, '2026-11-02', 200, 'Completed', 1, 1),
(1002, '2026-11-03', 60, 'Completed', 2, 2),
(1003, '2026-11-05', 300, 'Completed', 3, 1),
(1004, '2026-11-10', 450, 'Completed', 7, 3),
(1005, '2026-11-14', 120, 'Cancelled', 5, 2),
(1006, '2026-11-20', 250, 'In Progress', 4, 1),
(1007, '2026-11-24', 380, 'In Progress', 6, 4),
(1008, '2026-12-01', 90, 'In Progress', 2, 2),
(1009, '2026-12-04', 500, 'Planned', 1, 3),
(1010, '2026-12-08', 350, 'Planned', 8, 1),
(1011, '2026-12-15', 140, 'Planned', 5, 2),
(1012, '2026-12-18', 420, 'Planned', 3, 4),
(1013, '2026-12-22', 300, 'Planned', 6, 3),
(1014, '2026-12-29', 550, 'Planned', 7, 3);

INSERT INTO Stoppage_Logs (work_order_id, log_number, stoppage_reason, start_time, duration_minutes) VALUES
(1001, 1, 'Welding robot calibration', '2026-11-02 10:15:00', 35),
(1001, 2, 'Material shortage - foam', '2026-11-02 14:40:00', 50),
(1003, 1, 'Tube cutter blade change', '2026-11-05 09:05:00', 20),
(1004, 1, 'Conveyor belt jam', '2026-11-10 11:30:00', 45),
(1006, 1, 'Power outage', '2026-11-20 13:00:00', 90),
(1007, 1, 'Paint booth filter replacement', '2026-11-24 08:20:00', 30),
(1007, 2, 'Color mismatch - line purge', '2026-11-24 15:10:00', 60),
(1008, 1, 'Planer maintenance', '2026-12-01 10:00:00', 25);

INSERT INTO Customers (customer_id, company_name, address, phone_number) VALUES
(1, 'Istanbul Ofis Mobilyalari', 'Maslak Mah. No:12, Sariyer, Istanbul', '+90 212 444 0101'),
(2, 'Ankara Spor Market', 'Kizilay Cad. No:45, Cankaya, Ankara', '+90 312 444 0202'),
(3, 'Izmir Ev Dekor', 'Alsancak Kordon No:8, Konak, Izmir', '+90 232 444 0303'),
(4, 'Antalya Otel Tedarik', 'Lara Yolu No:150, Muratpasa, Antalya', '+90 242 444 0404'),
(5, 'Bursa Depo Sistemleri', 'Nilufer OSB 3. Cad. No:7, Bursa', '+90 224 444 0505'),
(6, 'Eskisehir Okul Mobilya', 'Tepebasi Mah. No:21, Eskisehir', '+90 222 444 0606'),
(7, 'Konya Bisiklet Dunyasi', 'Selcuklu Cad. No:33, Konya', '+90 332 444 0707'),
(8, 'Adana Yapi Market', 'Seyhan Bulvari No:90, Adana', '+90 322 444 0808');

INSERT INTO Sales_Orders (order_id, order_date, shipment_status, customer_id) VALUES
(5001, '2026-11-01', 'Delivered', 1),
(5002, '2026-11-04', 'Delivered', 2),
(5003, '2026-11-12', 'Shipped', 3),
(5004, '2026-11-18', 'Shipped', 4),
(5005, '2026-11-25', 'Processing', 1),
(5006, '2026-12-02', 'Processing', 5),
(5007, '2026-12-06', 'Pending', 7),
(5008, '2026-12-09', 'Pending', 4);

INSERT INTO Order_Items (order_id, product_id, ordered_quantity, discount_rate) VALUES
(5001, 1, 80, 5.00), (5001, 5, 20, 7.50),
(5002, 3, 40, 0.00), (5002, 7, 120, 10.00),
(5003, 2, 15, 0.00), (5003, 8, 10, 2.50),
(5004, 8, 60, 12.00), (5004, 1, 60, 8.00),
(5005, 5, 35, 5.00),
(5006, 4, 90, 6.00), (5006, 6, 25, 3.00),
(5007, 3, 55, 4.00), (5007, 7, 200, 12.50),
(5008, 2, 25, 0.00);

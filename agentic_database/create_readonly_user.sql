-- Run once in MySQL Workbench as root, after database.sql.
-- Replace the password first, and write the same one in the settings (DB_PASSWORD).
CREATE USER 'mini_erp_reader'@'localhost' IDENTIFIED BY 'YOUR_DATABASE_PASSWORD';
GRANT SELECT ON mini_erp_db.* TO 'mini_erp_reader'@'localhost';

-- Check: only USAGE and SELECT must be listed.
SHOW GRANTS FOR 'mini_erp_reader'@'localhost';

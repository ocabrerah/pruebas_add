-- MySQL 8.0+/InnoDB: ejecutar solo en base de laboratorio vacía.
CREATE TABLE inventario(sucursal_id INT NOT NULL,producto_id BIGINT NOT NULL,
 stock INT NOT NULL,PRIMARY KEY(sucursal_id,producto_id),CHECK(stock>=0)) ENGINE=InnoDB;
INSERT INTO inventario VALUES(1,1,10);
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
START TRANSACTION;
UPDATE inventario SET stock=stock-3 WHERE sucursal_id=1 AND producto_id=1 AND stock>=3;
SELECT ROW_COUNT() AS filas_reservadas;
ROLLBACK;
SELECT * FROM performance_schema.data_lock_waits;
-- Consultas equivalentes a pg_stat_statements: sys.statement_analysis.

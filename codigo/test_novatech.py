import unittest, tempfile, sqlite3
from pathlib import Path
from novatech import *
class Pruebas(unittest.TestCase):
 def setUp(self):
  self.db=conectar()
  self.db.execute("INSERT INTO sucursal VALUES(1,'Sucursal 01')")
  self.db.execute("INSERT INTO producto VALUES(1,'Equipo')")
  self.db.execute('INSERT INTO inventario VALUES(1,1,10)'); self.db.commit()
 def tearDown(self): self.db.close()
 def stock(self): return self.db.execute('SELECT stock FROM inventario').fetchone()[0]
 def test_reserva_atomica(self):
  reservar(self.db,'p1',1,1,3); self.assertEqual(self.stock(),7)
 def test_no_stock_negativo(self):
  with self.assertRaises(ValueError): reservar(self.db,'p2',1,1,11)
  self.assertEqual(self.stock(),10)
 def test_idempotencia(self):
  a=reservar(self.db,'p3',1,1,2); b=reservar(self.db,'p3',1,1,2)
  self.assertEqual(a,b); self.assertEqual(self.stock(),8)
 def test_clave_conflictiva(self):
  reservar(self.db,'p4',1,1,2)
  with self.assertRaises(ValueError): reservar(self.db,'p4',1,1,3)
  self.assertEqual(self.stock(),8)
 def test_outbox_consistente(self):
  reservar(self.db,'p5',1,1,1)
  self.assertEqual(self.db.execute('SELECT count(*) FROM outbox').fetchone()[0],1)
 def test_cantidad_invalida(self):
  with self.assertRaises(ValueError): reservar(self.db,'p6',1,1,0)
 def test_fk(self):
  with self.assertRaises(sqlite3.IntegrityError): self.db.execute('INSERT INTO inventario VALUES(99,1,10)')
  self.db.rollback()
 def test_redes_sin_solapamiento(self):
  redes=[red_sucursal(i) for i in range(1,23)]
  self.assertTrue(all(not a.overlaps(b) for i,a in enumerate(redes) for b in redes[i+1:]))
 def test_firewall_permite_app(self): self.assertTrue(permitido('apps','postgres',5432))
 def test_firewall_bloquea_internet_db(self): self.assertFalse(permitido('internet','postgres',5432))
 def test_firewall_bloquea_invitados(self): self.assertFalse(permitido('invitados','erp',443))
 def test_slo(self): self.assertAlmostEqual(disponibilidad(43200,43.2),0.999)
 def test_respaldo_y_restauracion(self):
  reservar(self.db,'p7',1,1,4)
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'backup.db'; digest=backup_sqlite(self.db,p)
   self.assertTrue(verificar_backup(p,digest))
   with sqlite3.connect(p) as recovered:
    self.assertEqual(recovered.execute('SELECT stock FROM inventario').fetchone()[0],6)
    self.assertEqual(recovered.execute('SELECT count(*) FROM pedido').fetchone()[0],1)
 def test_detecta_alteracion(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'backup.db'; digest=backup_sqlite(self.db,p)
   with p.open('ab') as f: f.write(b'alterado')
   self.assertFalse(verificar_backup(p,digest))
if __name__=='__main__': unittest.main(verbosity=2)

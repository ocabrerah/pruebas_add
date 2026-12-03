import ipaddress, sqlite3, hashlib, shutil
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS sucursal(id INTEGER PRIMARY KEY,nombre TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS producto(id INTEGER PRIMARY KEY,nombre TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inventario(
 sucursal_id INTEGER REFERENCES sucursal(id),
 producto_id INTEGER REFERENCES producto(id),
 stock INTEGER NOT NULL CHECK(stock>=0),
 PRIMARY KEY(sucursal_id,producto_id));
CREATE TABLE IF NOT EXISTS pedido(
 id INTEGER PRIMARY KEY, clave TEXT NOT NULL UNIQUE,
 sucursal_id INTEGER REFERENCES sucursal(id),
 producto_id INTEGER REFERENCES producto(id),
 cantidad INTEGER NOT NULL CHECK(cantidad>0));
CREATE TABLE IF NOT EXISTS outbox(
 id INTEGER PRIMARY KEY, pedido_id INTEGER NOT NULL UNIQUE REFERENCES pedido(id),
 evento TEXT NOT NULL, publicado INTEGER NOT NULL DEFAULT 0);
"""
def conectar(path=':memory:'):
 db=sqlite3.connect(path); db.executescript(SCHEMA); return db

def reservar(db,clave,sucursal,producto,cantidad):
 if cantidad<=0: raise ValueError('cantidad positiva requerida')
 try:
  db.execute('BEGIN IMMEDIATE')
  old=db.execute('SELECT id FROM pedido WHERE clave=?',(clave,)).fetchone()
  if old:
   row=db.execute('SELECT sucursal_id,producto_id,cantidad FROM pedido WHERE id=?',(old[0],)).fetchone()
   if row!=(sucursal,producto,cantidad): raise ValueError('clave reutilizada con otro contenido')
   db.commit(); return old[0]
  cur=db.execute('UPDATE inventario SET stock=stock-? WHERE sucursal_id=? AND producto_id=? AND stock>=?',(cantidad,sucursal,producto,cantidad))
  if cur.rowcount!=1: raise ValueError('stock insuficiente o producto inexistente')
  cur=db.execute('INSERT INTO pedido(clave,sucursal_id,producto_id,cantidad) VALUES(?,?,?,?)',(clave,sucursal,producto,cantidad))
  pid=cur.lastrowid
  db.execute('INSERT INTO outbox(pedido_id,evento) VALUES(?,?)',(pid,'PedidoCreado'))
  db.commit(); return pid
 except Exception:
  db.rollback(); raise

def red_sucursal(i):
 if not 1<=i<=22: raise ValueError('sucursal fuera de rango')
 return ipaddress.ip_network(f'10.{i}.0.0/16')

def permitido(origen,destino,puerto):
 # Modelo lógico de flujos; NO sustituye un firewall real con estado.
 return (origen,destino,puerto) in {
 ('internet','waf',443),('waf','gateway',443),
 ('usuarios','erp',443),('gateway','apps',8443),
 ('apps','postgres',5432),('apps','mysql',3306),
 ('bastion','gestion',22),('backup','s3',443)}

def disponibilidad(minutos,caida):
 if minutos<=0 or not 0<=caida<=minutos: raise ValueError('ventana inválida')
 return (minutos-caida)/minutos

def backup_sqlite(db,destino):
 destino=Path(destino)
 with sqlite3.connect(destino) as target: db.backup(target)
 return hashlib.sha256(destino.read_bytes()).hexdigest()

def verificar_backup(path,digest):
 if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest: return False
 with sqlite3.connect(path) as db:
  return db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'

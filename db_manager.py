import sqlite3
from datetime import datetime
import os
import socket
import json

def conectar():
    """Conexión inteligente para Servidor y Secundaria."""
    # Ruta 1: La que verá la Secundaria (Unidad de Red D)
    ruta_red = r'D:\punto_venta.db'
    
    # Ruta 2: La que verá la Principal (USB Física D)
    # Nota: Si en la Principal la USB es E: o F:, cámbialo aquí
    ruta_principal = r'D:\punto_venta.db' 

    if os.path.exists(ruta_red):
        ruta_final = ruta_red
    elif os.path.exists(ruta_principal):
        ruta_final = ruta_principal
    else:
        # Respaldo por si algo falla
        ruta_final = 'punto_venta.db'

    try:
        # El modo WAL permite que la Barra escriba y la Caja lea al mismo tiempo sin trabarse
        conn = sqlite3.connect(ruta_final, timeout=20, isolation_level=None)
        conn.execute('PRAGMA journal_mode=WAL;')
        return conn
    except Exception as e:
        print(f"Error de conexión: {e}")
        return None

def inicializar_db():
    """Crea todas las tablas necesarias si no existen."""
    conn = conectar()
    if not conn: return
    cursor = conn.cursor()
    
    # 1. TABLA DE PRODUCTOS
    cursor.execute('''CREATE TABLE IF NOT EXISTS productos 
                      (nombre TEXT PRIMARY KEY, 
                       precio REAL, 
                       descripcion TEXT, 
                       categoria TEXT DEFAULT 'BASE', 
                       posicion INTEGER DEFAULT 0)''')
    
    # 2. TABLA DE USUARIOS
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios 
                      (usuario TEXT PRIMARY KEY, pin TEXT, rol TEXT)''')
    
    # 3. TABLA DE VENTAS (Para el Corte de Caja)
    cursor.execute('''CREATE TABLE IF NOT EXISTS ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            cliente TEXT,
            detalle TEXT,
            pago_con REAL,
            cambio REAL,
            total REAL
        )''')
    
    # 4. PRODUCTOS BASE (Inserción inicial)
    productos_base = [
        ('Guisado 1', 0.0, 'Guisado de res', 'BASE'),
        ('Guisado 2', 0.0, 'Guisado de pollo', 'BASE'),
        ('Comida Corrida', 80.0, '', 'BASE'),
        ('Paquete Huevos', 65.0, '', 'BASE'),
        ('Paquete Chilaquiles', 65.0, '', 'BASE'),
        ('Paquete Enchiladas', 75.0, '', 'BASE'),
        ('Litro Guisado', 120.0, '', 'BASE'),
        ('Medio Guisado', 70.0, '', 'BASE'),
        ('Litro Sopa', 60.0, '', 'BASE'),
        ('Medio Sopa', 30.0, '', 'BASE'),
        ('Litro Arroz', 70.0, '', 'BASE'),
        ('Medio Arroz', 35.0, '', 'BASE'),
        ('Litro Pasta', 80.0, '', 'BASE'),
        ('Medio Pasta', 40.0, '', 'BASE')
    ]
    cursor.executemany('''INSERT OR IGNORE INTO productos (nombre, precio, descripcion, categoria, posicion) 
                          VALUES (?, ?, ?, ?, 0)''', productos_base)
    
    conn.commit()
    conn.close()


def obtener_nombre_guisado(identificador):
    """Busca en la tabla productos la descripción del guisado """
    
    conn = conectar()
    if not conn: return identificador
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT descripcion FROM productos WHERE nombre = ?", (identificador,))
        resultado = cursor.fetchone()
        return resultado[0] if resultado and resultado[0].strip() != "" else identificador
    except:
        return identificador
    finally:
        conn.close()

# --- FUNCIONES DE VENTAS (CORTE) ---

def registrar_venta(cliente, detalle, pago, cambio, total):
    fecha = datetime.now().strftime("%Y-%m-%d")
    conexion = conectar()
    if not conexion: return
    cursor = conexion.cursor()
    try:
        cursor.execute('''
            INSERT INTO ventas (fecha, cliente, detalle, pago_con, cambio, total)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (fecha, cliente, detalle, pago, cambio, total))
        conexion.commit()
    except Exception as e:
        print(f"Error al registrar venta: {e}")
    finally:
        conexion.close()

def obtener_ventas_del_dia(fecha):
    conexion = conectar()
    if not conexion: return []
    cursor = conexion.cursor()
    cursor.execute('SELECT cliente, detalle, pago_con, cambio, total FROM ventas WHERE fecha = ?', (fecha,))
    datos = cursor.fetchall()
    conexion.close()
    return datos

# --- FUNCIONES DE PRODUCTOS Y EXTRAS ---

def eliminar_todos_los_extras():
    conn = conectar()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("DELETE FROM productos WHERE categoria != 'BASE'")
    conn.commit()
    conn.close()

def guardar_producto(nombre, precio, descripcion, categoria, posicion):
    conn = conectar()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute('''INSERT OR REPLACE INTO productos (nombre, precio, descripcion, categoria, posicion) 
                      VALUES (?, ?, ?, ?, ?)''', (nombre, precio, descripcion, categoria, posicion))
    conn.commit()
    conn.close()

def obtener_productos_por_categoria(categoria):
    conn = conectar()
    if not conn: return []
    cursor = conn.cursor()
    cursor.execute("SELECT nombre, precio FROM productos WHERE categoria = ? ORDER BY posicion ASC", (categoria,))
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_datos_producto(nombre):
    conn = conectar()
    if not conn: return (0.0, "")
    cursor = conn.cursor()
    cursor.execute("SELECT precio, descripcion FROM productos WHERE nombre = ?", (nombre,))
    res = cursor.fetchone()
    conn.close()
    return res if res else (0.0, "")

def actualizar_producto(nombre, precio=None, desc=None):
    conn = conectar()
    if not conn: return
    cursor = conn.cursor()
    if precio is not None:
        cursor.execute("UPDATE productos SET precio = ? WHERE nombre = ?", (precio, nombre))
    if desc is not None:
        cursor.execute("UPDATE productos SET descripcion = ? WHERE nombre = ?", (desc, nombre))
    conn.commit()
    conn.close()

def obtener_extras():
    conn = conectar()
    if not conn: return []
    cursor = conn.cursor()
    cursor.execute("SELECT nombre, precio FROM productos WHERE categoria != 'BASE' ORDER BY categoria DESC")
    res = cursor.fetchall()
    conn.close()
    return res

def obtener_producto_por_posicion(categoria, posicion):
    conn = conectar()
    if not conn: return None
    cursor = conn.cursor()
    cursor.execute("SELECT nombre, precio FROM productos WHERE categoria = ? AND posicion = ?", (categoria, posicion))
    res = cursor.fetchone()
    conn.close()
    return res

# --- FUNCIONES DE USUARIOS ---

def registrar_usuario(usuario, pin, rol):
    try:
        conn = conectar()
        if not conn: return False
        cursor = conn.cursor()
        cursor.execute("INSERT INTO usuarios (usuario, pin, rol) VALUES (?, ?, ?)", (usuario, pin, rol))
        conn.commit()
        conn.close()
        return True
    except:
        return False

def validar_usuario(usuario, pin):
    conexion = conectar()
    if not conexion: return None
    cursor = conexion.cursor()
    cursor.execute("SELECT rol FROM usuarios WHERE usuario = ? AND pin = ?", (usuario, pin))
    res = cursor.fetchone()
    conexion.close()
    return res[0] if res else None

def obtener_ultimo_numero_cliente_hoy(fecha):
    conexion = conectar()
    if not conexion: return 0
    cursor = conexion.cursor()
    try:
        cursor.execute('SELECT COUNT(*) FROM ventas WHERE fecha = ?', (fecha,))
        total_hoy = cursor.fetchone()[0]
        return total_hoy
    except Exception as e:
        print(f"Error al obtener número de cliente: {e}")
        return 0
    finally:
        conexion.close()

def registrar_comanda_en_usb(cliente, detalle, total):
    """Guarda el pedido de la barra en la USB convirtiendo la lista a formato JSON."""
    import json
    from datetime import datetime
    
    # 1. Convertimos la lista de productos a JSON para no perder el formato
    # Esto hace que [(Prod, Precio)] se guarde de forma que la Caja lo entienda
    if isinstance(detalle, (list, tuple)):
        detalle_json = json.dumps(detalle)
    else:
        detalle_json = str(detalle)

    fecha = datetime.now().strftime("%Y-%m-%d")
    conexion = conectar() 
    if not conexion: return
    
    cursor = conexion.cursor()
    try:
        # 2. Insertamos en la tabla ventas (o comandas_pendientes si la tienes aparte)
        cursor.execute('''
            INSERT INTO ventas (fecha, cliente, detalle, pago_con, cambio, total)
            VALUES (?, ?, ?, 0.0, 0.0, ?)
        ''', (fecha, cliente, detalle_json, total))
        
        conexion.commit()
        print(f"✅ Pedido de {cliente} enviado a la USB con formato estructurado")
    except Exception as e:
        print(f"❌ Error al guardar en USB: {e}")
    finally:
        conexion.close()

def obtener_comandas_pendientes():
    """Trae los pedidos de la barra que aún no se cobran."""
    conexion = conectar()
    if not conexion: return {}
    cursor = conexion.cursor()
    comandas = {}
    try:
        # Buscamos ventas del día con pago_con = 0 (pendientes)
        cursor.execute("SELECT cliente, detalle, total FROM ventas WHERE pago_con = 0")
        filas = cursor.fetchall()
        for fila in filas:
            nombre = fila[0]
            detalle_raw = fila[1]
            total_db = fila[2]
            
            try:
                # Intentamos convertir el JSON de la USB en una lista real de Python
                productos_lista = json.loads(detalle_raw)
                comandas[nombre] = productos_lista
            except:
                # Si no es JSON (formato viejo), lo manejamos como un solo item
                comandas[nombre] = [[detalle_raw, total_db]]
                
        return comandas
    except Exception as e:
        print(f"Error al obtener comandas: {e}")
        return {}
    finally:
        conexion.close()

def conectar_inicial():
    """Hace una conexión rápida al abrir el programa para 'despertar' la red."""
    try:
        conn = conectar()
        if conn:
            conn.execute("SELECT 1") # Una consulta simple que no hace nada
            conn.close()
            print("🚀 Red despertada con éxito")
    except:
        pass

# Llama a esta función justo cuando el programa inicia
conectar_inicial()

def eliminar_comanda_leida(cliente):
    """Borra la comanda de la tabla para que no se repita en la Caja."""
    conexion = conectar() # Usa tu función de conexión
    if not conexion: return
    try:
        cursor = conexion.cursor()
        # Borramos el registro que ya se importó
        # Filtramos por cliente y donde pago_con sea 0.0 (que son las comandas de barra)
        cursor.execute("DELETE FROM ventas WHERE cliente = ? AND pago_con = 0.0", (cliente,))
        conexion.commit()
        print(f"🧹 Base de datos limpia: Comanda de {cliente} procesada.")
    except Exception as e:
        print(f"❌ Error al limpiar comanda: {e}")
    finally:
        conexion.close()
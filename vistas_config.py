import tkinter as tk
from tkinter import messagebox, ttk
from modulos.configuraciones import *
import db_manager

class VistaConfig:
    def __init__(self, master, frame):
        self.master = master
        self.frame = frame
        self.campos_config = []
        self.entradas_extras = []
        self.setup_ui()

    def setup_ui(self):
        # 1. Título Fijo
        tk.Label(self.frame, text="PANEL DE CONFIGURACIÓN", 
                 font=("Garamond", 22, "bold"), bg=C_FONDO_CREMA, pady=20).pack(fill="x")

        # 2. Contenedor Maestro con el Botón Guardar a la derecha
        f_maestro = tk.Frame(self.frame, bg=C_FONDO_CREMA)
        f_maestro.pack(fill="both", expand=True)

        # PANEL DE ACCIONES (Derecha, fijo)
        f_acciones = tk.Frame(f_maestro, bg=C_FONDO_CREMA, width=200, padx=20)
        f_acciones.pack(side="right", fill="y")

        tk.Button(f_acciones, text="💾 GUARDAR TODO", font=("Garamond", 12, "bold"), 
                  bg="#2ECC71", fg="white", width=18, height=2, cursor="hand2",
                  command=self.guardar_todo).pack(pady=20)

        # 3. AREA DE SCROLL (Izquierda, expandible)
        f_izq_contenedor = tk.Frame(f_maestro, bg=C_FONDO_CREMA)
        f_izq_contenedor.pack(side="left", fill="both", expand=True)

        can = tk.Canvas(f_izq_contenedor, bg=C_FONDO_CREMA, highlightthickness=0)
        scr = ttk.Scrollbar(f_izq_contenedor, command=can.yview)
        
        # Este frame es el que contiene las columnas
        f_scroll = tk.Frame(can, bg=C_FONDO_CREMA)
        
        # IMPORTANTE: Configuramos el canvas para que el frame interno se estire al ancho del canvas
        def al_redimensionar_canvas(event):
            can.itemconfig(ventana_id, width=event.width)

        ventana_id = can.create_window((0,0), window=f_scroll, anchor="nw")
        can.bind("<Configure>", al_redimensionar_canvas)
        
        can.configure(yscrollcommand=scr.set)
        can.pack(side="left", fill="both", expand=True)
        scr.pack(side="right", fill="y")

        # 4. LAS COLUMNAS (Dentro de f_scroll)
        # Usamos pack para que este frame ocupe TODO el ancho del f_scroll
        f_cols = tk.Frame(f_scroll, bg=C_FONDO_CREMA)
        f_cols.pack(fill="x", expand=True, padx=40)
        
        # Forzamos que las columnas 0 y 1 se repartan el 50% cada una
        f_cols.grid_columnconfigure(0, weight=1)
        f_cols.grid_columnconfigure(1, weight=1)

        # COLUMNA IZQUIERDA
        f_izq = tk.Frame(f_cols, bg=C_FONDO_CREMA)
        f_izq.grid(row=0, column=0, sticky="n")
        
        # (Aquí va tu bloque de items_principales y items_litros igual que antes)
        items_principales = [
            ("Guisado 1:", "Guisado 1", False), ("Guisado 2:", "Guisado 2", False), 
            ("Comida Corrida:", "Comida Corrida", True), ("Paquete Huevos:", "Paquete Huevos", True),
            ("Paquete Chilaquiles:", "Paquete Chilaquiles", True), ("Paquete Enchiladas:", "Paquete Enchiladas", True)
        ]
        for t, k, p in items_principales: 
            self.campos_config.append(self.crear_fila(f_izq, t, k, p))

        tk.Label(f_izq, text="-- PRECIOS LITROS Y MEDIOS --", 
                 font=("Garamond", 12, "bold"), bg=C_FONDO_CREMA, fg="#E67E22", pady=15).pack()

        items_litros = [
            ("L/M Guisado:", "Litro Guisado", True), ("Medio Guisado:", "Medio Guisado", True),
            ("L/M Sopa:", "Litro Sopa", True), ("Medio Sopa:", "Medio Sopa", True),
            ("Litro Arroz:", "Litro Arroz", True), ("Medio Arroz:", "Medio Arroz", True),
            ("Litro Pasta:", "Litro Pasta", True), ("Medio Pasta:", "Medio Pasta", True)
        ]
        for t, k, p in items_litros: 
            self.campos_config.append(self.crear_fila(f_izq, t, k, p))

        # COLUMNA DERECHA
        f_der = tk.Frame(f_cols, bg=C_FONDO_CREMA)
        f_der.grid(row=0, column=1, sticky="n")
        
        self.crear_bloque(f_der, "🍟 SNACKS", "#E67E22", "SNACKS")
        self.crear_bloque(f_der, "🥤 BEBIDAS", "#2980B9", "BEBIDAS")
        self.crear_bloque(f_der, "➕ ADICIONALES", "#16A085", "ADICIONALES")

        # Configuración final del scroll
        f_scroll.bind("<Configure>", lambda e: can.configure(scrollregion=can.bbox("all")))

    def crear_fila(self, master, texto, db_key, es_p):
        fr = tk.Frame(master, bg=C_FONDO_CREMA); fr.pack(pady=2, fill="x")
        tk.Label(fr, text=texto, width=18, anchor="e", bg=C_FONDO_CREMA).pack(side="left")
        v, d = db_manager.obtener_datos_producto(db_key)
        en = tk.Entry(fr, width=12); en.insert(0, str(v if es_p else d)); en.pack(side="left", padx=5)
        return (en, db_key, es_p)

    def crear_bloque(self, master, titulo, col, cod):
        tk.Label(master, text=titulo, font=("Garamond", 12, "bold"), bg=C_FONDO_CREMA, fg=col).pack(pady=10)
        f = tk.Frame(master, bg=C_FONDO_CREMA); f.pack()
        for i in range(8):
            e_n = tk.Entry(f, width=18); e_n.grid(row=i, column=0, padx=5, pady=2)
            e_p = tk.Entry(f, width=8); e_p.grid(row=i, column=1, padx=5, pady=2)
            datos = db_manager.obtener_producto_por_posicion(cod, i)
            if datos: e_n.insert(0, datos[0]); e_p.insert(0, str(datos[1]))
            self.entradas_extras.append((e_n, e_p))

    def guardar_todo(self):
        try:
            # 1. Guardar precios y guisados principales
            for entry, key, es_p in self.campos_config:
                val = entry.get().strip()
                if not val: continue
                if es_p: 
                    db_manager.actualizar_producto(key, precio=float(val))
                else: 
                    db_manager.actualizar_producto(key, desc=val)
            
            # 2. Guardar Secciones Dinámicas
            db_manager.eliminar_todos_los_extras()
            cats = ["SNACKS", "BEBIDAS", "ADICIONALES"]
            for i, (en, ep) in enumerate(self.entradas_extras):
                n, p = en.get().strip().upper(), ep.get().strip()
                if n and p: 
                    db_manager.guardar_producto(n, float(p), "", cats[i // 8], i % 8)
            
            # --- REFRESCAR FORZOSO (Corregido) ---
            # En gui_admi el diccionario se llama tabs_clientes
            if hasattr(self.master, 'tabs_clientes'):
                for nombre_cliente, frame_pestaña in self.master.tabs_clientes.items():
                    # En tu gui_admi, el valor guardado es directamente el tk.Frame
                    self.master.dibujar_interfaz_cliente(frame_pestaña, nombre_cliente)
                    frame_pestaña.update_idletasks()
            
            messagebox.showinfo("Éxito", "Configuración guardada y menús actualizados.")
            
        except ValueError:
            messagebox.showerror("Error", "Asegúrate de que los precios sean números válidos.")
        except Exception as e: 
            messagebox.showerror("Error", f"Ocurrió un error inesperado: {str(e)}")
    
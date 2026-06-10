import tkinter as tk
from modulos import impresor
from tkinter import messagebox, ttk, simpledialog
from modulos.configuraciones import *
import db_manager
from db_manager import conectar
from modulos import popups
from datetime import datetime

class VentanaBarra:
    def __init__(self, root):
        db_manager.inicializar_db()
        self.root = root
        self.root.title("Terminal de Pedidos - Los Guisos (BARRA)")
        self.root.geometry("1100x850")
        self.root.configure(bg=C_FONDO_CREMA)

        # --- ESTADO DEL SISTEMA ---
        self.clientes_activos = {}
        self.tabs_clientes = {}
        self.cliente_actual = ""
        
        # IMPORTANTE: Creamos un objeto vacío para evitar el error de los popups
        # Esto engaña al popup para que crea que hay una vista de caja
        class MockLogica:
            def actualizar_lista(self): pass
            def actualizar_botones_clientes(self): pass
        self.logica_caja = MockLogica()

        fecha_hoy = datetime.now().strftime("%Y-%m-%d")
        try:
            self.contador_clientes = db_manager.obtener_ultimo_numero_cliente_hoy(fecha_hoy)
        except:
            self.contador_clientes = 0

        # --- CONTENEDOR DE PESTAÑAS ---
        self.tabs = ttk.Notebook(self.root)
        self.tabs.bind("<<NotebookTabChanged>>", self.al_cambiar_pestana)
        self.tabs.pack(expand=1, fill="both")

        # Iniciar con el primer cliente
        self.agregar_primer_cliente_automatico()

    def refrescar_tabla_orden(self):
        """Copia exacta de la lógica de refresco del Admin"""
        try:
            pestana_index = self.tabs.index("current")
            nombre_pestana = self.tabs.tab(pestana_index, "text")
            cliente = nombre_pestana.replace("🍽️", "").strip()

            if cliente not in self.clientes_activos: return

            tab_actual = self.tabs_clientes[cliente]
            tabla = None
            label_total = None

            # Buscamos los widgets exactos para actualizar
            for widget in tab_actual.winfo_children():
                for sub_w in widget.winfo_children():
                    for final_w in sub_w.winfo_children():
                        if isinstance(final_w, ttk.Treeview):
                            tabla = final_w
                        if isinstance(final_w, tk.Label) and "TOTAL:" in final_w.cget("text"):
                            label_total = final_w

            if not tabla or not label_total: return

            for i in tabla.get_children(): tabla.delete(i)

            productos = self.clientes_activos[cliente]
            resumen = {}
            total_acumulado = 0

            for p in productos:
                nombre = p[0] if isinstance(p, (tuple, list)) else p.get("nombre", "Extra")
                precio = p[1] if isinstance(p, (tuple, list)) else p.get("precio", 0.0)
                total_acumulado += precio
                
                if nombre in resumen:
                    resumen[nombre]['cant'] += 1
                    resumen[nombre]['subt'] += precio
                else:
                    resumen[nombre] = {'cant': 1, 'subt': precio}

            for nombre, datos in resumen.items():
                tabla.insert("", "end", values=(nombre, datos['cant'], f"${datos['subt']:.2f}"))
            
            label_total.config(text=f"TOTAL: ${total_acumulado:.2f}")
        except Exception as e:
            print(f"Error en refresco Barra: {e}")

    def agregar_primer_cliente_automatico(self):
        self.contador_clientes += 1
        nombre = f"CLIENTE {self.contador_clientes}"
        self.crear_pestana_cliente(nombre)

    def agregar_nuevo_cliente(self):
        sugerencia = f"Cliente {self.contador_clientes + 1}"
        nombre_i = simpledialog.askstring("Nuevo Cliente", "¿Nombre o Mesa?", initialvalue=sugerencia)
        
        if nombre_i and nombre_i.strip() != "":
            nombre = nombre_i.strip().upper()
        else:
            self.contador_clientes += 1
            nombre = f"CLIENTE {self.contador_clientes}"
        
        self.crear_pestana_cliente(nombre)

    def crear_pestana_cliente(self, nombre):
        self.clientes_activos[nombre] = []
        nueva_tab = tk.Frame(self.tabs, bg=C_FONDO_CREMA)
        self.tabs_clientes[nombre] = nueva_tab
        self.tabs.add(nueva_tab, text=f" 🍽️ {nombre} ")
        self.dibujar_interfaz_cliente(nueva_tab, nombre)
        self.tabs.select(nueva_tab)
        self.cliente_actual = nombre
        self.refrescar_tabla_orden()

    def dibujar_interfaz_cliente(self, contenedor, nombre_c):
        """DIBUJO IDÉNTICO AL ADMIN (image_61bd3b.png)"""
        # Encabezado Naranja
        tk.Label(contenedor, text=f"ORDEN PARA: {nombre_c}", 
                 font=("Garamond", 18, "bold"), bg=C_NARANJA_VIVO, fg="white", pady=12).pack(fill="x")

        f_maestro = tk.Frame(contenedor, bg=C_FONDO_CREMA)
        f_maestro.pack(fill="both", expand=True)

        # --- LADO DERECHO (ORDEN) ---
        f_acciones = tk.Frame(f_maestro, bg=C_FONDO_CREMA, width=300, padx=20)
        f_acciones.pack(side="right", fill="y")

        tk.Label(f_acciones, text="🛒 MI ORDEN", font=("Garamond", 14, "bold"), 
                 bg=C_FONDO_CREMA, fg="#5D6D7E").pack(pady=(20, 5))

        tabla_v = ttk.Treeview(f_acciones, columns=("Prod", "Cant", "Sub"), show="headings", height=15)
        tabla_v.heading("Prod", text="PRODUCTO"); tabla_v.heading("Cant", text="CAN"); tabla_v.heading("Sub", text="SUBT")
        tabla_v.column("Prod", width=110); tabla_v.column("Cant", width=40); tabla_v.column("Sub", width=60)
        tabla_v.pack(pady=5)

        lbl_t = tk.Label(f_acciones, text="TOTAL: $0.00", font=("Garamond", 18, "bold"), fg="#C0392B", bg=C_FONDO_CREMA)
        lbl_t.pack(pady=10)

        # Botones de Acción
        tk.Button(f_acciones, text="🖨️ IMPRIMIR COMANDA", font=("Garamond", 11, "bold"), 
                  bg="#D35400", fg="white", width=20, height=2, command=self.imprimir_comanda_barra).pack(pady=5)

        tk.Button(f_acciones, text="✨ PLATILLO EXTRA", font=("Garamond", 11, "bold"), 
                  bg="#16A085", fg="white", width=20, height=2, command=lambda: self.abrir_popup_extra_barra(nombre_c)).pack(pady=5)

        tk.Button(f_acciones, text="+ NUEVO CLIENTE", font=("Garamond", 11, "bold"), 
                  bg="#5499C7", fg="white", width=20, height=2, command=self.agregar_nuevo_cliente).pack(pady=5)

        # --- LADO IZQUIERDO (MENU) ---
        f_menu_scroll = tk.Frame(f_maestro, bg=C_FONDO_CREMA)
        f_menu_scroll.pack(side="left", fill="both", expand=True)

        can = tk.Canvas(f_menu_scroll, bg=C_FONDO_CREMA, highlightthickness=0)
        scr = ttk.Scrollbar(f_menu_scroll, command=can.yview)
        f_principal = tk.Frame(can, bg=C_FONDO_CREMA)
        
        can.create_window((0,0), window=f_principal, anchor="nw")
        can.configure(yscrollcommand=scr.set)
        can.pack(side="left", fill="both", expand=True); scr.pack(side="right", fill="y")

        def p(k): return db_manager.obtener_datos_producto(k)[0] if db_manager.obtener_datos_producto(k) else "0.0"

        # Función para abrir popups y refrescar automáticamente
        def abrir_y_esperar(func, *args):
            vent = func(self, *args)
            if vent:
                self.root.wait_window(vent)
                self.refrescar_tabla_orden()

        est_btn = {'font': ("Garamond", 11, "bold"), 'width': 25, 'height': 2, 'relief': "flat", 'cursor': "hand2"}

        # SECCIÓN 1: DESAYUNOS
        lf_des = tk.LabelFrame(f_principal, text=" 🍳 DESAYUNOS ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
        lf_des.pack(fill="x", pady=10, padx=30)
        f_b1 = tk.Frame(lf_des, bg=C_FONDO_CREMA); f_b1.pack()
        tk.Button(f_b1, text=f"HUEVOS AL GUSTO\n${p('Paquete Huevos')}", bg="#F9E79F", **est_btn, command=lambda: abrir_y_esperar(popups.abrir_ventana_p, "Huevos al Gusto", ["Con Jamón", "Con Chorizo", "Con Salchicha", "Rancheros", "Divorciados", "A la Mexicana"], "Paquete Huevos", nombre_c)).grid(row=0, column=0, padx=10)
        tk.Button(f_b1, text=f"CHILAQUILES\n${p('Paquete Chilaquiles')}", bg="#F9E79F", **est_btn, command=lambda: abrir_y_esperar(popups.abrir_ventana_chilaquiles, "Chilaquiles", ["Verdes", "Rojos"], "Paquete Chilaquiles", {"Huevo": 10.0, "Pollo": 20.0, "Bistec": 30.0}, nombre_c)).grid(row=0, column=1, padx=10)
        tk.Button(f_b1, text=f"ENCHILADAS\n${p('Paquete Enchiladas')}", bg="#F9E79F", **est_btn, command=lambda: abrir_y_esperar(popups.abrir_ventana_p, "Enchiladas", ["Verdes", "Rojas", "Suizas", "Mole"], "Paquete Enchiladas", nombre_c)).grid(row=0, column=2, padx=10)

        # --- SECCIÓN 2: COMIDA ---
        lf_com = tk.LabelFrame(f_principal, text=" 🍱 COMIDA ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
        lf_com.pack(fill="x", pady=10, padx=30)

        
        # Definimos las opciones para cada uno de los 3 desplegables
        # IMPORTANTE: Se pasan como una lista de listas
        opciones_tiempos = [
            ["Sopa", "Consomé"],                                     # Desplegable 1
            ["Arroz", "Pasta"],                                      # Desplegable 2
            [db_manager.obtener_guisado("Guisado 1"), db_manager.obtener_guisado("Guisado 2")] # Desplegable 3
        ]
        tk.Button(
            lf_com, 
            text=f"COMIDA CORRIDA\n${p('Comida Corrida')}", 
            bg="#F5CBA7", 
            **est_btn, 
            command=lambda: abrir_y_esperar(
                popups.abrir_ventana_p, 
                "Comida Corrida", 
                opciones_tiempos, # Aquí pasamos los 3 bloques
                "Comida Corrida", 
                nombre_c
            )
        ).pack()

        # SECCIÓN 3: LITROS (Se actualiza según Configuración)
        items_l = [("LITRO GUISADO", "Litro Guisado"), ("MEDIO GUISADO", "Medio Guisado"), ("LITRO SOPA", "Litro Sopa"), ("MEDIO SOPA", "Medio Sopa"), ("LITRO ARROZ", "Litro Arroz"), ("MEDIO ARROZ", "Medio Arroz"), ("LITRO PASTA", "Litro Pasta"), ("MEDIO PASTA", "Medio Pasta")]
        lf_lit = tk.LabelFrame(f_principal, text=" ⚖️ LITROS Y MEDIOS ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
        lf_lit.pack(fill="x", pady=10, padx=30)
        f_b3 = tk.Frame(lf_lit, bg=C_FONDO_CREMA); f_b3.pack()
        r, c = 0, 0
        for txt, key in items_l:
            tk.Button(f_b3, text=f"{txt}\n${p(key)}", bg="#AED6F1", **est_btn, command=lambda t=txt, k=key: abrir_y_esperar(popups.abrir_ventana_estandar, t, p(k), nombre_c)).grid(row=r, column=c, padx=10, pady=5)
            c += 1
            if c > 3: c=0; r+=1

        # SECCIONES DINÁMICAS (BEBIDAS, SNACKS, ADICIONALES)
        secciones = [("🍹 BEBIDAS", "BEBIDAS", "#D6EAF8"), ("🍕 SNACKS", "SNACKS", "#D5F5E3"), ("➕ ADICIONALES", "ADICIONALES", "#E8DAEF")]
        for tit, cod, col in secciones:
            prods = db_manager.obtener_productos_por_categoria(cod)
            if prods:
                lf = tk.LabelFrame(f_principal, text=f" {tit} ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
                lf.pack(fill="x", pady=10, padx=30)
                f_d = tk.Frame(lf, bg=C_FONDO_CREMA); f_d.pack()
                rd, cd = 0, 0
                for n_e, p_e in prods:
                    tk.Button(f_d, text=f"{n_e}\n${p_e}", bg=col, **est_btn, command=lambda n=n_e, pr=p_e: abrir_y_esperar(popups.abrir_ventana_estandar, n, pr, nombre_c)).grid(row=rd, column=cd, padx=10, pady=5)
                    cd += 1
                    if cd > 2: cd=0; rd+=1

        f_principal.update_idletasks()
        can.config(scrollregion=can.bbox("all"))

    def al_cambiar_pestana(self, event):
        try:
            p_idx = self.tabs.index("current")
            self.cliente_actual = self.tabs.tab(p_idx, "text").replace("🍽️", "").strip()
            self.refrescar_tabla_orden()
        except: pass

    def imprimir_comanda_barra(self):
        cliente = self.cliente_actual
        if not cliente or not self.clientes_activos.get(cliente): 
         return
    
        ident = simpledialog.askstring("Identificar Orden", f"¿Nombre/Mesa para '{cliente}'?", initialvalue=cliente)
    
        if ident:
         if messagebox.askyesno("Confirmar", f"¿Enviar orden de '{ident}' a cocina?"):
            # 1. Obtenemos los productos y el total para la base de datos
            productos = self.clientes_activos[cliente]
            # Calculamos el total sumando el precio de cada producto en la lista
            total_orden = sum(p[1] for p in productos)
            
            # Convertimos la lista de productos en un texto legible para la base de datos
            # Ejemplo: "2 Guisado 1, 1 Refresco"
            detalle_texto = ", ".join([f"{p[0]}" for p in productos])

            # 2. ENVIAR A CAJA (USB)
            import db_manager
            db_manager.registrar_comanda_en_usb(ident.upper(), detalle_texto, total_orden)

            # 3. IMPRIMIR FÍSICAMENTE (Lo que ya tenías)
            impresor.imprimir_comanda(ident.upper(), productos)
            
            messagebox.showinfo("Éxito", f"Orden de '{ident.upper()}' enviada a Cocina y Caja.")
            
            # 4. Opcional: Si quieres limpiar la mesa después de enviar
            # self.finalizar_cliente_luego_de_enviar(cliente)

    def abrir_popup_extra_barra(self, nombre_c):
        # Lógica de platillo extra idéntica...
        pass

if __name__ == "__main__":
    root = tk.Tk()
    app = VentanaBarra(root)
    root.mainloop()
import tkinter as tk
from modulos import impresor
from tkinter import messagebox, ttk
from modulos.configuraciones import *
import db_manager
from db_manager import conectar
from modulos import popups
from modulo_corte import VistaCorte
from vistas_caja import VistaCaja
from vistas_config import VistaConfig
from datetime import datetime
from tkinter import simpledialog  # Para la ventanita del nombre

class VentanaAdmin:
    def __init__(self, root):
        db_manager.inicializar_db()
        self.root = root
        self.root.title("Administrador - Los Guisos")
        self.root.geometry("1100x850")
        self.root.configure(bg=C_FONDO_CREMA)

        # --- 1. ESTADO DEL SISTEMA ---
        self.clientes_activos = {}
        self.tabs_clientes = {}
        self.cliente_actual = ""
        
        # 1.1 Obtener la fecha de hoy usando el reloj de la computadora
        fecha_hoy = datetime.now().strftime("%Y-%m-%d")
        
        # 1.2 Preguntar a db_manager cuántas ventas ya se guardaron hoy
        try:
            ventas_previas = db_manager.obtener_ultimo_numero_cliente_hoy(fecha_hoy)
            self.contador_clientes = ventas_previas
        except Exception as e:
            # En caso de cualquier error, iniciamos en 0 por seguridad
            print(f"Error al inicializar el contador de clientes: {e}")
            self.contador_clientes = 0

        # --- 2. CONTENEDOR DE PESTAÑAS ---
        self.tabs = ttk.Notebook(self.root)
        # Busca esta línea y reemplázala:
        self.tabs.bind("<<NotebookTabChanged>>", self.al_cambiar_pestana)
        self.tab_caja_frame = tk.Frame(self.tabs, bg="white")
        self.tabs.add(self.tab_caja_frame, text=" 💰 CAJA ")

        # --- 2.1 EVENTO PARA REFRESCAR AL CAMBIAR PESTAÑA ---
        self.tabs.bind("<<NotebookTabChanged>>", self.al_cambiar_pestana)
        
        self.tab_config_frame = tk.Frame(self.tabs, bg=C_FONDO_CREMA)
        self.tabs.add(self.tab_config_frame, text=" ⚙️ CONFIGURACIÓN ")

        # --- AGREGAR PESTAÑA DE CORTE AQUÍ ---
        self.tab_corte_frame = tk.Frame(self.tabs, bg="#F4F6F7") # Un color grisáceo claro
        self.tabs.add(self.tab_corte_frame, text=" 📊 CORTE ")
        
        self.tabs.pack(expand=1, fill="both")

        # --- 3. INICIALIZAR VISTAS ---
        self.logica_caja = VistaCaja(self, self.tab_caja_frame)
        self.logica_config = VistaConfig(self, self.tab_config_frame)
        
        # --- INICIALIZAR VISTA DE CORTE ---
        # Asegúrate de haber importado VistaCorte desde tu modulo_corte
        self.logica_corte = VistaCorte(self, self.tab_corte_frame)
        
        # --- 4. CREAR PRIMER CLIENTE ---
        self.agregar_primer_cliente_automatico()

    def imprimir_comanda_barra(self):
        # 1. Identificamos el cliente actual (ej. "Cliente 1")
        cliente = self.cliente_actual
        
        # 2. Validaciones de seguridad
        if not cliente or cliente not in self.clientes_activos:
            messagebox.showwarning("Atención", "No hay una orden activa para imprimir.")
            return

        productos_a_cocina = self.clientes_activos[cliente]
        
        if not productos_a_cocina:
            messagebox.showwarning("Atención", "La lista de productos está vacía.")
            return

        # --- NUEVA MODIFICACIÓN: Preguntar Mesa o Nombre ---
        # El initialvalue hace que por defecto ya aparezca "Cliente X" por si tienes prisa
        identificador = simpledialog.askstring("Identificar Orden", 
                                               f"¿Mesa o Nombre para '{cliente}'?",
                                               initialvalue=cliente)

        # Si el usuario cierra la ventanita o cancela, 'identificador' será None.
        # En ese caso, usamos el nombre original para que la función no se detenga.
        if identificador is None:
            return # Canceló la operación por completo
            
        if identificador.strip() == "":
            identificador = cliente # Si le dio OK pero no escribió nada, usamos el original

        # 3. Confirmación final antes de imprimir
        if messagebox.askyesno("Confirmar Comanda", f"¿Enviar orden de '{identificador}' a cocina?"):
            try:
                # Enviamos el 'identificador' (la mesa/nombre) y los productos
                # IMPORTANTE: Asegúrate que en impresor.py la función reciba (identificador, productos)
                exito = impresor.imprimir_comanda(identificador.upper(), productos_a_cocina)
                
                if exito:
                    messagebox.showinfo("Cocina", f"Orden de '{identificador}' enviada correctamente.")
                else:
                    messagebox.showerror("Error", "La impresora no respondió.")
                    
            except Exception as e:
                messagebox.showerror("Error de Sistema", f"Fallo al imprimir: {e}")

    def refrescar_tabla_orden(self):
        """Limpia y llena la tabla del cliente que está visible actualmente."""
        try:
            # 1. Identificar qué cliente estamos viendo
            pestana_index = self.tabs.index("current")
            nombre_pestana = self.tabs.tab(pestana_index, "text")
            cliente = nombre_pestana.replace("🍽️", "").strip()

            if cliente not in self.clientes_activos:
                return

            # 2. BUSCAR los componentes visuales dentro de esa pestaña específica
            # Esto evita que se "trabe" en la última pestaña creada
            tab_actual = self.tabs_clientes[cliente]
            
            tabla = None
            label_total = None

            # Buscamos el Treeview y el Label de total dentro de los hijos de la pestaña
            for widget in tab_actual.winfo_children():
                # Buscamos dentro del frame maestro
                for sub_w in widget.winfo_children():
                    # Buscamos dentro del frame de acciones (el de la derecha)
                    for final_w in sub_w.winfo_children():
                        if isinstance(final_w, ttk.Treeview):
                            tabla = final_w
                        if isinstance(final_w, tk.Label) and "TOTAL:" in final_w.cget("text"):
                            label_total = final_w

            if not tabla or not label_total:
                return

            # 3. Limpiar y llenar la tabla encontrada
            for i in tabla.get_children():
                tabla.delete(i)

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
            print(f"Error al refrescar tabla: {e}")


    def abrir_popup_extra(self, nombre_c):
        """Abre una ventana pequeña para ingresar un producto no registrado"""
        vent_extra = tk.Toplevel(self.root)
        vent_extra.title("Agregar Platillo Extra")
        vent_extra.geometry("350x250")
        vent_extra.configure(bg=C_FONDO_CREMA)
        vent_extra.grab_set() # Bloquea la ventana principal hasta cerrar esta

        tk.Label(vent_extra, text="Concepto / Platillo:", bg=C_FONDO_CREMA, font=("Garamond", 11)).pack(pady=(20, 5))
        ent_nombre = tk.Entry(vent_extra, font=("Arial", 12), width=25)
        ent_nombre.pack(pady=5)
        ent_nombre.focus_set()

        tk.Label(vent_extra, text="Precio ($):", bg=C_FONDO_CREMA, font=("Garamond", 11)).pack(pady=5)
        ent_precio = tk.Entry(vent_extra, font=("Arial", 12), width=15)
        ent_precio.pack(pady=5)

        def confirmar():
            nom = ent_nombre.get().strip().upper()
            pre = ent_precio.get().strip()
            try:
                if nom and pre:
                    # Agregamos directamente al estado del cliente
                    self.clientes_activos[nombre_c].append({"nombre": nom, "precio": float(pre)})
                    # Actualizamos la vista de la caja si es necesario
                    self.logica_caja.actualizar_lista()
                    self.refrescar_tabla_orden()
                    vent_extra.destroy()
                else:
                    messagebox.showwarning("Atención", "Escribe el nombre y el precio.")
            except ValueError:
                messagebox.showerror("Error", "El precio debe ser un número.")

        tk.Button(vent_extra, text="AGREGAR A TICKET", bg="#2ECC71", fg="white", 
                  font=("Garamond", 11, "bold"), command=confirmar, pady=5).pack(pady=20)
        
    def agregar_primer_cliente_automatico(self):
        """Crea el primer cliente sin preguntar nombre para no interrumpir al iniciar."""
        self.contador_clientes += 1
        nombre = f"CLIENTE {self.contador_clientes}"
        
        self.clientes_activos[nombre] = []
        nueva_tab = tk.Frame(self.tabs, bg=C_FONDO_CREMA)
        self.tabs_clientes[nombre] = nueva_tab
        
        idx_config = self.tabs.index(self.tab_config_frame)
        self.tabs.insert(idx_config, nueva_tab, text=f" 🍽️ {nombre} ")
        
        self.dibujar_interfaz_cliente(nueva_tab, nombre)
        self.tabs.select(nueva_tab)
        self.cliente_actual = nombre
        self.refrescar_tabla_orden()

    def agregar_nuevo_cliente(self):
        # 1. Preguntamos el nombre o mesa inmediatamente
        # El initialvalue sugiere el siguiente número de cliente por si tienes prisa
        sugerencia = f"Cliente {self.contador_clientes + 1}"
        nombre_ingresado = simpledialog.askstring("Nuevo Cliente", 
                                                "¿Nombre del cliente o número de mesa?",
                                                initialvalue=sugerencia)

        # 2. Lógica de validación del nombre
        if nombre_ingresado and nombre_ingresado.strip() != "":
            # Si escribió algo, usamos ese nombre en mayúsculas
            nombre = nombre_ingresado.strip().upper()
        else:
            # Si canceló o dejó vacío, usamos el contador automático
            self.contador_clientes += 1
            nombre = f"CLIENTE {self.contador_clientes}"

        # 3. Registro en el estado del sistema (Lo que ya tenías)
        self.clientes_activos[nombre] = []
        nueva_tab = tk.Frame(self.tabs, bg=C_FONDO_CREMA)
        self.tabs_clientes[nombre] = nueva_tab
        
        # 4. Insertar la pestaña visualmente
        # Buscamos la posición antes de CONFIGURACIÓN para que siempre esté al final
        idx_config = self.tabs.index(self.tab_config_frame)
        self.tabs.insert(idx_config, nueva_tab, text=f" 🍽️ {nombre} ")
        
        # 5. Dibujar la interfaz y dar foco
        self.dibujar_interfaz_cliente(nueva_tab, nombre)
        self.tabs.select(nueva_tab)
        
        # 6. Actualizar el estado global y las otras vistas
        self.cliente_actual = nombre
        
        # Verificamos que logica_caja exista antes de actualizar (por seguridad)
        if hasattr(self, 'logica_caja'):
            self.logica_caja.actualizar_botones_clientes()
            
        self.refrescar_tabla_orden()

    def dibujar_interfaz_cliente(self, contenedor, nombre_c):
        """Dibuja la interfaz del cliente con un panel de acciones fijo a la derecha"""
        # Limpiar TODO el contenido previo del contenedor para evitar duplicados
        for widget in contenedor.winfo_children():
            widget.destroy()
        # --- 1. ENCABEZADO NARANJA COMPACTO ---
        f_header = tk.Frame(contenedor, bg=C_NARANJA_VIVO)
        f_header.pack(fill="x")

        # Título del Negocio (Izquierda - Tamaño moderado para que no estire el frame)
        tk.Label(f_header, 
                 text="LOS GUISOS", 
                 font=("Helvetica", 16, "bold"), 
                 bg=C_NARANJA_VIVO, 
                 fg="white").pack(side="left", padx=20, pady=5) 

        # Información de la Orden (Derecha - Alineada perfectamente)
        tk.Label(f_header, 
                 text=f"ORDEN PARA: {nombre_c}", 
                 font=("Helvetica", 14, "bold"), 
                 bg=C_NARANJA_VIVO, 
                 fg="white").pack(side="right", expand=True, padx=(0, 150), pady=5)

        # --- 2. CONTENEDOR MAESTRO (Divide Izquierda y Derecha) ---
        f_maestro = tk.Frame(contenedor, bg=C_FONDO_CREMA)
        f_maestro.pack(fill="both", expand=True)

        # --- 3. LADO DERECHO: PANEL DE ACCIONES Y VISUALIZADOR (Fijo) ---
        f_acciones = tk.Frame(f_maestro, bg=C_FONDO_CREMA, width=300, padx=20)
        f_acciones.pack(side="right", fill="y")

        tk.Label(f_acciones, text="🛒 MI ORDEN", font=("Garamond", 14, "bold"), 
                 bg=C_FONDO_CREMA, fg="#5D6D7E").pack(pady=(20, 5))

        # TABLA VISUALIZADORA
        self.tabla_orden = ttk.Treeview(f_acciones, columns=("Prod", "Cant", "Sub"), show="headings", height=12)
        self.tabla_orden.heading("Prod", text="PRODUCTO")
        self.tabla_orden.heading("Cant", text="CANT")
        self.tabla_orden.heading("Sub", text="SUBT")
        self.tabla_orden.column("Prod", width=110, anchor="w")
        self.tabla_orden.column("Cant", width=40, anchor="center")
        self.tabla_orden.column("Sub", width=60, anchor="e")
        self.tabla_orden.pack(pady=5)

        self.lbl_total_orden = tk.Label(f_acciones, text="TOTAL: $0.00", 
                                        font=("Garamond", 18, "bold"), fg="#C0392B", bg=C_FONDO_CREMA)
        self.lbl_total_orden.pack(pady=10)

        tk.Button(f_acciones, text="🖨️ IMPRIMIR COMANDA", font=("Garamond", 11, "bold"), 
                  bg="#D35400", fg="white", width=20, height=2, cursor="hand2",
                  command=self.imprimir_comanda_barra).pack(pady=5)

        tk.Frame(f_acciones, height=2, bd=1, relief="sunken", bg="#D5DBDB").pack(fill="x", pady=15)

        tk.Button(f_acciones, text="✨ PLATILLO EXTRA", font=("Garamond", 11, "bold"), 
                  bg="#16A085", fg="white", width=20, height=2, cursor="hand2",
                  command=lambda: self.abrir_popup_extra(nombre_c)).pack(pady=5)

        tk.Button(f_acciones, text="+ NUEVO CLIENTE", font=("Garamond", 11, "bold"), 
                  bg="#5499C7", fg="white", width=20, height=2, cursor="hand2",
                  command=self.agregar_nuevo_cliente).pack(pady=5)

        # --- 4. LADO IZQUIERDO: MENÚ CON SCROLL ---
        f_menu_scroll = tk.Frame(f_maestro, bg=C_FONDO_CREMA)
        f_menu_scroll.pack(side="left", fill="both", expand=True)

        can = tk.Canvas(f_menu_scroll, bg=C_FONDO_CREMA, highlightthickness=0)
        scr = ttk.Scrollbar(f_menu_scroll, command=can.yview)
        f_principal = tk.Frame(can, bg=C_FONDO_CREMA)
        
        can.create_window((0,0), window=f_principal, anchor="nw")
        can.configure(yscrollcommand=scr.set)
        can.pack(side="left", fill="both", expand=True)
        scr.pack(side="right", fill="y")

        # --- FUNCIONES DE APOYO ---
        def p(k): 
            datos = db_manager.obtener_datos_producto(k)
            return datos[0] if datos else "0.0"

        # NUEVA FUNCIÓN: Pausa el código hasta que el popup se cierre
        def abrir_y_esperar(func_popup, *args):
            vent = func_popup(self, *args)
            if vent:
                self.root.wait_window(vent)
                self.al_cambiar_pestana(None)
                self.refrescar_tabla_orden()

        est_btn = {'font': ("Garamond", 11, "bold"), 'width': 25, 'height': 2, 'relief': "flat", 'cursor': "hand2"}

        # --- SECCIÓN 1: DESAYUNOS ---
        lf_desayunos = tk.LabelFrame(f_principal, text=" 🍳 DESAYUNOS ", font=("Garamond", 14, "bold"), 
                                     bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
        lf_desayunos.pack(fill="x", pady=10, padx=30)
        f_btns_des = tk.Frame(lf_desayunos, bg=C_FONDO_CREMA)
        f_btns_des.pack()

        tk.Button(f_btns_des, text=f"HUEVOS AL GUSTO\n${p('Paquete Huevos')}", bg="#F9E79F", **est_btn,
                  command=lambda: abrir_y_esperar(popups.abrir_ventana_p, "Huevos al Gusto", 
                  ["Con Jamón", "Con Chorizo", "Con Salchicha", "Rancheros", "Divorciados", "A la Mexicana"], 
                  "Paquete Huevos", nombre_c)).grid(row=0, column=0, padx=10)

        tk.Button(f_btns_des, text=f"CHILAQUILES\n${p('Paquete Chilaquiles')}", bg="#F9E79F", **est_btn,
                  command=lambda: abrir_y_esperar(popups.abrir_ventana_chilaquiles, "Chilaquiles", 
                  ["Verdes", "Rojos"], "Paquete Chilaquiles",
                  {"Sin Proteina": 0,"Huevo": 10.0, "Pollo": 20.0, "Bistec": 30.0}, nombre_c)).grid(row=0, column=1, padx=10)

        tk.Button(f_btns_des, text=f"ENCHILADAS\n${p('Paquete Enchiladas')}", bg="#F9E79F", **est_btn,
                  command=lambda: abrir_y_esperar(popups.abrir_ventana_p, "Enchiladas", 
                  ["Verdes", "Rojas", "Suizas", "Mole"], "Paquete Enchiladas", nombre_c)).grid(row=0, column=2, padx=10)

        # --- SECCIÓN 2: COMIDA ---
        lf_com = tk.LabelFrame(f_principal, text=" 🍱 COMIDA ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
        lf_com.pack(fill="x", pady=10, padx=30)

        
        # Definimos las opciones para cada uno de los 3 desplegables
        # IMPORTANTE: Se pasan como una lista de listas
        opciones_tiempos = [
            ["Sopa", "Consomé"],                                     # Desplegable 1
            ["Arroz", "Pasta"],                                      # Desplegable 2
            [db_manager.obtener_nombre_guisado("Guisado 1"), db_manager.obtener_nombre_guisado("Guisado 2")] # Desplegable 3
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

       # --- SECCIÓN 3: LITROS (Actualización en tiempo real para Administración) ---
        lf_lit = tk.LabelFrame(f_principal, text=" ⚖️ LITROS Y MEDIOS ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
        lf_lit.pack(fill="x", pady=10, padx=30)

        # Frame superior para los Guisados (Centrados)
        f_guisados = tk.Frame(lf_lit, bg=C_FONDO_CREMA)
        f_guisados.pack(pady=5)

        # Botón Litro Guisado
        tk.Button(
            f_guisados, 
            text=f"LITRO GUISADO\n${p('Litro Guisado')}", 
            bg="#AED6F1", 
            **est_btn, 
            command=lambda: abrir_y_esperar(
                popups.abrir_ventana_p, 
                "Litro de Guisado", 
                [db_manager.obtener_nombre_guisado("Guisado 1"), db_manager.obtener_nombre_guisado("Guisado 2")], 
                "Litro Guisado", 
                nombre_c
            )
        ).pack(side="left", padx=10)

        # Botón Medio Guisado
        tk.Button(
            f_guisados, 
            text=f"MEDIO GUISADO\n${p('Medio Guisado')}", 
            bg="#AED6F1", 
            **est_btn, 
            command=lambda: abrir_y_esperar(
                popups.abrir_ventana_p, 
                "Medio de Guisado", 
                [db_manager.obtener_nombre_guisado("Guisado 1"), db_manager.obtener_nombre_guisado("Guisado 2")], 
                "Medio Guisado", 
                nombre_c
            )
        ).pack(side="left", padx=10)

        # Frame inferior para el resto (Sopa, Arroz, Pasta)
        f_b3 = tk.Frame(lf_lit, bg=C_FONDO_CREMA)
        f_b3.pack(pady=10)

        items_l_resto = [
            ("LITRO SOPA", "Litro Sopa"), ("MEDIO SOPA", "Medio Sopa"), 
            ("LITRO ARROZ", "Litro Arroz"), ("MEDIO ARROZ", "Medio Arroz"), 
            ("LITRO PASTA", "Litro Pasta"), ("MEDIO PASTA", "Medio Pasta")
        ]
        
        r, c = 0, 0
        for txt, key in items_l_resto:
            tk.Button(f_b3, text=f"{txt}\n${p(key)}", bg="#D4E6F1", **est_btn, 
                      command=lambda t=txt, k=key: abrir_y_esperar(popups.abrir_ventana_estandar, t, p(k), nombre_c)).grid(row=r, column=c, padx=10, pady=5)
            c += 1
            if c > 2:
                c = 0
                r += 1

        # --- SECCIONES DINÁMICAS (SNACKS, BEBIDAS, ADICIONALES) ---
        secciones = [("🍕 SNACKS", "SNACKS", "#D5F5E3"), ("🍹 BEBIDAS", "BEBIDAS", "#D6EAF8"), ("➕ ADICIONALES", "ADICIONALES", "#E8DAEF")]
        for titulo, codigo, color_btn in secciones:
            productos = db_manager.obtener_productos_por_categoria(codigo)
            if productos: 
                lf_dinamico = tk.LabelFrame(f_principal, text=f" {titulo} ", font=("Garamond", 14, "bold"), bg=C_FONDO_CREMA, fg="#5D6D7E", padx=20, pady=15)
                lf_dinamico.pack(fill="x", pady=10, padx=30)
                f_btns_din = tk.Frame(lf_dinamico, bg=C_FONDO_CREMA)
                f_btns_din.pack()
                cd, rd = 0, 0
                for nom_e, pre_e in productos:
                    tk.Button(f_btns_din, text=f"{nom_e}\n${pre_e}", bg=color_btn, **est_btn,
                              command=lambda n=nom_e, p=pre_e: abrir_y_esperar(popups.abrir_ventana_estandar, n, p, nombre_c)).grid(row=rd, column=cd, padx=10, pady=5)
                    cd += 1
                    if cd > 2: cd = 0; rd += 1


        # Finalizar configuración del Scroll
        f_principal.update_idletasks()
        can.config(scrollregion=can.bbox("all"))

    def al_cambiar_pestana(self, event):
        """Detecta cuando el usuario hace clic en otra pestana y actualiza el foco."""
        try:
            # 1. Obtener el indice de la pestana donde el usuario hizo clic
            pestana_index = self.tabs.index("current")
            nombre_pestana = self.tabs.tab(pestana_index, "text")
            
            # 2. Limpiamos emojis y espacios para obtener el ID real
            # Esto convierte " 🍽️ Cliente 8 " en "Cliente 8"
            nombre_limpio = nombre_pestana.replace("🍽️", "").strip()
            
            # 3. Validar si es un cliente activo
            if nombre_limpio in self.clientes_activos:
                # Actualizamos la variable global de la clase
                self.cliente_actual = nombre_limpio
                
                # 4. Forzar el refresco de la tabla derecha con los datos de ESTE cliente
                self.refrescar_tabla_orden()
            else:
                # Si es la pestana de CAJA o CONFIGURACION, limpiamos el cliente_actual
                # Esto evita que al agregar algo se guarde en el cliente anterior
                if "CAJA" in nombre_limpio:
                    self.cliente_actual = None
                    # Actualiza la vista de los botones en la pestana de Caja
                    if hasattr(self, 'logica_caja'):
                        self.logica_caja.actualizar_botones_clientes()
                        
        except Exception as e:
            print(f"Error al cambiar pestana: {e}")
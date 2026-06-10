import tkinter as tk
from tkinter import messagebox, simpledialog
from modulos.configuraciones import *
from modulos import impresor
import db_manager 

class VistaCaja:
    def __init__(self, master, frame):
        self.master = master
        self.frame = frame
        self.setup_ui()

    def setup_ui(self):
        # 1. Panel Izquierdo (ANCHO FIJO)
        self.f_izq = tk.Frame(self.frame, bg="#f0f0f0", width=250)
        self.f_izq.pack(side="left", fill="y")
        self.f_izq.pack_propagate(False) # Evita que el panel crezca o se mueva
        
        tk.Label(self.f_izq, text="CUENTAS ACTIVAS", font=("Garamond", 12, "bold"), bg="#f0f0f0").pack(pady=15)
        
        # --- CONFIGURACIÓN DEL SCROLL ---
        # El canvas mide 230 para dejar 20px libres para la barrita del scroll
        self.canvas_botones = tk.Canvas(self.f_izq, bg="#f0f0f0", highlightthickness=0, width=230)
        self.scrollbar_v = tk.Scrollbar(self.f_izq, orient="vertical", command=self.canvas_botones.yview)
        
        # Frame que contendrá los botones de los clientes
        self.scroll_botones = tk.Frame(self.canvas_botones, bg="#f0f0f0")

        # Vincular el scroll al movimiento del frame interior
        self.scroll_botones.bind(
            "<Configure>",
            lambda e: self.canvas_botones.configure(scrollregion=self.canvas_botones.bbox("all"))
        )

        # Crear la ventana dentro del canvas para el frame de botones
        self.canvas_botones.create_window((0, 0), window=self.scroll_botones, anchor="nw")
        self.canvas_botones.configure(yscrollcommand=self.scrollbar_v.set)

        # Empaquetar Scrollbar y Canvas (dentro del f_izq de 250px)
        self.scrollbar_v.pack(side="right", fill="y")
        self.canvas_botones.pack(side="left", fill="both", expand=True)
        # ---------------------------------

        # 2. Panel Derecho (DETALLES Y COBRO)
        self.f_der = tk.Frame(self.frame, bg="white")
        self.f_der.pack(side="right", fill="both", expand=True, padx=20, pady=10)
        
        self.lbl_titulo = tk.Label(self.f_der, text="Seleccione un cliente", 
                                   font=("Garamond", 18, "bold"), bg="white", fg=C_NARANJA_VIVO)
        self.lbl_titulo.pack(pady=10)

        self.lista_caja = tk.Listbox(self.f_der, font=("Courier", 12), bg="#FCF3CF", height=15, relief="flat")
        self.lista_caja.pack(fill="both", expand=True, pady=10)

        self.lbl_total = tk.Label(self.f_der, text="TOTAL: $0.0", 
                                  font=("Garamond", 32, "bold"), bg="white", fg=C_NARANJA_VIVO)
        self.lbl_total.pack(pady=10)

        # Botón Finalizar
        tk.Button(self.f_der, text="FINALIZAR Y COBRAR (F5)", font=T_BOTONES, bg="#2ECC71", fg="white", 
                  command=self.cobrar_cuenta, height=2).pack(fill="x", pady=10)
        
        # Botón Actualizar desde Barra
        tk.Button(self.f_der, text="🔄 ACTUALIZAR DESDE BARRA", font=("Garamond", 12, "bold"), 
                  bg="#3498DB", fg="white", command=self.importar_pedidos_barra).pack(fill="x", pady=5)
        
    def importar_pedidos_barra(self):
        """Lee la USB y trae los pedidos nuevos de la barra a la pantalla de caja."""
        import db_manager
        
        # 1. Traer datos de la base de datos
        pedidos_nuevos = db_manager.obtener_comandas_pendientes()
        
        if not pedidos_nuevos:
            messagebox.showinfo("Caja", "No hay pedidos nuevos en la Barra.")
            return

        # 2. Procesar cada pedido encontrado
        for nombre, lista_productos in pedidos_nuevos.items():
            # Si el cliente no existe en la memoria actual de la caja, lo agregamos
            if nombre not in self.master.clientes_activos:
                # Guardamos la lista desglosada
                self.master.clientes_activos[nombre] = lista_productos
                
                # MARCAR COMO LEÍDO en la base de datos para que no se duplique
                db_manager.eliminar_comanda_leida(nombre)

        # 3. Actualizar la interfaz visual
        self.actualizar_botones_clientes()
        
        # 4. Seleccionar automáticamente el último pedido cargado para mostrarlo
        try:
            ultimo_nombre = list(pedidos_nuevos.keys())[-1]
            self.seleccionar_cliente(ultimo_nombre)
        except Exception as e:
            print(f"Error al seleccionar cliente: {e}")
        
        messagebox.showinfo("Éxito", "Pedidos de la Barra cargados correctamente.")

    def actualizar_botones_clientes(self):
        for w in self.scroll_botones.winfo_children(): w.destroy()
        for nombre in self.master.clientes_activos.keys():
            col = "#D4AC0D" if nombre == self.master.cliente_actual else "#F1C40F"
            btn = tk.Button(self.scroll_botones, text=nombre, font=("Garamond", 11, "bold"), bg=col, width=22, pady=8, command=lambda n=nombre: self.seleccionar_cliente(n))
            btn.pack(pady=3, padx=10)
        self.scroll_botones.update_idletasks()
        self.canvas_botones.configure(scrollregion=self.canvas_botones.bbox("all"))

    def seleccionar_cliente(self, nombre):
        self.master.cliente_actual = nombre
        self.lbl_titulo.config(text=f"DETALLE: {nombre}")
        self.actualizar_lista()
        self.actualizar_botones_clientes()

    def actualizar_lista(self):
        """Limpia la lista visual, desglosa los productos y calcula el total real."""
        self.lista_caja.delete(0, tk.END)
        total = 0.0
        import json
        
        # 1. Obtener los productos del cliente actual
        productos = self.master.clientes_activos.get(self.master.cliente_actual, [])
        
        # 2. Convertir de JSON a Lista si es necesario (Datos de la Barra)
        if isinstance(productos, str) and productos.startswith("["):
            try:
                productos = json.loads(productos)
            except Exception as e:
                print(f"Error decodificando JSON: {e}")

        # 3. Asegurar que 'productos' sea una lista iterable
        if not isinstance(productos, list):
            # Si es un solo producto que no viene en lista, lo metemos en una
            productos = [productos]

        # 4. Recorrer y mostrar cada producto
        for item in productos:
            nombre = "Producto"
            precio = 0.0

            try:
                # Caso A: Es una lista o tupla [nombre, precio]
                if isinstance(item, (list, tuple)):
                    nombre = item[0]
                    precio = item[1]
                
                # Caso B: Es un diccionario (Platillo Extra o Formato JSON)
                elif isinstance(item, dict):
                    nombre = item.get("nombre", "Extra")
                    precio = item.get("precio", 0.0)
                
                # Caso C: Es texto plano (Fallback por seguridad)
                else:
                    self.lista_caja.insert(tk.END, str(item))
                    continue

                # Convertir precio a número y sumar
                p_float = float(precio)
                
                # Insertar en la Listbox con formato profesional (Alineado)
                # {:25} da espacio al nombre, {:>8.2f} alinea el precio a la derecha
                linea = f"{nombre:25} ${p_float:>8.2f}"
                self.lista_caja.insert(tk.END, linea)
                total += p_float

            except Exception as e:
                print(f"Error procesando item {item}: {e}")
                continue
            
        # 5. Actualizar la etiqueta del total en la interfaz
        self.lbl_total.config(text=f"TOTAL: ${total:.2f}")

    def cobrar_cuenta(self):
        cliente = self.master.cliente_actual
        if not cliente or not self.master.clientes_activos.get(cliente):
            messagebox.showwarning("Caja", "La cuenta está vacía.")
            return
        
        productos = self.master.clientes_activos[cliente]
        
        # 1. Calcular el total (Validando si es diccionario o tupla)
        total = 0
        for item in productos:
            if isinstance(item, dict): 
                total += item.get("precio", 0)
            else: 
                total += item[1]

        # 2. Pedir el pago
        pago = simpledialog.askfloat("Cobrar", f"Total: ${total:.2f}\n¿Con cuánto pagan?")
        
        if pago is not None and pago >= total:
            cambio = pago - total
            
            # 3. Registro para Base de Datos (Corte de Caja)
            try:
                import db_manager
                # Creamos el resumen de productos en una sola línea
                resumen_productos = ", ".join([item.get("nombre") if isinstance(item, dict) else item[0] for item in productos])
                db_manager.registrar_venta(cliente, resumen_productos, pago, cambio, total)
            except Exception as e:
                print(f"Error al registrar en BD: {e}")

            # 4. PREGUNTA DE IMPRESIÓN (El agregado que querías)
            respuesta_imprimir = messagebox.askyesno("Imprimir", "¿Deseas imprimir el ticket de venta?")
            
            if respuesta_imprimir:
                try:
                    from modulos import impresor 
                    impresor.imprimir_ticket(cliente, productos, total, pago, cambio)
                except Exception as e:
                    messagebox.showerror("Error Ticket", f"No se pudo imprimir: {e}")
            
            # --- 5. Mensaje final y Limpieza de Interfaz ---
            messagebox.showinfo("Venta Exitosa", f"Cambio: ${cambio:.2f}")
            
            # Borrar de la memoria de clientes activos (Lo que quita el nombre de la lista)
            if cliente in self.master.clientes_activos:
                del self.master.clientes_activos[cliente]
            
            # Borrar la pestaña SOLO SI EXISTE (Evita el KeyError)
            if hasattr(self.master, 'tabs_clientes') and cliente in self.master.tabs_clientes:
                frame_a_quitar = self.master.tabs_clientes[cliente]
                self.master.tabs.forget(frame_a_quitar)
                del self.master.tabs_clientes[cliente]

            # Limpiar la selección actual para que no se quede trabado el nombre anterior
            self.master.cliente_actual = ""
            self.lista_caja.delete(0, tk.END)
            self.lbl_titulo.config(text="Seleccione un cliente")
            self.lbl_total.config(text="TOTAL: $0.00")

            # --- 6. Manejo de la interfaz después de cobrar ---
            # Si ya no quedan clientes en el diccionario de activos
            if not self.master.clientes_activos: 
                # Si tienes el método para agregar uno nuevo, lo usamos
                if hasattr(self.master, 'agregar_nuevo_cliente'):
                    self.master.agregar_nuevo_cliente()
                # Refrescamos los botones para que la lista izquierda quede vacía
                self.actualizar_botones_clientes()
            else: 
                # Si aún quedan otros clientes, actualizamos la lista y seleccionamos el primero disponible
                self.actualizar_botones_clientes()
                siguiente_cliente = list(self.master.clientes_activos.keys())[0]
                self.seleccionar_cliente(siguiente_cliente)
            
            # Refrescar la tabla de la derecha si existe el método
            if hasattr(self.master, 'refrescar_tabla_orden'):
                self.master.refrescar_tabla_orden()
import tkinter as tk
from tkinter import ttk
import db_manager  # <--- ESTO QUITA EL AMARILLO DE db_manager

# Agrega estas constantes para que el archivo sepa qué colores usar
C_FONDO_CREMA = "#FEF9E7"  # O el código que estés usando
C_NARANJA_VIVO = "#E67E22"

class ConstructorMenu:
    def __init__(self, parent_app):
        self.app = parent_app  # Referencia a tu VentanaAdmin para usar sus funciones

    def dibujar_menu(self, contenedor, nombre_c, db_manager):
        # Limpiar el contenedor antes de redibujar (por si se agregaron cosas en configuración)
        for widget in contenedor.winfo_children():
            widget.destroy()

        # 1. Obtener productos agrupados desde la DB
        # Esta función debe devolver un diccionario: {'DESAYUNOS': [(nom, pre), ...], 'SNACKS': [...]}
        productos_por_cat = db_manager.obtener_productos_agrupados()

        if not productos_por_cat:
            tk.Label(contenedor, text="No hay productos configurados.", 
                     font=("Garamond", 12), bg="#FEF9E7").pack(pady=20)
            return

        # Estilo base para los botones
        est_btn = {'font': ("Garamond", 10, "bold"), 'width': 22, 'height': 2, 'relief': "raised", 'cursor': "hand2"}

        # 2. Iterar sobre cada categoría y crear sus apartados
        for categoria, items in productos_por_cat.items():
            lf = tk.LabelFrame(contenedor, text=f" {categoria} ", font=("Garamond", 14, "bold"), 
                               bg="#FEF9E7", fg="#5D6D7E", padx=10, pady=10)
            lf.pack(fill="x", pady=10, padx=20)

            f_botones = tk.Frame(lf, bg="#FEF9E7")
            f_botones.pack()

            for i, (nombre, precio) in enumerate(items):
                # Color dinámico simple: Desayunos amarillos, el resto azul claro
                color = "#F9E79F" if "DESAYUNO" in categoria.upper() else "#AED6F1"
                
                # Botón con comando dinámico
                btn = tk.Button(
                    f_botones, 
                    text=f"{nombre}\n${precio}", 
                    bg=color, 
                    **est_btn,
                    command=lambda n=nombre, p=precio: self.app.agregar_al_ticket(nombre_c, n, p)
                )
                btn.grid(row=i//3, column=i%3, padx=5, pady=5)
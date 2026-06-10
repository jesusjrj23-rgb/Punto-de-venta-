import tkinter as tk
from tkinter import messagebox

def abrir_ventana_seleccion(root, nombre, precio, callback_ticket):
    """
    root: La ventana principal (self.root)
    nombre: Nombre del producto
    precio: Precio del producto
    callback_ticket: La función que realmente escribe en el ticket (self.agregar_al_ticket_final)
    """
    ventana_prod = tk.Toplevel(root)
    ventana_prod.title(f"Añadir {nombre}")
    ventana_prod.geometry("400x550")
    ventana_prod.configure(bg="white")
    ventana_prod.resizable(False, False)
    ventana_prod.grab_set() # Bloquea la ventana de atrás hasta cerrar esta

    # Encabezado Naranja
    tk.Label(ventana_prod, text=nombre.upper(), font=("Garamond", 22, "bold"), 
             bg="#D35400", fg="white", pady=20).pack(fill="x")

    # Cuerpo de la ventana
    tk.Label(ventana_prod, text="\nSeleccione la cantidad:", font=("Garamond", 14), 
             bg="white").pack()
    
    # Selector de cantidad
    spin_cant = tk.Spinbox(ventana_prod, from_=1, to=20, width=5, 
                           font=("Garamond", 16, "bold"), justify="center")
    spin_cant.pack(pady=10)

    # Label dinámico de total
    lbl_total = tk.Label(ventana_prod, text=f"Total: ${precio}", 
                         font=("Garamond", 24, "bold"), bg="white", fg="#2ECC71")
    lbl_total.pack(pady=40)

    # Actualizar total cuando cambie el spinbox
    def actualizar_total(*args):
        try:
            c = int(spin_cant.get())
            lbl_total.config(text=f"Total: ${precio * c}")
        except: pass
    
    spin_cant.config(command=actualizar_total)

    # Función para el botón de confirmar
    def confirmar():
        try:
            cant = int(spin_cant.get())
            total_calculado = precio * cant
            # Llamamos a la función de la ventana principal
            callback_ticket(nombre, cant, total_calculado)
            ventana_prod.destroy()
        except ValueError:
            messagebox.showerror("Error", "Cantidad no válida")

    # Botón Añadir (Verde)
    tk.Button(ventana_prod, text="AÑADIR AL TICKET", font=("Garamond", 14, "bold"),
              bg="#2ECC71", fg="white", width=20, height=2, cursor="hand2",
              command=confirmar).pack(pady=20)
import tkinter as tk
from tkinter import messagebox, ttk
import db_manager # type: ignore
from gui_admin import VentanaAdmin
from gui_barra import VentanaBarra

# --- CONFIGURACIÓN ESTÉTICA ---
C_NARANJA_VIVO = "#E67E22"
C_VERDE_BOTON = "#2ECC71"
C_FONDO = "#F4F6F7"
T_TITULO = ("Garamond", 22, "bold")
T_LABELS = ("Garamond", 11)

class RegistroApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Acceso - Los Guisos")
        
        # Tamaño pequeño y fijo para el login (como pediste)
        self.root.geometry("450x550")
        self.root.resizable(False, False)
        self.root.configure(bg=C_FONDO)
        
        db_manager.inicializar_db()
        self.pantalla_login()

    def pantalla_login(self):
        self.limpiar_ventana()
        
        # Contenedor central
        main_frame = tk.Frame(self.root, bg="white", padx=40, pady=40, relief="flat")
        main_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(main_frame, text="LOS GUISOS", font=T_TITULO, 
                 bg="white", fg=C_NARANJA_VIVO).pack(pady=(0, 20))

        # Campos
        tk.Label(main_frame, text="Usuario", font=T_LABELS, bg="white").pack(anchor="w")
        self.ent_user = tk.Entry(main_frame, font=("Arial", 12), bd=0, bg="#EBEDEF", width=30)
        self.ent_user.pack(pady=(5, 15), ipady=6)

        tk.Label(main_frame, text="PIN (6 dígitos)", font=T_LABELS, bg="white").pack(anchor="w")
        self.ent_pin = tk.Entry(main_frame, font=("Arial", 12), bd=0, bg="#EBEDEF", width=30, show="*")
        self.ent_pin.pack(pady=(5, 25), ipady=6)

        # Botón Entrar
        btn_entrar = tk.Button(main_frame, text="ENTRAR", font=("Garamond", 13, "bold"),
                               bg=C_VERDE_BOTON, fg="white", relief="flat", width=22,
                               command=self.login, cursor="hand2")
        btn_entrar.pack(ipady=8)

        # Registro
        tk.Button(main_frame, text="¿No tienes cuenta? Regístrate", font=("Garamond", 10),
                  bg="white", fg="#2980B9", bd=0, cursor="hand2", 
                  command=self.pantalla_registro).pack(pady=(20, 0))

    def pantalla_registro(self):
        self.limpiar_ventana()
        
        main_frame = tk.Frame(self.root, bg="white", padx=40, pady=30, relief="flat")
        main_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(main_frame, text="NUEVO USUARIO", font=T_TITULO, 
                 bg="white", fg=C_NARANJA_VIVO).pack(pady=(0, 20))

        # Campos simplificados (Sin Nombre)
        tk.Label(main_frame, text="Usuario", font=T_LABELS, bg="white").pack(anchor="w")
        self.reg_user = tk.Entry(main_frame, font=("Arial", 12), bd=0, bg="#EBEDEF", width=30)
        self.reg_user.pack(pady=(5, 15), ipady=6)

        tk.Label(main_frame, text="PIN (6 números)", font=T_LABELS, bg="white").pack(anchor="w")
        self.reg_pin = tk.Entry(main_frame, font=("Arial", 12), bd=0, bg="#EBEDEF", width=30, show="*")
        self.reg_pin.pack(pady=(5, 15), ipady=6)

        tk.Label(main_frame, text="Rol del usuario", font=T_LABELS, bg="white").pack(anchor="w")
        self.combo_rol = ttk.Combobox(main_frame, values=["administrador", "barra"], 
                                      state="readonly", font=("Arial", 11))
        self.combo_rol.pack(pady=(5, 25), fill="x", ipady=4)

        # Botones
        tk.Button(main_frame, text="GUARDAR", font=("Garamond", 13, "bold"),
                  bg=C_VERDE_BOTON, fg="white", relief="flat", width=22,
                  command=self.guardar_datos, cursor="hand2").pack(ipady=8)

        tk.Button(main_frame, text="← Volver", font=("Garamond", 10),
                  bg="white", fg="#7F8C8D", bd=0, cursor="hand2", 
                  command=self.pantalla_login).pack(pady=(15, 0))

    def login(self):
        user = self.ent_user.get()
        pin = self.ent_pin.get()
        rol = db_manager.validar_usuario(user, pin)
        
        if rol:
            self.abrir_ventana(VentanaAdmin if rol == "administrador" else VentanaBarra)
        else:
            messagebox.showerror("Error", "Usuario o PIN incorrectos")

    def guardar_datos(self):
        user = self.reg_user.get()
        pin = self.reg_pin.get()
        rol = self.combo_rol.get()

        if len(pin) == 6 and pin.isdigit() and user and rol:
            if db_manager.registrar_usuario(user, pin, rol):
                messagebox.showinfo("Éxito", "Usuario registrado correctamente")
                self.pantalla_login()
            else:
                messagebox.showerror("Error", "El usuario ya existe")
        else:
            messagebox.showwarning("Atención", "Llena todos los campos correctamente")

    def abrir_ventana(self, clase_ventana):
        self.root.withdraw()
        nueva_ventana = tk.Toplevel(self.root)
        clase_ventana(nueva_ventana)
        nueva_ventana.protocol("WM_DELETE_WINDOW", self.root.quit)

    def limpiar_ventana(self):
        for widget in self.root.winfo_children():
            widget.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = RegistroApp(root)
    root.mainloop()
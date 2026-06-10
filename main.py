import tkinter as tk
import db_manager # type: ignore
from registro import RegistroApp

def arrancar_sistema():
    # Inicializamos la DB antes que cualquier otra cosa
    db_manager.inicializar_db()
    
    root = tk.Tk()
    app = RegistroApp(root)
    root.mainloop()

if __name__ == "__main__":
    arrancar_sistema()
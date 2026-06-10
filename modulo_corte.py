import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import os
import db_manager 

class VistaCorte:
    def __init__(self, master, frame):
        self.master = master
        self.frame = frame
        self.setup_ui()

    def setup_ui(self):
        # Limpiar frame
        for widget in self.frame.winfo_children():
            widget.destroy()

        # Título Estilizado
        tk.Label(self.frame, text="📊 CORTE DE CAJA DIARIO", 
                 font=("Garamond", 24, "bold"), bg="#F4F6F7").pack(pady=20)

        # Contenedor Superior (Entradas y Botón)
        f_top = tk.Frame(self.frame, bg="#F4F6F7")
        f_top.pack(fill="x", padx=50)

        # Recuadro de Salidas
        f_salidas = tk.LabelFrame(f_top, text=" Salidas / Gastos ", font=("Garamond", 12), bg="#F4F6F7")
        f_salidas.pack(side="left", padx=10)
        
        tk.Label(f_salidas, text="Monto $: ", bg="#F4F6F7").pack(side="left", padx=5)
        self.ent_salidas = tk.Entry(f_salidas, width=15, font=("Arial", 12))
        self.ent_salidas.insert(0, "0.0")
        self.ent_salidas.pack(side="left", padx=10, pady=10)

        # Botón Generar
        tk.Button(f_top, text="GENERAR CORTE", font=("Garamond", 12, "bold"), 
                  bg="#3498DB", fg="white", width=20, height=2, command=self.cargar_datos_dia).pack(side="right", padx=10)

        # Tabla tipo Excel
        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Garamond", 11, "bold"))
        
        self.tabla = ttk.Treeview(self.frame, columns=("Cli", "Det", "Pag", "Cam", "Tot"), show="headings")
        self.tabla.heading("Cli", text="CLIENTE")
        self.tabla.heading("Det", text="DETALLE DE COMPRA")
        self.tabla.heading("Pag", text="PAGÓ CON")
        self.tabla.heading("Cam", text="CAMBIO")
        self.tabla.heading("Tot", text="TOTAL")
        
        # Ajustar anchos
        self.tabla.column("Cli", width=150)
        self.tabla.column("Det", width=350)
        self.tabla.column("Pag", width=100, anchor="center")
        self.tabla.column("Cam", width=100, anchor="center")
        self.tabla.column("Tot", width=100, anchor="center")
        self.tabla.pack(fill="both", expand=True, padx=50, pady=20)

        # Resumen Final En Pantalla
        self.lbl_resumen = tk.Label(self.frame, text="TOTAL VENTAS: $0.00 | SALIDAS: $0.00 | NETO: $0.00", 
                                    font=("Garamond", 16, "bold"), fg="#2C3E50", bg="#F4F6F7")
        self.lbl_resumen.pack(pady=10)

        # Botón Exportar
        tk.Button(self.frame, text="📥 EXPORTAR A EXCEL (HISTÓRICO)", font=("Garamond", 12, "bold"), 
                  bg="#27AE60", fg="white", width=35, height=2, command=self.exportar_excel).pack(pady=20)

    def cargar_datos_dia(self):
        # Limpiar tabla visual
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        # datetime lee la fecha del reloj de tu computadora automáticamente
        fecha_hoy = datetime.now().strftime("%Y-%m-%d")
        ventas = db_manager.obtener_ventas_del_dia(fecha_hoy)
        
        total_ventas = 0
        for v in ventas:
            self.tabla.insert("", "end", values=v)
            total_ventas += v[4]

        try:
            salidas = float(self.ent_salidas.get())
        except:
            salidas = 0.0
            self.ent_salidas.delete(0, tk.END)
            self.ent_salidas.insert(0, "0.0")

        neto = total_ventas - salidas
        self.lbl_resumen.config(text=f"TOTAL VENTAS: ${total_ventas:.2f} | SALIDAS: ${salidas:.2f} | NETO: ${neto:.2f}")
        self.datos_cache = ventas # Guardamos en memoria solo las ventas filtradas de hoy

    def exportar_excel(self):
        if not hasattr(self, 'datos_cache') or not self.datos_cache:
            messagebox.showwarning("Aviso", "No hay datos cargados. Presiona 'GENERAR CORTE' primero.")
            return

        archivo = "Corte_Caja_General.xlsx"
        fecha_hoy = datetime.now().strftime("%Y-%m-%d")
        
        try:
            # 1. SI EL ARCHIVO YA EXISTE, LO ABRIMOS; SI NO, CREAMOS UNO NUEVO
            if os.path.exists(archivo):
                wb = openpyxl.load_workbook(archivo)
                # Si ya existe una hoja con la fecha de hoy, la eliminamos para no encimar datos
                if fecha_hoy in wb.sheetnames:
                    del wb[fecha_hoy]
                ws = wb.create_sheet(title=fecha_hoy)
            else:
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = fecha_hoy

            # Forzar a que se vean las líneas de división de Excel
            ws.views.sheetView[0].showGridLines = True

            # 2. CONFIGURACIÓN DE ESTILOS (IGUALES A TU IMAGEN)
            fuente_titulo = Font(name="Calibri", size=14, bold=True, color="FF0000") # Rojo Bold
            relleno_titulo = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid") # Amarillo Huevo
            
            fuente_cabecera = Font(name="Calibri", size=11, bold=True, color="000000")
            relleno_cabeceras = PatternFill(start_color="8FAADC", end_color="8FAADC", fill_type="solid") # Azul Acero
            
            fuente_datos = Font(name="Calibri", size=11)
            relleno_datos = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid") # Azul/Grisáceo Suave
            
            delgado = Side(border_style="thin", color="000000")
            borde_celda = Border(left=delgado, right=delgado, top=delgado, bottom=delgado)

            # 3. FILA 1: ARMAR TEXTO DEL TITULO (VENTAS DIA MIERCOLES 6 DE MAYO...)
            dias_semana = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"]
            meses = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
            
            ahora = datetime.now()
            dia_nombre = dias_semana[ahora.weekday()]
            mes_nombre = meses[ahora.month - 1]
            titulo_texto = f"VENTAS DIA  {dia_nombre} {ahora.day} DE {mes_nombre} DE {ahora.year}"

            ws.merge_cells("A1:E1")
            ws["A1"] = titulo_texto
            ws["A1"].font = fuente_titulo
            ws["A1"].fill = relleno_titulo
            ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
            ws.row_dimensions[1].height = 28

            # Aplicar bordes al bloque del título
            for col in range(1, 6):
                ws.cell(row=1, column=col).border = Border(left=delgado if col==1 else None, right=delgado if col==5 else None, top=delgado, bottom=delgado)

            # 4. FILA 2: CABECERAS DE LA TABLA
            cabeceras = ["Cliente", "Detalle", "Pago Con", "Cambio", "Total"]
            for col_idx, cab in enumerate(cabeceras, 1):
                cell = ws.cell(row=2, column=col_idx, value=cab)
                cell.font = fuente_cabecera
                cell.fill = relleno_cabeceras
                cell.border = borde_celda
                cell.alignment = Alignment(horizontal="left" if col_idx <= 2 else "right", vertical="center")
            ws.row_dimensions[2].height = 20

            # 5. FILAS DE DATOS DE COMPRA
            row_idx = 3
            total_ventas = 0.0
            
            for venta in self.datos_cache:
                cliente, detalle, pago_con, cambio, total = venta
                total_ventas += float(total)
                
                valores_fila = [cliente, detalle, float(pago_con), float(cambio), float(total)]
                
                for col_idx, val in enumerate(valores_fila, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=val)
                    cell.font = fuente_datos
                    cell.fill = relleno_datos
                    cell.border = borde_celda
                    cell.alignment = Alignment(horizontal="left" if col_idx <= 2 else "right", vertical="center")
                ws.row_dimensions[row_idx].height = 20
                row_idx += 1

            # 6. FILAS DE CIERRE (TOTALES, SALIDAS, NETO)
            try:
                salidas = float(self.ent_salidas.get())
            except:
                salidas = 0.0
                
            neto_caja = total_ventas - salidas

            filas_finales = [
                ("TOTAL VENTAS:", total_ventas),
                ("SALIDAS:", salidas),
                ("NETO CAJA:", neto_caja)
            ]

            for etiqueta, valor in filas_finales:
                # Estructurar celdas vacías de la izquierda para mantener la cuadrícula
                for col in range(1, 4):
                    c = ws.cell(row=row_idx, column=col)
                    c.fill = relleno_datos
                    c.border = Border(left=delgado if col==1 else None, top=delgado, bottom=delgado)
                    
                # Celda con el nombre del totalizador
                cell_etiq = ws.cell(row=row_idx, column=4, value=etiqueta)
                cell_etiq.font = fuente_cabecera
                cell_etiq.fill = relleno_datos
                cell_etiq.border = Border(top=delgado, bottom=delgado, right=delgado)
                cell_etiq.alignment = Alignment(horizontal="right", vertical="center")
                
                # Celda con el valor numérico
                cell_val = ws.cell(row=row_idx, column=5, value=valor)
                cell_val.font = fuente_cabecera
                cell_val.fill = relleno_datos
                cell_val.border = borde_celda
                cell_val.alignment = Alignment(horizontal="right", vertical="center")
                
                ws.row_dimensions[row_idx].height = 20
                row_idx += 1

            # 7. AJUSTE DE ANCHOS DE COLUMNA
            ws.column_dimensions['A'].width = 15 # Cliente
            ws.column_dimensions['B'].width = 65 # Detalle amplio para los guisados
            ws.column_dimensions['C'].width = 14 # Pago Con
            ws.column_dimensions['D'].width = 18 # Cambio / Etiquetas
            ws.column_dimensions['E'].width = 15 # Totales

            # Guardar cambios
            wb.save(archivo)
            messagebox.showinfo("Éxito", f"Corte del día guardado en:\n{archivo}\n\nHoja creada: {fecha_hoy}")
            
        except Exception as e:
            messagebox.showerror("Error de Permisos", f"No se pudo guardar el archivo.\n\nSI TIENES EL EXCEL ABIERTO, CIÉRRALO Y VUELVE A INTENTAR.\n\nDetalle: {e}")
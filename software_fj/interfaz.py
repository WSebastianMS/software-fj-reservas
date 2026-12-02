"""Ventana de reservas. Todas las operaciones pasan por el mismo Sistema que el menú."""

import tkinter as tk
from tkinter import ttk

from .errores import DatoInvalido, ErrorGestion
from .gestion import LOG, Sistema
from .modelos import Equipo, Sala


def pesos(valor):
    return "$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


class Ventana:
    def __init__(self, raiz):
        self.sistema = Sistema()
        raiz.title("Software FJ | Reservas")
        raiz.geometry("860x650")
        raiz.minsize(720, 590)
        panel = ttk.Frame(raiz, padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Software FJ", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        self.pestanas = ttk.Notebook(panel)
        self.pestanas.pack(fill="both", expand=True, pady=12)
        self.mensaje = tk.StringVar(value="Registra un cliente y un servicio para crear la primera reserva.")
        self.aviso = ttk.Label(panel, textvariable=self.mensaje, wraplength=680)
        self.aviso.pack(fill="x")
        self._clientes()
        self._servicios()
        self._reservas()

    def _pagina(self, nombre):
        pagina = ttk.Frame(self.pestanas, padding=12)
        self.pestanas.add(pagina, text=nombre)
        formulario = ttk.Frame(pagina)
        formulario.pack(anchor="w", fill="x")
        return pagina, formulario

    @staticmethod
    def _campo(formulario, fila, titulo, *, inicial="", opciones=None):
        etiqueta = ttk.Label(formulario, text=titulo)
        etiqueta.grid(row=fila, column=0, sticky="w", padx=(0, 12), pady=2)
        if opciones is None:
            campo = ttk.Entry(formulario, width=29)
            campo.insert(0, inicial)
        else:
            campo = ttk.Combobox(formulario, values=opciones, state="readonly", width=27)
            campo.set(inicial)
        campo.grid(row=fila, column=1, sticky="w", pady=2)
        return campo, etiqueta

    @staticmethod
    def _lista(pagina, columnas):
        marco = ttk.Frame(pagina)
        marco.pack(fill="both", expand=True, pady=(8, 0))
        tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings",
                             selectmode="browse", height=5)
        barra = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=barra.set)
        for titulo, ancho in columnas:
            tabla.heading(titulo, text=titulo)
            tabla.column(titulo, width=ancho, minwidth=50)
        tabla.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        return tabla

    def _boton(self, marco, titulo, accion):
        boton = ttk.Button(marco, text=titulo, command=lambda: self._ejecutar(accion))
        boton.pack(side="left", padx=(0, 6))
        return boton

    def _ejecutar(self, accion):
        try:
            mensaje = accion()
        except ErrorGestion as error:
            self.aviso.configure(foreground="#8a291e")
            self.mensaje.set(str(error))
        except Exception:
            LOG.exception("Error en la ventana de reservas")
            self.aviso.configure(foreground="#8a291e")
            self.mensaje.set("No se pudo completar la operación. Consulta el archivo de eventos.")
        else:
            self.aviso.configure(foreground="#155642")
            self.mensaje.set(mensaje)

    def _clientes(self):
        pagina, form = self._pagina("Clientes")
        self.codigo_cliente, _ = self._campo(form, 0, "Código del cliente")
        self.nombre, _ = self._campo(form, 1, "Nombre")
        self.correo, _ = self._campo(form, 2, "Correo")
        botones = ttk.Frame(pagina)
        botones.pack(anchor="w", pady=6)
        self._boton(botones, "Registrar cliente", self.registrar_cliente)
        self.tabla_clientes = self._lista(pagina, [("Código", 100), ("Nombre", 220), ("Correo", 240)])

    def registrar_cliente(self):
        c = self.sistema.registrar_cliente(self.codigo_cliente.get(), self.nombre.get(), self.correo.get())
        self.tabla_clientes.insert("", "end", values=(c.identificador, c.nombre, c.correo))
        self.cliente["values"] = [x.identificador for x in self.sistema.clientes]
        self.cliente.set(c.identificador)
        return f"Cliente registrado: {c.nombre}."

    def _servicios(self):
        pagina, form = self._pagina("Servicios")
        self.tipo, _ = self._campo(form, 0, "Tipo", inicial="Sala", opciones=("Sala", "Equipo", "Asesoría"))
        self.codigo_servicio, _ = self._campo(form, 1, "Código del servicio")
        self.tarifa, _ = self._campo(form, 2, "Tarifa por hora (COP)")
        self.limite, self.etiqueta_limite = self._campo(form, 3, "Aforo de la sala")
        titulos = {"Sala": "Aforo de la sala", "Equipo": "Unidades del lote", "Asesoría": "Horas máximas por sesión"}
        self.tipo.bind("<<ComboboxSelected>>", lambda _: self.etiqueta_limite.configure(text=titulos[self.tipo.get()]))
        botones = ttk.Frame(pagina)
        botones.pack(anchor="w", pady=6)
        self._boton(botones, "Crear servicio", self.crear_servicio)
        self.tabla_servicios = self._lista(pagina, [("Código", 100), ("Detalle del servicio", 540)])

    def crear_servicio(self):
        s = self.sistema.crear_servicio(self.tipo.get(), self.codigo_servicio.get(), self.tarifa.get(), self.limite.get())
        self.tabla_servicios.insert("", "end", values=(s.identificador, s.describir()))
        self.servicio["values"] = [x.identificador for x in self.sistema.servicios]
        self.servicio.set(s.identificador)
        self._unidad()
        return f"Servicio registrado: {s.identificador}."

    def _reservas(self):
        pagina, form = self._pagina("Reservas")
        self.codigo_reserva, _ = self._campo(form, 0, "Código de la nueva reserva")
        self.cliente, _ = self._campo(form, 1, "Cliente", opciones=())
        self.servicio, _ = self._campo(form, 2, "Servicio", opciones=())
        self.horas, _ = self._campo(form, 3, "Duración en horas", inicial="1")
        self.cantidad, self.etiqueta_cantidad = self._campo(form, 4, "Cantidad", inicial="1")
        self.servicio.bind("<<ComboboxSelected>>", self._unidad)
        self.descuento, _ = self._campo(form, 5, "Descuento (%)", inicial="0")
        self.impuesto, _ = self._campo(form, 6, "Impuesto (%)", inicial="0")
        botones = ttk.Frame(pagina)
        botones.pack(anchor="w", pady=6)
        self._boton(botones, "Cotizar", self.cotizar)
        self._boton(botones, "Crear reserva", self.reservar)
        self.tabla_reservas = self._lista(pagina, [("Reserva", 90), ("Cliente", 90), ("Servicio", 90),
                                                  ("Horas", 55), ("Cantidad", 65), ("Estado", 95), ("Total", 125)])
        acciones = ttk.Frame(pagina)
        acciones.pack(anchor="w", pady=(8, 0))
        ttk.Label(acciones, text="Reserva seleccionada").pack(side="left", padx=(0, 8))
        for titulo, metodo in (("Confirmar", self.sistema.confirmar), ("Procesar", self.sistema.procesar),
                               ("Cancelar", self.sistema.cancelar)):
            self._boton(acciones, titulo, lambda metodo=metodo: self.cambiar_estado(metodo))

    def _unidad(self, evento=None):
        recurso = next((s for s in self.sistema.servicios if s.identificador == self.servicio.get()), None)
        if isinstance(recurso, Sala):
            titulo = "Número de asistentes"
        elif isinstance(recurso, Equipo):
            titulo = "Unidades a alquilar"
        else:
            titulo = "Número de consultores"
        self.etiqueta_cantidad.configure(text=titulo)

    def _solicitud(self):
        return dict(servicio=self.servicio.get(), horas=self.horas.get(), cantidad=self.cantidad.get(),
                    descuento=self.descuento.get(), impuesto=self.impuesto.get())

    def cotizar(self):
        total = self.sistema.cotizar(**self._solicitud())
        return f"Valor de la cotización: {pesos(total)}."

    def reservar(self):
        reserva = self.sistema.reservar(self.codigo_reserva.get(), self.cliente.get(), **self._solicitud())
        self._mostrar_reserva(reserva)
        return f"Reserva {reserva.identificador} creada por {pesos(reserva.total)}."

    def cambiar_estado(self, metodo):
        seleccion = self.tabla_reservas.selection()
        if not seleccion:
            LOG.warning("Se solicitó cambiar el estado sin seleccionar una reserva")
            raise DatoInvalido("Selecciona una reserva de la tabla.")
        reserva = metodo(seleccion[0])
        self._mostrar_reserva(reserva)
        return f"La reserva {reserva.identificador} quedó {reserva.estado.value}."

    def _mostrar_reserva(self, r):
        valores = (r.identificador, r.cliente.identificador, r.servicio.identificador, r.horas,
                   r.cantidad, r.estado.value, pesos(r.total))
        if self.tabla_reservas.exists(r.identificador):
            self.tabla_reservas.item(r.identificador, values=valores)
        else:
            self.tabla_reservas.insert("", "end", iid=r.identificador, values=valores)
        self.tabla_reservas.selection_set(r.identificador)
        self.tabla_reservas.see(r.identificador)


def abrir():
    raiz = tk.Tk()
    Ventana(raiz)
    raiz.mainloop()

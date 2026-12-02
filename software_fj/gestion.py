"""Operaciones públicas del sistema. Las tres colecciones viven en memoria."""

import logging
from functools import wraps

from .errores import DatoInvalido, RegistroDuplicado, RegistroInexistente, ServicioNoDisponible
from .modelos import Asesoria, Cliente, Equipo, Estado, Reserva, Sala, codigo

LOG = logging.getLogger("software_fj")
TIPOS = {"sala": Sala, "equipo": Equipo, "asesoria": Asesoria}


def evento(metodo):
    """Registra una sola vez el resultado de cada operación del gestor."""
    @wraps(metodo)
    def ejecutar(self, *args, **kwargs):
        try:
            resultado = metodo(self, *args, **kwargs)
        except Exception:
            LOG.exception("ERROR EN %s", metodo.__name__)
            raise
        else:
            detalle = resultado.identificador if hasattr(resultado, "identificador") else resultado
            LOG.info("OK %s | %s", metodo.__name__, detalle)
            return resultado
    return ejecutar


class Sistema:
    def __init__(self):
        self._clientes = []
        self._servicios = []
        self._reservas = []

    @property
    def clientes(self):
        return tuple(self._clientes)

    @property
    def servicios(self):
        return tuple(self._servicios)

    @property
    def reservas(self):
        return tuple(self._reservas)

    @staticmethod
    def _buscar(lista, identificador, tipo):
        clave = codigo(identificador)
        for entidad in lista:
            if entidad.identificador == clave:
                return entidad
        raise RegistroInexistente(f"{tipo} {clave} no existe.")

    @staticmethod
    def _agregar(lista, entidad):
        if any(elemento.identificador == entidad.identificador for elemento in lista):
            raise RegistroDuplicado(f"El código {entidad.identificador} ya está registrado.")
        lista.append(entidad)
        return entidad

    @evento
    def registrar_cliente(self, identificador=None, nombre=None, correo=None):
        return self._agregar(self._clientes, Cliente(identificador, nombre, correo))

    @evento
    def crear_servicio(self, tipo=None, identificador=None, tarifa=None, limite=None):
        clase = TIPOS.get(str(tipo).strip().lower().replace("í", "i"))
        if clase is None:
            raise DatoInvalido("Seleccione sala, equipo o asesoría.")
        return self._agregar(self._servicios, clase(identificador, tarifa, limite))

    @evento
    def cotizar(self, servicio=None, horas=None, cantidad=1, *, descuento=0, impuesto=0):
        recurso = self._buscar(self._servicios, servicio, "Servicio")
        return recurso.calcular_costo(horas, cantidad, descuento=descuento, impuesto=impuesto)

    @evento
    def reservar(self, identificador=None, cliente=None, servicio=None, horas=None, cantidad=1,
                 *, descuento=0, impuesto=0):
        persona = self._buscar(self._clientes, cliente, "Cliente")
        recurso = self._buscar(self._servicios, servicio, "Servicio")
        if any(r.servicio == recurso and r.estado in (Estado.PENDIENTE, Estado.CONFIRMADA)
               for r in self._reservas):
            raise ServicioNoDisponible(f"El servicio {recurso.identificador} tiene una reserva activa.")
        reserva = Reserva(identificador, persona, recurso, horas, cantidad, descuento, impuesto)
        return self._agregar(self._reservas, reserva)

    @evento
    def confirmar(self, identificador=None):
        reserva = self._buscar(self._reservas, identificador, "Reserva")
        reserva.confirmar()
        return reserva

    @evento
    def cancelar(self, identificador=None):
        reserva = self._buscar(self._reservas, identificador, "Reserva")
        reserva.cancelar()
        return reserva

    @evento
    def procesar(self, identificador=None):
        reserva = self._buscar(self._reservas, identificador, "Reserva")
        reserva.procesar()
        return reserva

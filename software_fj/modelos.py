"""Entidades, reglas de cotización y ciclo de vida de una reserva."""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from typing import overload

from .errores import CalculoInvalido, DatoInvalido, EstadoInvalido


def entero(valor, campo, minimo, maximo):
    if isinstance(valor, bool) or not re.fullmatch(r"[0-9]{1,8}", str(valor).strip()):
        raise DatoInvalido(f"{campo} debe ser un entero entre {minimo} y {maximo}.")
    numero = int(str(valor).strip())
    if not minimo <= numero <= maximo:
        raise DatoInvalido(f"{campo} debe estar entre {minimo} y {maximo}.")
    return numero


def decimal_valido(valor, campo, minimo, maximo):
    try:
        numero = Decimal(str(valor))
    except (ValueError, InvalidOperation) as causa:
        raise CalculoInvalido(f"{campo} debe ser numérico.") from causa
    if not numero.is_finite() or not minimo <= numero <= maximo:
        raise CalculoInvalido(f"{campo} debe estar entre {minimo} y {maximo}.")
    if numero and numero.as_tuple().exponent < -2:
        raise CalculoInvalido(f"{campo} admite hasta dos decimales.")
    return numero if numero else Decimal(0)


def codigo(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,20}", valor.strip()):
        raise DatoInvalido("El código debe tener de 1 a 20 letras, números o guiones.")
    return valor.strip().upper()


@dataclass(frozen=True)
class Entidad(ABC):
    identificador: str

    def __post_init__(self):
        object.__setattr__(self, "identificador", codigo(self.identificador))

    @abstractmethod
    def describir(self):
        """Devuelve una descripción pública de la entidad."""


@dataclass(frozen=True)
class Cliente(Entidad):
    nombre: str
    correo: str

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.nombre, str):
            raise DatoInvalido("Falta el nombre del cliente.")
        nombre = " ".join(self.nombre.split())
        if not 2 <= len(nombre) <= 100 or not all(c.isalpha() or c in " '-’" for c in nombre) or not any(c.isalpha() for c in nombre):
            raise DatoInvalido("El nombre debe contener letras y tener entre 2 y 100 caracteres.")
        if not isinstance(self.correo, str) or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", self.correo.strip()):
            raise DatoInvalido("Escriba un correo con usuario y dominio.")
        object.__setattr__(self, "nombre", nombre)
        object.__setattr__(self, "correo", self.correo.strip())

    def describir(self):
        return f"{self.identificador} · {self.nombre}"


@dataclass(frozen=True)
class Servicio(Entidad):
    tarifa: Decimal
    limite: int

    def __post_init__(self):
        super().__post_init__()
        tarifa = decimal_valido(self.tarifa, "Tarifa por hora", Decimal("0.01"), 100000000)
        object.__setattr__(self, "tarifa", tarifa)
        object.__setattr__(self, "limite", self.validar_limite(self.limite))

    @abstractmethod
    def validar_limite(self, valor):
        """Valida la configuración del recurso especializado."""

    @abstractmethod
    def validar_uso(self, horas, cantidad):
        """Valida los parámetros de la solicitud y devuelve enteros."""

    @abstractmethod
    def costo_base(self, horas, cantidad):
        """Calcula el subtotal propio de este tipo de servicio."""

    @overload
    def calcular_costo(self, horas: int, cantidad: int = 1) -> Decimal: ...

    @overload
    def calcular_costo(self, horas: int, cantidad: int = 1, *,
                       descuento: Decimal | int | str, impuesto: Decimal | int | str = 0) -> Decimal: ...

    @overload
    def calcular_costo(self, horas: int, cantidad: int = 1, *,
                       impuesto: Decimal | int | str) -> Decimal: ...

    def calcular_costo(self, horas, cantidad=1, *, descuento=0, impuesto=0):
        """Admite cotización simple, por cantidad o con ajustes porcentuales."""
        horas, cantidad = self.validar_uso(horas, cantidad)
        rebaja = decimal_valido(descuento, "Descuento (%)", 0, 100)
        tributo = decimal_valido(impuesto, "Impuesto (%)", 0, 100)
        neto = self.costo_base(horas, cantidad) * (1 - rebaja / 100)
        return (neto * (1 + tributo / 100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Sala(Servicio):
    def validar_limite(self, valor):
        return entero(valor, "Aforo", 1, 500)

    def validar_uso(self, horas, cantidad):
        return entero(horas, "Horas de sala", 1, 24), entero(cantidad, "Asistentes", 1, self.limite)

    def costo_base(self, horas, cantidad):
        return self.tarifa * horas

    def describir(self):
        return f"{self.identificador} · Sala · aforo {self.limite} · COP {self.tarifa}/hora"


class Equipo(Servicio):
    def validar_limite(self, valor):
        return entero(valor, "Unidades del lote", 1, 100)

    def validar_uso(self, horas, cantidad):
        return entero(horas, "Horas de alquiler", 1, 168), entero(cantidad, "Unidades", 1, self.limite)

    def costo_base(self, horas, cantidad):
        return self.tarifa * horas * cantidad

    def describir(self):
        return f"{self.identificador} · Equipo · {self.limite} unidades · COP {self.tarifa}/unidad-hora"


class Asesoria(Servicio):
    def validar_limite(self, valor):
        return entero(valor, "Horas máximas por sesión", 1, 8)

    def validar_uso(self, horas, cantidad):
        return entero(horas, "Horas de asesoría", 1, self.limite), entero(cantidad, "Consultores", 1, 1)

    def costo_base(self, horas, cantidad):
        return self.tarifa * (horas + Decimal("0.5"))

    def describir(self):
        return f"{self.identificador} · Asesoría · máximo {self.limite} h · COP {self.tarifa}/hora + media hora de preparación"


class Estado(Enum):
    PENDIENTE = "pendiente"
    CONFIRMADA = "confirmada"
    PROCESADA = "procesada"
    CANCELADA = "cancelada"


@dataclass(frozen=True)
class Reserva(Entidad):
    cliente: Cliente
    servicio: Servicio
    horas: int
    cantidad: int = 1
    descuento: Decimal = Decimal(0)
    impuesto: Decimal = Decimal(0)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.cliente, Cliente) or not isinstance(self.servicio, Servicio):
            raise DatoInvalido("La reserva requiere un cliente y un servicio.")
        horas, cantidad = self.servicio.validar_uso(self.horas, self.cantidad)
        object.__setattr__(self, "horas", horas)
        object.__setattr__(self, "cantidad", cantidad)
        total = self.servicio.calcular_costo(horas, cantidad, descuento=self.descuento, impuesto=self.impuesto)
        object.__setattr__(self, "_total", total)
        object.__setattr__(self, "_estado", Estado.PENDIENTE)

    @property
    def total(self):
        return self._total

    @property
    def estado(self):
        return self._estado

    def _cambiar(self, destino, permitidos):
        if self.estado not in permitidos:
            raise EstadoInvalido(f"La reserva {self.identificador} no puede pasar de {self.estado.value} a {destino.value}.")
        object.__setattr__(self, "_estado", destino)

    def confirmar(self):
        self._cambiar(Estado.CONFIRMADA, (Estado.PENDIENTE,))

    def cancelar(self):
        self._cambiar(Estado.CANCELADA, (Estado.PENDIENTE, Estado.CONFIRMADA))

    def procesar(self):
        self._cambiar(Estado.PROCESADA, (Estado.CONFIRMADA,))

    def describir(self):
        return f"{self.identificador} · {self.cliente.identificador} · {self.servicio.identificador} · {self.horas} h · cantidad {self.cantidad} · {self.estado.value} · COP {self.total}"

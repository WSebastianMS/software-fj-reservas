"""Excepciones que puede presentar una operación de negocio."""


class ErrorGestion(Exception):
    """Base común para los errores previstos del sistema."""


class DatoInvalido(ErrorGestion):
    """Un dato obligatorio falta o tiene formato o valor inválido."""


class CalculoInvalido(ErrorGestion):
    """Un importe o ajuste impide obtener una cotización válida."""


class RegistroDuplicado(ErrorGestion):
    """El identificador ya está registrado."""


class RegistroInexistente(ErrorGestion):
    """El identificador no pertenece al catálogo solicitado."""


class ServicioNoDisponible(ErrorGestion):
    """El servicio está comprometido en otra reserva activa."""


class EstadoInvalido(ErrorGestion):
    """La transición solicitada no es válida en el estado actual."""

"""Casos reproducibles con resultados esperados y comprobaciones de estado."""

from decimal import Decimal

from .errores import (CalculoInvalido, DatoInvalido, EstadoInvalido,
                      RegistroDuplicado, RegistroInexistente, ServicioNoDisponible)
from .gestion import LOG, Sistema
from .modelos import Estado


def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)


def rechazo(tipo, operacion, *args, **kwargs):
    try:
        operacion(*args, **kwargs)
    except tipo as error:
        print(f"     Rechazo previsto · {type(error).__name__} · {error}")
        return error
    raise AssertionError(f"Se esperaba {tipo.__name__} en {operacion.__name__}.")


def alta(sistema):
    return sistema.registrar_cliente("C1", "Ana Ruiz", "ana@example.org")


def preparar(sistema, tipo="sala", tarifa=50000, limite=10):
    alta(sistema)
    sistema.crear_servicio(tipo, "S1", tarifa, limite)


def cliente_valido(s):
    c = alta(s)
    comprobar(s.clientes == (c,) and c.nombre == "Ana Ruiz", "El cliente no quedó registrado.")


def cliente_invalido(s):
    rechazo(DatoInvalido, s.registrar_cliente, "C1", "Ana Ruiz", "ana@")
    comprobar(not s.clientes, "Un correo inválido produjo un alta parcial.")
    alta(s)


def duplicado(s):
    alta(s)
    rechazo(RegistroDuplicado, s.registrar_cliente, "c1", "Luis Gil", "luis@example.org")
    comprobar(len(s.clientes) == 1 and s.clientes[0].nombre == "Ana Ruiz", "Se alteró el registro original.")


def servicio_invalido(s):
    rechazo(DatoInvalido, s.crear_servicio, "sala", "S1", 10000, 0)
    comprobar(not s.servicios, "Se registró una sala con aforo cero.")
    s.crear_servicio("sala", "S1", 10000, 1)


def tarifa_invalida(s):
    error = rechazo(CalculoInvalido, s.crear_servicio, "equipo", "S1", "texto", 4)
    comprobar(error.__cause__ is not None and not s.servicios, "Se perdió la causa o se dio de alta el equipo.")


def sala_procesada(s):
    preparar(s)
    r = s.reservar("R1", "C1", "S1", 2, 8)
    s.confirmar("R1")
    s.procesar("R1")
    comprobar(r.total == 100000 and r.estado == Estado.PROCESADA, "Importe o estado final de sala incorrecto.")
    return r.describir()


def equipo_con_ajustes(s):
    preparar(s, "equipo", 12000, 4)
    comprobar(s.cotizar("S1", 2) == 24000, "Falló la cotización simple.")
    r = s.reservar("R1", "C1", "S1", 2, 3, descuento=10, impuesto=19)
    s.confirmar("R1")
    s.procesar("R1")
    comprobar(r.total == Decimal("77112.00") and r.estado == Estado.PROCESADA, "Total de equipo incorrecto.")
    return r.describir()


def asesoria_procesada(s):
    preparar(s, "asesoria", 80000, 4)
    r = s.reservar("R1", "C1", "S1", 2)
    s.confirmar("R1")
    s.procesar("R1")
    comprobar(r.total == 200000 and r.estado == Estado.PROCESADA, "Falta la preparación en la asesoría.")
    return r.describir()


def recurso_ocupado(s):
    preparar(s)
    r = s.reservar("R1", "C1", "S1", 1)
    rechazo(ServicioNoDisponible, s.reservar, "R2", "C1", "S1", 1)
    s.confirmar("R1")
    rechazo(ServicioNoDisponible, s.reservar, "R2", "C1", "S1", 1)
    comprobar(s.reservas == (r,), "El recurso fue reservado dos veces.")
    s.cancelar("R1")
    nueva = s.reservar("R2", "C1", "S1", 1)
    comprobar(nueva.estado == Estado.PENDIENTE, "La cancelación no liberó el recurso.")


def exceso_aforo(s):
    preparar(s)
    rechazo(DatoInvalido, s.reservar, "R1", "C1", "S1", 1, 11)
    comprobar(not s.reservas, "El exceso de aforo dejó una reserva parcial.")
    r = s.reservar("R1", "C1", "S1", 1, 10)
    comprobar(r.cantidad == 10, "Se rechazó el aforo límite.")


def falta_duracion(s):
    preparar(s)
    rechazo(DatoInvalido, s.reservar, "R1", "C1", "S1")
    comprobar(not s.reservas, "Se admitió una reserva sin duración.")


def cliente_ausente(s):
    preparar(s)
    rechazo(RegistroInexistente, s.reservar, "R1", "C9", "S1", 1)
    comprobar(not s.reservas, "Se creó una reserva sin cliente registrado.")


def ajuste_incoherente(s):
    preparar(s)
    rechazo(CalculoInvalido, s.reservar, "R1", "C1", "S1", 1, descuento=101)
    comprobar(not s.reservas, "El descuento inválido dejó una reserva.")
    comprobar(s.cotizar("S1", 1, descuento=100) == 0, "No se respetó el descuento máximo.")


def transicion_invalida(s):
    preparar(s)
    r = s.reservar("R1", "C1", "S1", 1)
    rechazo(EstadoInvalido, s.procesar, "R1")
    comprobar(r.estado == Estado.PENDIENTE, "Un procesamiento anticipado cambió el estado.")
    s.cancelar("R1")
    rechazo(EstadoInvalido, s.confirmar, "R1")
    comprobar(r.estado == Estado.CANCELADA, "Se reabrió una reserva cancelada.")


def reutilizacion(s):
    preparar(s)
    r = s.reservar("R1", "C1", "S1", 1)
    s.confirmar("R1")
    s.procesar("R1")
    rechazo(EstadoInvalido, s.cancelar, "R1")
    nueva = s.reservar("R2", "C1", "S1", 3)
    comprobar(r.estado == Estado.PROCESADA and nueva.total == 150000, "Falló la reutilización después del cierre.")
    return nueva.describir()


CASOS = (
    ("Alta de cliente válido", cliente_valido),
    ("Correo inválido y posterior corrección", cliente_invalido),
    ("Código de cliente duplicado", duplicado),
    ("Aforo cero y alta corregida", servicio_invalido),
    ("Tarifa no numérica y excepción encadenada", tarifa_invalida),
    ("Reserva de sala hasta procesamiento", sala_procesada),
    ("Alquiler con tres equipos, descuento e impuesto", equipo_con_ajustes),
    ("Asesoría con media hora de preparación", asesoria_procesada),
    ("Recurso ocupado y liberación por cancelación", recurso_ocupado),
    ("Exceso de aforo y reserva al límite", exceso_aforo),
    ("Reserva sin duración", falta_duracion),
    ("Reserva con cliente inexistente", cliente_ausente),
    ("Descuento incoherente y valor límite", ajuste_incoherente),
    ("Procesamiento prematuro y confirmación tras cancelar", transicion_invalida),
    ("Nueva reserva después de un servicio procesado", reutilizacion),
)


def simular():
    correctos = 0
    for numero, (titulo, caso) in enumerate(CASOS, 1):
        etiqueta = f"{numero:02d} · {titulo}"
        print(etiqueta)
        LOG.info("INICIO CASO %s", etiqueta)
        try:
            detalle = caso(Sistema())
        except Exception as error:
            LOG.exception("FALLO DE VERIFICACIÓN %s", etiqueta)
            print(f"     FALLÓ · {type(error).__name__} · {error}")
        else:
            correctos += 1
            print("     OK" + (f" · {detalle}" if detalle else ""))
            LOG.info("VERIFICADO %s", etiqueta)
        finally:
            LOG.info("FIN CASO %02d", numero)
    resumen = f"{correctos}/{len(CASOS)} escenarios verificados."
    print(resumen)
    LOG.info(resumen)
    return correctos == len(CASOS)

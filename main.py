"""Reservas de Software FJ. Responsable del taller: Derly Vanesa Rozo Castellanos."""

import argparse
import logging
from pathlib import Path
from tempfile import gettempdir, NamedTemporaryFile

from software_fj.errores import DatoInvalido, ErrorGestion
from software_fj.gestion import LOG, Sistema
from software_fj.simulacion import simular


def configurar_log():
    ruta = Path(__file__).resolve().parent / "logs" / "software_fj.log"
    try:
        ruta.parent.mkdir(exist_ok=True)
        salida = logging.FileHandler(ruta, encoding="utf-8")
    except OSError as causa:
        # Si la carpeta es de solo lectura, guarda el registro en un archivo temporal.
        with NamedTemporaryFile(prefix="software_fj_", suffix=".log", dir=gettempdir(), delete=False) as respaldo:
            ruta = Path(respaldo.name)
        salida = logging.FileHandler(ruta, encoding="utf-8")
        error_inicial = str(causa)
    else:
        error_inicial = None
    salida.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    LOG.setLevel(logging.INFO)
    LOG.addHandler(salida)
    LOG.propagate = False
    if error_inicial:
        LOG.error("Se activó el log temporal: %s", error_inicial)
    return ruta


def parametros_reserva():
    servicio = input("Código del servicio: ")
    horas = input("Duración en horas enteras: ")
    cantidad = input("Asistentes, unidades o consultores [1]: ") or "1"
    ajustes = {"descuento": input("Descuento en % [0]: ") or "0",
               "impuesto": input("Impuesto en % [0]: ") or "0"}
    return servicio, horas, cantidad, ajustes


def listar(sistema):
    for nombre, coleccion in (("Clientes", sistema.clientes), ("Servicios", sistema.servicios),
                              ("Reservas", sistema.reservas)):
        print(nombre)
        if not coleccion:
            print("  Sin registros.")
        for elemento in coleccion:
            print(" ", elemento.describir())


def operar(sistema, opcion):
    if opcion == "1":
        return sistema.registrar_cliente(input("Código de cliente: "), input("Nombre: "), input("Correo: "))
    if opcion == "2":
        tipo = input("Tipo de servicio (sala, equipo o asesoría): ").strip().lower().replace("í", "i")
        codigo = input("Código del servicio: ")
        tarifa = input("Tarifa por hora en pesos: ")
        preguntas = {"sala": "¿Cuántas personas caben en la sala? ",
                     "equipo": "¿Cuántas unidades tiene el lote? ",
                     "asesoria": "¿Cuántas horas puede durar la sesión? "}
        limite = input(preguntas[tipo]) if tipo in preguntas else None
        return sistema.crear_servicio(tipo, codigo, tarifa, limite)
    if opcion == "3":
        servicio, horas, cantidad, ajustes = parametros_reserva()
        print(f"Total cotizado: COP {sistema.cotizar(servicio, horas, cantidad, **ajustes)}")
    elif opcion == "4":
        identificador = input("Código de la nueva reserva: ")
        cliente = input("Código del cliente: ")
        servicio, horas, cantidad, ajustes = parametros_reserva()
        return sistema.reservar(identificador, cliente, servicio, horas, cantidad, **ajustes)
    elif opcion in ("5", "6", "7"):
        acciones = {"5": sistema.confirmar, "6": sistema.procesar, "7": sistema.cancelar}
        return acciones[opcion](input("Código de la reserva: "))
    elif opcion == "8":
        listar(sistema)
    else:
        LOG.error("Opción de menú inválida")
        raise DatoInvalido("Seleccione una opción del 0 al 8.")


def menu():
    sistema = Sistema()
    while True:
        print("\n1. Registrar cliente   2. Crear servicio   3. Cotizar   4. Reservar")
        print("5. Confirmar   6. Procesar   7. Cancelar   8. Consultar registros   0. Salir")
        try:
            opcion = input("Opción: ").strip()
            if opcion == "0":
                return
            resultado = operar(sistema, opcion)
            if resultado is not None:
                print(resultado.describir())
        except (EOFError, KeyboardInterrupt):
            print("\nSesión finalizada.")
            return
        except ErrorGestion as error:
            print(f"Operación rechazada · {error}")
        except Exception as error:
            LOG.exception("Fallo inesperado en el menú")
            print(f"No se pudo completar la operación · {error}")


def main():
    parser = argparse.ArgumentParser(description="Sistema de clientes, servicios y reservas de Software FJ.")
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument("--menu", action="store_true", help="abrir el menú de texto")
    modos.add_argument("--interfaz", action="store_true", help="abrir la ventana de Tkinter")
    args = parser.parse_args()
    ruta = configurar_log()
    print(f"Archivo de eventos: {ruta}")
    modo = "ventana" if args.interfaz else "menú" if args.menu else "simulación"
    LOG.info("INICIO DE SESIÓN | %s", modo)
    try:
        if args.interfaz:
            try:
                import tkinter as tk
                from software_fj.interfaz import abrir
            except ImportError:
                LOG.exception("Tkinter no está disponible")
                print("Esta instalación de Python necesita Tcl/Tk para abrir la ventana.")
                return 1
            try:
                abrir()
            except tk.TclError:
                LOG.exception("No se pudo abrir la ventana")
                print("No se pudo iniciar Tkinter. Desde una terminal puedes usar --menu.")
                return 1
            return 0
        if args.menu:
            menu()
            return 0
        return 0 if simular() else 1
    finally:
        LOG.info("FIN DE SESIÓN")
        logging.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())

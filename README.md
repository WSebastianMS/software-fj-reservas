# Software FJ | Reservas de servicios

**Presentación individual**  
**Estudiante responsable:** Derly Vanesa Rozo Castellanos  
Universidad Nacional Abierta y a Distancia (UNAD)  
Ingeniería de Sistemas · Programación (213023) · Fase 4

El programa lleva el registro de los clientes de Software FJ y de los servicios que reservan. Una misma persona puede alquilar equipos, pedir una sala o contratar una asesoría. Cada servicio tiene su propia forma de cobro.

## Abrir el programa

Descomprime el archivo y abre una terminal en la carpeta donde está `main.py`. El proyecto funciona con Python 3.12 y solo utiliza módulos de su biblioteca estándar.

- Para abrir la ventana de Tkinter, ejecuta `python main.py --interfaz`. Registra a la persona en **Clientes**, crea el servicio en **Servicios** y pasa a **Reservas**. Allí puedes cotizar, guardar la reserva y seleccionar su fila para confirmarla, procesarla o cancelarla. La instalación de Python debe incluir Tcl/Tk.
- Para trabajar con el menú de texto, ejecuta `python main.py --menu`.
- Para correr las 15 pruebas, ejecuta `python main.py`.

Si en Windows usas el lanzador de Python, puedes escribir `py -3.12 main.py --menu`. Cada vez que abres el menú empiezas con las listas vacías. Al salir, el historial de operaciones y errores queda en `logs/software_fj.log`.

## Una reserva de principio a fin

Supongamos que Ana necesita tres proyectores para una reunión de dos horas.

1. En **1. Registrar cliente**, escribe el código `C1`, el nombre `Ana Ruiz` y el correo `ana@example.org`.
2. En **2. Crear servicio**, elige `equipo`. Registra el lote de proyectores con el código `EQ1`, una tarifa de `12000` pesos por equipo y hora, y `4` unidades disponibles.
3. En **4. Reservar**, escribe `R1` como código de reserva, `C1` como cliente y `EQ1` como servicio. Ingresa `2` horas y `3` unidades. Para este ejemplo, usa un descuento del `10` % y un impuesto del `19` %.

El alquiler cuesta $72.000 antes de ajustes. Con el descuento queda en $64.800. Al aplicar el impuesto sobre ese valor, el total es **$77.112**.

Ahora intenta **6. Procesar**. El programa avisa que la reserva sigue pendiente. Puedes volver al menú, elegir **5. Confirmar** y luego **6. Procesar** con el mismo código `R1`. En **8. Consultar registros** aparecerá como procesada. El lote ya estará disponible para otra reserva.

## Cómo está organizado el código

En `software_fj/modelos.py` están las clases del proyecto. La clase `Servicio` define cómo se pide una cotización. Cada tipo de servicio calcula su parte del cobro de esta manera:

| Servicio | Qué se cobra |
|---|---|
| Sala | Las horas de uso. El número de asistentes sirve para comprobar el aforo. |
| Equipo | Las unidades alquiladas multiplicadas por las horas de uso y la tarifa. |
| Asesoría | Las horas de la sesión más media hora de preparación, a la misma tarifa. |

La clase `Reserva` guarda el cliente, el servicio y el valor acordado. Mientras la reserva esté pendiente o confirmada, ese código de servicio queda ocupado. En el ejemplo de los proyectores se reserva el lote completo, aunque el cobro corresponde a las tres unidades solicitadas.

En `software_fj/gestion.py`, la clase `Sistema` conserva las listas de clientes, servicios y reservas durante la sesión. Antes de agregar un registro comprueba sus datos. Por eso, si alguien escribe mal un correo, puede corregirlo y volver a usar el mismo código de cliente.

### Herencia y polimorfismo

`Sala`, `Equipo` y `Asesoria` heredan de la clase abstracta `Servicio`. Las tres comparten el método `calcular_costo`, que aplica el descuento y el impuesto. Cuando este método llama a `self.costo_base(...)`, Python ejecuta la fórmula definida por la clase del objeto. Esa elección en tiempo de ejecución es el polimorfismo. El botón **Cotizar** usa la misma operación para los tres servicios.

Por ejemplo, con una tarifa de $12.000, dos horas y dos unidades, un equipo cuesta $48.000. Una sala con la misma tarifa, dos horas y dos asistentes cuesta $24.000, porque su precio depende de las horas de uso.

## Pruebas y registro de errores

Las pruebas están en `software_fj/simulacion.py`. Cubren los tres tipos de servicio y situaciones como ingresar un código repetido, superar el aforo o intentar reservar un servicio ocupado. El resultado de la ejecución incluida fue **15/15 escenarios verificados**.

Para seguir un error concreto, abre `evidencias/simulacion.log` y busca `INICIO CASO 05`. En esa prueba se escribió una palabra en el campo de tarifa. El registro muestra el error de conversión y, a continuación, la excepción `CalculoInvalido`, que explica qué dato debe corregirse. En el caso 06 se puede seguir una reserva de sala hasta su procesamiento.

## Referencia

Van Rossum, G., & Drake, F. L., Jr. (2024). *El tutorial de Python* (apartado 8, Errores y excepciones). Python Software Foundation. https://docs.python.org/es/3.12/tutorial/errors.html

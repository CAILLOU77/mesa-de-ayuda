[![Mesa de ayuda · Alta · En curso](portada.svg)](https://caillou77.github.io/CAILLOU77/tickets.html)

[![Pruebas](https://github.com/CAILLOU77/mesa-de-ayuda/actions/workflows/pruebas.yml/badge.svg)](https://github.com/CAILLOU77/mesa-de-ayuda/actions/workflows/pruebas.yml) · [Portafolio](https://caillou77.github.io/CAILLOU77/tickets.html) · [English](https://caillou77.github.io/CAILLOU77/en.html)

# Mesa de ayuda

[**Abrir panel de demostración ↗**](https://caillou77.github.io/CAILLOU77/tickets.html) · [Volver al portafolio](https://caillou77.github.io/CAILLOU77/)

Registra solicitudes desde la terminal, genera un reporte para Excel y explora la cola de soporte en un panel que funciona sin conexión.

[Gestión de tickets](tickets.py) · [Exportación](reportes.py) · [Panel](panel.html) · [Pruebas web](web/pruebas.py) · [Ejecuciones en GitHub](https://github.com/CAILLOU77/mesa-de-ayuda/actions)

## Probar en macOS o Linux

Con Git y Python 3.10 o superior:

```sh
git clone https://github.com/CAILLOU77/mesa-de-ayuda.git
cd mesa-de-ayuda
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-reportes.txt
python reportes.py demo
```

Abre **demo/index.html** con tu navegador y **demo/tickets.xlsx** con Excel. En macOS puedes ejecutar `open demo/index.html`. Los 12 tickets de la demostración son ficticios y se crean en memoria.

| Prioridad | Abierto | En curso | Resuelto | Total |
| --- | ---: | ---: | ---: | ---: |
| Alta | 1 | 2 | 1 | 4 |
| Media | 2 | 0 | 2 | 4 |
| Baja | 1 | 1 | 2 | 4 |
| **Total** | **4** | **3** | **5** | **12** |

En el panel, elige prioridad **Alta** y estado **En curso**. Deben quedar dos tickets. Limpia los filtros y busca `conexion` sin acento para localizar «Impresora sin conexión». El resumen de Excel conserva el corte completo mientras filtras el panel.

## Exportar los casos que necesitan seguimiento

Una persona del turno siguiente necesita los pendientes de mayor prioridad. Para entregar solo los que ya están en atención, selecciona **Alta** y **En curso**, y pulsa **Descargar selección CSV**. El archivo se genera en tu dispositivo.

| Escenario de la demo | Resultado esperado |
| --- | --- |
| Alta y en curso | Dos filas de datos, identificadores 4 y 10 |
| Búsqueda sin coincidencias | Descarga desactivada |
| Limpiar filtros y descargar | Doce filas de datos |

El archivo contiene ID, asunto, prioridad y estado. Los asuntos con comas y comillas se conservan. Los que empiezan con signos de fórmula reciben un apóstrofo inicial. El reporte de Excel conserva el conjunto completo y se genera por separado.

## Usar la terminal

La gestión de tickets solo necesita la biblioteca estándar de Python.

```sh
python3 -m unittest -v test_tickets
python3 tickets.py crear "No se exporta el reporte" --prioridad alta
python3 tickets.py listar --estado abierto
python3 tickets.py cambiar 1 en_curso "Reproduje el fallo con un archivo vacío"
python3 tickets.py cambiar 1 resuelto "Validé el archivo antes de exportar"
python3 tickets.py historial 1
```

La primera solicitud de una base nueva recibe el número 1. Si ya creaste otras, usa el número que devuelve `crear`. Para abrir otra base, coloca `--db demo.sqlite3` antes del comando en cada llamada.

Para exportar tu base en modo de solo lectura, usa `python reportes.py corte-01 --db soporte.sqlite3`. Elige una carpeta nueva para cada corte. Ambos archivos contienen los asuntos de los tickets. Mantén los reportes de uso personal fuera del repositorio.

## Caso de regresión · Limpiar filtros

En la [primera ejecución en Chromium](https://github.com/CAILLOU77/mesa-de-ayuda/actions/runs/52451622393), la tabla se quedaba vacía después de borrar una búsqueda sin resultados. El panel volvía a calcular las filas antes de que el formulario recuperara sus valores iniciales.

La [corrección](https://github.com/CAILLOU77/mesa-de-ayuda/commit/2e469862b78f2f5ce0cf0a3acd1f46d20cf66847) vacía los campos antes de dibujar la tabla y vincula explícitamente la etiqueta de estado con su selector. La [siguiente ejecución](https://github.com/CAILLOU77/mesa-de-ayuda/actions/runs/52451867390) pasó las cinco pruebas de navegador que existían en esa revisión. La [serie actual](web/pruebas.py) incluye ocho.

## Cómo revisar el historial de un ticket

Prueba el caso de entrada que evita ruido en la bitácora: `python -m unittest -v test_tickets.MesaTest.test_nota_se_normaliza_en_historial`. El cambio está en [test_tickets.py](test_tickets.py); comprueba que una nota con espacios repetidos se guarda normalizada, sin tocar la transición de estado.

## Verificar el proyecto

```sh
python -m unittest -v
python -m pip install -r web/requirements.txt
python -m playwright install chromium
python -m web.pruebas
```

- [12 pruebas de tickets](test_tickets.py) cubren transiciones, historial, persistencia y prioridades.
- [5 pruebas de reportes](test_reportes.py) comparan datos, revisan la lectura sin cambios y comprueban que los asuntos se exporten como texto.
- [8 pruebas de navegador](web/pruebas.py) cubren la carga, los filtros, los acentos, el reinicio, el ancho de 360 píxeles y el contenido de los CSV descargados.

## Qué comprobar

| Caso | Resultado esperado |
| --- | --- |
| Hay varias solicitudes abiertas | Primero las de prioridad alta, después media y baja. Dentro de cada grupo aparece primero la más antigua. |
| Alguien intenta resolver un ticket recién abierto | El programa rechaza el cambio y explica que primero debe pasar a `en_curso`. |
| El problema vuelve después del cierre | `python3 tickets.py cambiar 1 abierto "El error volvió"` reabre el ticket y conserva el historial. |
| Falla la escritura del historial | La transacción revierte también el cambio de estado. La prueba `test_rollback` simula ese fallo. |

## Decisiones de diseño

El registro actual vive en `tickets` y cada cambio genera una fila en `eventos`. Así se puede filtrar la cola sin reconstruir cada historial. Los eventos se ordenan por identificador incluso cuando dos cambios ocurren en el mismo segundo.

El archivo `soporte.sqlite3` se guarda en el directorio de ejecución. Los horarios se muestran en UTC. Es una demostración local de un solo usuario, sin autenticación ni cifrado de datos. Usa datos ficticios.


## English overview

This local help desk uses Python and SQLite to keep a ticket and its history in sync. A failed history entry rolls back the status change. The offline panel filters a snapshot and exports the selected rows to CSV. The Excel workbook keeps the full snapshot.

[Open the demo](https://caillou77.github.io/CAILLOU77/tickets.html). Select **Alta** and **En curso**, then export the CSV. Check for IDs **4 and 10**. An empty search result disables the download. Click **Limpiar filtros** to restore all 12 tickets.

To run the checks from the repository root with an active Python environment, install the report and browser dependencies first.

```sh
python -m pip install -r requirements-reportes.txt -r web/requirements.txt
python -m playwright install chromium
python -m unittest -v
python -m web.pruebas
```

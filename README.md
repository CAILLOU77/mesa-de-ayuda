# Mesa de ayuda

**Python · SQLite · Pruebas con unittest**

Aplicación de terminal para registrar solicitudes de soporte y consultar qué ocurrió con cada una. Funciona de forma local, sin instalar paquetes ni configurar un servidor.

```text
#1 | alta | resuelto | No se exporta el reporte
```

[Implementación](tickets.py) · [11 pruebas automatizadas](test_tickets.py) · [Portafolio](https://github.com/CAILLOU77)

## Probar en macOS o Linux

Con Git y Python 3.10 o superior, desde una carpeta nueva:

```sh
git clone https://github.com/CAILLOU77/mesa-de-ayuda.git
cd mesa-de-ayuda
python3 -m unittest -v
python3 tickets.py crear "No se exporta el reporte" --prioridad alta
python3 tickets.py listar --estado abierto
python3 tickets.py cambiar 1 en_curso "Reproduje el fallo con un archivo vacío"
python3 tickets.py cambiar 1 resuelto "Validé el archivo antes de exportar"
python3 tickets.py historial 1
```

La primera solicitud de una base nueva recibe el número 1. Si ya creaste otras, usa el número que devuelve `crear`. Para abrir otra base, coloca `--db demo.sqlite3` antes del comando en cada llamada.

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

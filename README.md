# SmartHome

SmartHome simula una casa inteligente que se controla mediante un lenguaje de instrucciones. Desde la consola web se pueden ejecutar programas de varias líneas, consultar y cambiar estados, registrar notificaciones y enviar correos de prueba. Las tarjetas ofrecen controles directos y muestran el estado actual de cada dispositivo. El historial conserva el programa original y el resultado de cada ejecución.

Proyecto integrador de Lenguajes y Autómatas II. El seguimiento de las contribuciones está en el [tablero Kanban](https://github.com/users/azalorenzo/projects/2/views/1).

## Instalación y arranque

Instala Git y Docker con el complemento Docker Compose. En Windows, abre Docker Desktop y espera a que el motor esté activo. Compose trae Python, Node.js, PostgreSQL y Mailpit en los contenedores.

```sh
git clone https://github.com/azalorenzo/SmartHome.git
cd SmartHome
git switch develop
docker compose up --build
```

| Servicio | Dirección |
|---|---|
| Interfaz web | [localhost:5173](http://localhost:5173/) |
| API interactiva | [localhost:8000/docs](http://localhost:8000/docs) |
| Estado de la API | [localhost:8000/api/health](http://localhost:8000/api/health) |
| Bandeja de pruebas | [Mailpit](http://localhost:8025/) |

PostgreSQL crea la base al inicializar el volumen. El backend aplica las migraciones de Alembic al arrancar y carga el catálogo inicial. Puedes copiar [`.env.example`](.env.example) a `.env` para cambiar la configuración local. Para detener los servicios y conservar los datos, ejecuta `docker compose down`. Si el backend tarda en responder, consulta `docker compose logs backend`.

## Demostración

En la consola, selecciona **Cargar demo** y **Ejecutar lote**. El [programa de demostración](examples/demo.smarthome.txt) consulta la luz encendida, enciende el ventilador, activa la alarma y cierra la puerta mediante un condicional. En el historial, **Ver detalle** muestra el código original, los diagnósticos, los resultados y los estados finales. El aviso aparece en la aplicación y el correo **Notificación SmartHome** queda en la bandeja local de Mailpit.

| Identificador | Dispositivo | Estado inicial | Estado al terminar la demo |
|---|---|---|---|
| `luz_sala` | Luz de la sala | `APAGADO` | `ENCENDIDO` |
| `ventilador1` | Ventilador | `APAGADO` | `ENCENDIDO` |
| `puerta_principal` | Puerta principal | `CERRADA` | `CERRADA` |
| `alarma1` | Alarma | `DESACTIVADA` | `ACTIVADA` |

Para comprobar los diagnósticos, ejecuta cada línea por separado. `ENCENDER luz_sala@` produce un error léxico, `ENCENDER` un error sintáctico y `ENCENDER alarma1` un error semántico. Reinicia los servicios y vuelve a abrir la interfaz para comprobar que los dispositivos, ejecuciones y notificaciones siguen disponibles.

## Arquitectura

```text
React + Vite → FastAPI → lexer y parser → AST → validación semántica
                        → código intermedio → optimizador → ejecutor
                                                           ├─ PostgreSQL
                                                           └─ Mailpit (SMTP)
```

| Directorio | Responsabilidad |
|---|---|
| [frontend](frontend/) | Consola, panel de dispositivos, resultados, historial y notificaciones. Vite redirige las rutas relativas `/api` al backend. |
| [backend/language](backend/language/) | Tokens, lexer, parser, AST y diagnósticos. |
| [backend/compiler](backend/compiler/) | Catálogo, tabla de símbolos, validación semántica y generación de IR. |
| [backend/runtime](backend/runtime/) | Optimización, ejecución secuencial y envío SMTP. |
| [backend/api](backend/api/) | Contrato HTTP y coordinación de lotes. |
| [backend/db](backend/db/) | Modelos SQLAlchemy, repositorios, conexión PostgreSQL y migraciones Alembic. |

### Gramática, tokens y AST

La [gramática EBNF](docs/gramatica.ebnf) define un programa de una o más instrucciones, una por línea. Admite LF y CRLF, líneas en blanco y espacios o tabulaciones fuera de las cadenas. El lexer distingue los comandos y estados reservados en mayúsculas, identificadores con formato `[a-z][a-z0-9_]*`, cadenas entre comillas dobles, el operador `==`, saltos y fin de entrada. Las cadenas admiten comillas y barras invertidas escapadas. El catálogo exacto se encuentra en [componentes_lexicos.py](backend/language/componentes_lexicos.py).

| Forma | Ejemplo |
|---|---|
| Control | `ENCENDER luz_sala`, `APAGAR ventilador1`, `ABRIR puerta_principal`, `CERRAR puerta_principal`, `ACTIVAR alarma1`, `DESACTIVAR alarma1` |
| Consulta y listado | `CONSULTAR luz_sala`, `LISTAR DISPOSITIVOS` |
| Notificación y correo | `NOTIFICAR "Revisar puerta"`, `ENVIAR CORREO A "demo@example.com" MENSAJE "Prueba"` |
| Condicional | `SI puerta_principal == ABIERTA ENTONCES CERRAR puerta_principal` |

`parse(fuente)` devuelve un `Programa` con los nodos `Control`, `Consulta`, `ListadoDispositivos`, `Notificacion`, `EnvioCorreo` y `Condicional`, o una lista con el primer diagnóstico léxico o sintáctico. Los nodos guardan línea y columna desde 1. El diseño está en [arbol_sintactico.py](backend/language/arbol_sintactico.py).

### Semántica y código intermedio

La [tabla de símbolos](backend/compiler/tabla_simbolos.py) combina el catálogo leído de PostgreSQL con las reglas de cada tipo. La validación comprueba la existencia del dispositivo, compatibilidad de operación y estado, contenido de los mensajes y formato de los destinatarios. Se valida todo el lote antes de cambiar estados o enviar correo.

[compile_program](backend/compiler/codigo_intermedio.py) genera instrucciones con su posición de origen. Las operaciones son `SET_STATE`, `GET_STATE`, `LIST_DEVICES`, `COMPARE_STATE`, `JUMP_IF_FALSE`, `LABEL`, `NOTIFY`, `SEND_EMAIL` y `HALT`. Un condicional compara el estado y salta a la etiqueta posterior si la condición es falsa.

### Optimizaciones y ejecución

El [optimizador](backend/runtime/optimizer.py) elimina escrituras repetidas y escrituras reemplazadas por otra más reciente al mismo dispositivo dentro de un tramo continuo de `SET_STATE`. Consultas, listados, condiciones, etiquetas, notificaciones y correos separan los tramos. Por ejemplo, `ENCENDER luz_sala`, `CONSULTAR luz_sala`, `APAGAR luz_sala` debe mostrar la luz encendida en la consulta y apagada al final, con o sin optimización.

El [ejecutor](backend/runtime/executor.py) procesa la IR en orden y delega los efectos a los servicios. La API serializa los lotes y confirma juntos los cambios de cada tramo. Si falla el correo, registra el fallo y conserva los efectos ya confirmados. El envío de prueba usa el asunto **Notificación SmartHome** y la bandeja local de Mailpit.

## API y persistencia

| Método y ruta | Contrato |
|---|---|
| `POST /api/executions` | Recibe `{"source":"ENCENDER luz_sala"}`. Devuelve `id`, `status`, `diagnostics` y `results`. |
| `GET /api/executions` | Devuelve hasta 50 ejecuciones recientes con fuente, diagnóstico, resultados y estados finales. |
| `GET /api/devices` | Devuelve `id`, `label`, `type` y `state`, ordenados por identificador. |
| `GET /api/notifications` | Devuelve hasta 50 notificaciones recientes con su mensaje, fecha y referencia al lote cuando aplica. |

Los estados finales son `succeeded`, `rejected` y `failed`. Los diagnósticos tienen `fase`, `linea`, `columna` y `mensaje`. Cada resultado tiene `line`, `kind` y `data`.

| Tabla | Datos |
|---|---|
| `devices` | Clave interna, identificador de comando único (`name`), etiqueta, tipo y estado actual. Una restricción valida los pares de tipo y estado. |
| `executions` | Fuente, estado y fechas del lote. Los diagnósticos, resultados y estados finales se guardan como JSONB. |
| `notifications` | Mensaje, fecha y clave foránea opcional a `executions`. |
| `history` | Cambios de estado por dispositivo, con referencia a `devices`. |
| `alembic_version` | Revisión aplicada de las migraciones. |

El esquema se define en [models.py](backend/db/models.py) y se instala con las [migraciones](backend/db/migrations/versions/). Para comprobar la revisión aplicada, ejecuta `docker compose exec backend python -m alembic current`.

## Desarrollo y pruebas

Para trabajar en la interfaz con recarga automática, ejecuta `docker compose up -d --build backend` desde la raíz. Después, con Node.js 22 y npm, ejecuta dentro de `frontend/`:

```sh
npm ci
npm run dev
```

Desde esa misma carpeta, `npm test` ejecuta Vitest y `npm run build` verifica TypeScript y compila la interfaz. Para correr las pruebas del backend, crea y activa un entorno virtual con Python 3.12 y ejecuta desde la raíz:

```sh
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```

Las pruebas cubren análisis léxico, sintáctico y semántico, ejecución, optimización, API y persistencia. Para comprobar el despliegue, inicia Compose con un volumen de prueba nuevo, ejecuta el programa de demostración desde la interfaz y confirma el correo en Mailpit.

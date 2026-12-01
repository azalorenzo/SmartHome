# SmartHome

Plantilla inicial del Sistema de automatización de dispositivos inteligentes para Lenguajes y Autómatas II. El [plan de integración](docs/plan-integracion-smarthome.md) define el alcance, los contratos y las pruebas de aceptación.

## Estructura y responsables

| Ruta | Contenido | Responsable |
|---|---|---|
| `backend/language/` | Lexer, parser, AST y diagnósticos. | Persona 1 |
| `backend/compiler/` | Tabla de símbolos, validación semántica y generación de IR. | Persona 2 |
| `backend/runtime/` | Máquina virtual, optimizador y adaptador SMTP. | Persona 3 |
| `backend/db/` | Modelos, repositorios y migraciones Alembic. | Persona 4 |
| `backend/api/` | API REST e integración del motor. | Persona 4 |
| `backend/tests/` | Pruebas Pytest de los módulos del backend. | Personas 1 a 4 |
| `frontend/` | Aplicación React con TypeScript y Vite, más pruebas Vitest. | Persona 5 |
| `docs/` | Plan de integración y gramática EBNF. | Equipo |
| `examples/` | Programa de demostración. | Equipo |
| `compose.yaml` | Configuración local de los cuatro servicios. | Personas 4 y 5 |

## Arranque de la plantilla

Con Docker y Compose, ejecutar desde la raíz:

```sh
docker compose up --build
```

- Interfaz inicial: http://localhost:5173
- Verificación de la API: http://localhost:8000/api/health
- Bandeja de correo de pruebas: http://localhost:8025

Compose usa valores de desarrollo por defecto. Para cambiarlos, copiar `.env.example` a `.env`. El backend recibe las variables `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_HOST`, `DB_PORT`, `SMTP_HOST` y `SMTP_PORT`.

La interfaz incluye una pantalla inicial. El backend aplica las migraciones al arrancar con Compose y expone el contrato HTTP en `/docs`. El programa de `examples/demo.smarthome.txt` es la entrada de referencia para la consola.

## Guía de arranque para la Persona 5

La [especificación de la interfaz](docs/plan-interfaz-persona-5.md) define las pantallas, los botones de cada dispositivo, los formatos de la API y las pruebas de aceptación.

### Herramientas

- Git para clonar el repositorio y publicar la rama de trabajo.
- Docker con Compose v2 para levantar la API, PostgreSQL y Mailpit. En Windows, abre Docker Desktop antes de ejecutar los comandos.
- Node.js 22 y npm para editar la interfaz con recarga automática y ejecutar sus pruebas en tu equipo. Si ejecutas la interfaz en Compose, Node.js ya viene en el contenedor. PostgreSQL, Python y Mailpit también se ejecutan en sus respectivos servicios o contenedores.

### Preparar la rama

```sh
git clone https://github.com/azalorenzo/SmartHome.git
cd SmartHome
git switch develop
git pull --ff-only origin develop
git switch -c feature/frontend
```

Si ya tienes una copia, empieza con `git switch develop` desde la raíz. Si la rama `feature/frontend` ya existe, cámbiate a ella.

### Editar la interfaz con recarga automática

Desde la raíz del repositorio, arranca los servicios que va a consumir la interfaz:

```sh
docker compose up -d --build backend
```

Compose arranca PostgreSQL y Mailpit como dependencias. El backend aplica las migraciones antes de arrancar. Si la API aún no responde, consulta `docker compose logs backend`.

En otra terminal, desde la raíz:

```sh
cd frontend
npm install
npm run dev
```

Abre la [interfaz](http://localhost:5173), la [documentación de la API](http://localhost:8000/docs) y la [bandeja de Mailpit](http://localhost:8025). Edita `frontend/src/` y usa rutas relativas como `/api/devices`. El proxy de Vite envía las peticiones al backend.

### Verificar y entregar

Desde `frontend/`, ejecuta `npm run build` y `npm test` después de implementar las pruebas de la interfaz descritas en el plan. Para probar el despliegue completo, detén el Vite local y, desde la raíz, ejecuta `docker compose up --build`. Comprueba la consola, los dispositivos, el historial, las notificaciones y el correo en Mailpit.

Abre el PR de `feature/frontend` hacia `develop`. Una vez integrado, crea `feature/docker` desde `develop` actualizado para verificar la instalación limpia y cerrar el despliegue.

## Primer turno

Importar esta carpeta al repositorio de GitHub. La persona 1 crea `main` y `develop` y abre `feature/lexer` desde `develop`. Una vez integrado el lexer, abre `feature/parser` desde `develop` actualizado. Cada persona recibe su turno al quedar integradas las dos ramas del bloque anterior.

El punto de entrada del lenguaje es `from backend.language import parse`.
`parse(fuente)` devuelve un `Programa` con sus instrucciones en orden o una
lista con el primer diagnóstico léxico o sintáctico. Las posiciones del árbol
y de los diagnósticos empiezan en 1. Los nodos se definen en
[`arbol_sintactico.py`](backend/language/arbol_sintactico.py).

Para verificar el lexer y el parser desde la raíz del proyecto:

```sh
python -m pytest backend/tests
```

## Segundo turno: semántica

La tabla de símbolos está en
[`tabla_simbolos.py`](backend/compiler/tabla_simbolos.py). Combina el catálogo
de dispositivos con las reglas por tipo:

| Tipo | Operaciones | Estados |
|---|---|---|
| `LUZ`, `VENTILADOR` | `ENCENDER`, `APAGAR`, `CONSULTAR` | `ENCENDIDO`, `APAGADO` |
| `PUERTA` | `ABRIR`, `CERRAR`, `CONSULTAR` | `ABIERTA`, `CERRADA` |
| `ALARMA` | `ACTIVAR`, `DESACTIVAR`, `CONSULTAR` | `ACTIVADA`, `DESACTIVADA` |

`tabla_inicial()` devuelve los cuatro dispositivos del plan.
`TablaSimbolos.desde_registros(filas)` construye la tabla con filas que tienen
`id`, `label`, `type` y `state`, el formato de la tabla `devices`.

`validate(programa, tabla)` recorre el programa completo y devuelve todos los
diagnósticos con fase `semantica`, en orden. Detecta dispositivos inexistentes,
operaciones incompatibles con el tipo, estados de `SI` incompatibles con el
dispositivo, notificaciones y mensajes vacíos y destinatarios sin formato de
correo.

## Configuración de la base de datos PostgreSQL

SmartHome utiliza PostgreSQL para almacenar los dispositivos, el historial de operaciones y las notificaciones.

Antes de ejecutar las migraciones, es necesario crear una base de datos vacía con los siguientes datos:

- **Nombre:** `smarthome`
- **Usuario:** `smarthome`
- **Contraseña predeterminada:** `smarthome_local`
- **Puerto:** `5432`

### 1. Crear la base de datos

Desde PostgreSQL, ejecutar:

```sql
CREATE DATABASE smarthome;
```

El usuario configurado debe tener permisos para crear y modificar tablas.

### 2. Configurar las variables de conexión

Los valores predeterminados para el entorno local son:

```env
POSTGRES_DB=smarthome
POSTGRES_USER=smarthome
POSTGRES_PASSWORD=smarthome_local
DB_HOST=localhost
DB_PORT=5432
```

Si se utilizan valores diferentes, deben configurarse las variables de entorno correspondientes.

### 3. Ejecutar las migraciones

Desde la raíz del proyecto, ejecutar:

```bash
python -m alembic upgrade head
```

Este comando crea automáticamente las tablas necesarias:

- `devices`: almacena los dispositivos y sus estados.
- `executions`: registra el texto, el estado, los diagnósticos, los resultados y el estado final de cada lote.
- `history`: conserva el historial de cambios de estado de la API anterior.
- `notifications`: almacena las notificaciones.

También se crea `alembic_version` para controlar las migraciones aplicadas.

**Importante:** La base de datos `smarthome` debe existir antes de ejecutar las migraciones. No es necesario crear las tablas manualmente.

### 4. Uso con Docker Compose

Al utilizar Docker Compose, PostgreSQL crea automáticamente la base de datos con los valores configurados en `compose.yaml`.

El backend aplica las migraciones antes de iniciar la API. La segunda migración carga los cuatro dispositivos iniciales. Para comprobar la revisión aplicada, ejecutar:

```bash
docker compose exec backend python -m alembic current
```

## API para la interfaz

| Ruta | Uso |
|---|---|
| `POST /api/executions` | Enviar `{"source":"ENCENDER luz_sala"}`. Devuelve `id`, `status`, `diagnostics` y `results`. |
| `GET /api/executions` | Consultar las últimas 50 ejecuciones, con el texto original y el estado final de los dispositivos. |
| `GET /api/devices` | Consultar los dispositivos ordenados por identificador, con `id`, `label`, `type` y `state`. |
| `GET /api/notifications` | Consultar hasta 50 notificaciones, de la más reciente a la más antigua. |

Los resultados de un lote incluyen las observaciones y los efectos externos en orden.
Los cambios de estado se reflejan en las consultas y en el resumen final del lote.
Los diagnósticos tienen `fase`, `linea`, `columna` y `mensaje`.

## Arquitectura, código intermedio, optimizaciones y ejecutor

El flujo de compilación y ejecución de SmartHome sigue una tubería de cuatro etapas desacopladas:

```text
Código fuente ──▶ parse() ──▶ AST ──▶ compile_program() ──▶ IR ──▶ optimize() ──▶ execute()
# Plan de interfaz web de SmartHome

**Responsable:** Persona 5. **Base:** `develop` actualizado. Implementar la interfaz en `feature/frontend` y, después de integrarla, verificar el despliegue en `feature/docker`. Ambos PR van a `develop`.

## Pantalla principal

Usar React, TypeScript, Vite y CSS en `frontend/`. La pantalla debe permitir escribir un programa, ejecutarlo, ver el resultado y comprobar cómo cambian los dispositivos. Organizarla en cuatro áreas: consola y resultados, dispositivos, historial y notificaciones. En pantallas chicas, apilar las áreas y mantener la consola accesible sin desplazamiento horizontal de toda la página.

### Consola

- Campo multilínea con etiqueta **Programa**, una instrucción por línea. Mantener el texto después de ejecutar y al recibir errores.
- **Ejecutar** envía todo el texto en una sola petición. Deshabilitar el botón si el campo está vacío o ya hay una ejecución en curso. Mostrar **Ejecutando…** durante la petición.
- **Cargar ejemplo** rellena la consola con el programa de `examples/demo.smarthome.txt`. No ejecuta el programa.
- **Limpiar** vacía la consola. No modifica los dispositivos ni borra el historial.
- Mostrar una ayuda breve con ejemplos de `CONSULTAR`, `LISTAR DISPOSITIVOS`, `SI … ENTONCES`, `NOTIFICAR` y `ENVIAR CORREO A "demo@example.com" MENSAJE "Prueba"`.
- La consola usa la validación del backend. El frontend solo comprueba si hay texto y muestra los diagnósticos devueltos.

### Panel de dispositivos

Mostrar una tarjeta por cada dispositivo devuelto por la API. Cada tarjeta incluye nombre, identificador, tipo, estado textual y un indicador visual. Acompañar los colores con texto o iconos con etiqueta.

| Dispositivo | Identificador | Tipo | Estado inicial en base limpia | Botones |
|---|---|---|---|---|
| Luz de la sala | `luz_sala` | `LUZ` | Apagado | Encender, Apagar, Consultar |
| Ventilador | `ventilador1` | `VENTILADOR` | Apagado | Encender, Apagar, Consultar |
| Puerta principal | `puerta_principal` | `PUERTA` | Cerrada | Abrir, Cerrar, Consultar |
| Alarma | `alarma1` | `ALARMA` | Desactivada | Activar, Desactivar, Consultar |

Los estados reales se leen de la API al abrir y recargar. Para cada botón, construir una instrucción de una línea con el identificador, por ejemplo `CERRAR puerta_principal`, y ejecutarla por el mismo endpoint que usa la consola. Mostrar el programa ejecutado en resultados y conservar el borrador de la consola. Deshabilitar las acciones de las tarjetas mientras haya una ejecución en curso. Actualizar las tarjetas con la respuesta de `GET /api/devices`; un lote fallido puede haber guardado cambios parciales.

### Resultados y diagnósticos

- Mostrar el ID y el estado del lote. Usar **Completado** para `succeeded`, **Rechazado** para `rejected` y **Falló durante la ejecución** para `failed`.
- Mostrar diagnósticos con fase, línea, columna y mensaje. Las posiciones empiezan en 1. Un rechazo conserva el borrador y permite corregirlo. Un fallo puede traer diagnósticos y resultados parciales.
- Mostrar resultados en el orden recibido. `GET_STATE` muestra dispositivo y estado, `LIST_DEVICES` muestra una lista de dispositivos, `COMPARE_STATE` indica si se cumplió la condición, `NOTIFY` muestra el aviso y `SEND_EMAIL` muestra el destinatario. Mostrar un resultado de tipo desconocido con su nombre y datos en texto.
- Si un programa solo cambia estados, puede devolver `results: []` con éxito. Mostrar el estado exitoso y reflejar el cambio en las tarjetas.
- Para el correo de demo, indicar que se puede revisar en [Mailpit](http://localhost:8025/). La interfaz de SmartHome usa los resultados de su propia API.

### Historial y notificaciones

- **Historial:** mostrar hasta 50 ejecuciones de la más reciente a la más antigua, con fecha, ID, estado y un resumen de la fuente. Un botón **Ver detalle** abre el texto original, los diagnósticos, los resultados y los estados finales. Si aparece `running`, mostrar **En curso**.
- **Notificaciones:** mostrar mensaje y fecha, de la más reciente a la más antigua. Cuando exista `execution_id`, mostrar el ID del lote y permitir ver el detalle si está en el historial cargado.
- Mostrar estados de carga, lista vacía y error en cada panel. Ofrecer **Reintentar** para consultas fallidas. No reintentar automáticamente una ejecución POST, porque puede haber producido efectos.
- Usar botones y etiquetas accesibles por teclado, foco visible y mensajes de estado anunciables. Renderizar la fuente y los mensajes como texto.

## API que consume la interfaz

Usar rutas relativas `/api/...` con el proxy de Vite existente. En local apunta a `http://localhost:8000`; Compose configura `API_PROXY_TARGET=http://backend:8000`.

| Método y ruta | Petición | Respuesta |
|---|---|---|
| `GET /api/devices` | Sin cuerpo | Lista ordenada por ID. Cada dispositivo tiene `id` (texto), `label`, `type` y `state`. |
| `POST /api/executions` | JSON con `source` (texto completo) | `id`, `status`, `diagnostics` y `results`. |
| `GET /api/executions` | Sin cuerpo | Hasta 50 lotes. Además de los campos del POST, incluye `source`, `created_at`, `finished_at` y `final_states`. |
| `GET /api/notifications?limit=50` | Sin cuerpo | Hasta 50 avisos. Usar `id`, `message`, `created_at` y `execution_id` (puede ser nulo). |
| `GET /api/health` | Sin cuerpo | Comprobación opcional al diagnosticar problemas de conexión. |

```json
{"source":"ENCENDER luz_sala\nCONSULTAR luz_sala"}
```

```json
{
  "id": 12,
  "status": "succeeded",
  "diagnostics": [],
  "results": [
    {"line": 2, "kind": "GET_STATE", "data": {"device": "luz_sala", "state": "ENCENDIDO"}}
  ]
}
```

Cada diagnóstico contiene `fase`, `linea`, `columna` y `mensaje`. Las fases devueltas pueden ser `lexica`, `sintactica`, `semantica` y `ejecucion`. Distinguir un `rejected` o `failed` devuelto con HTTP 200 de un error HTTP o de red.

Al entrar, solicitar dispositivos, historial y notificaciones. Tras cada respuesta del POST, refrescar las tres listas, también si el lote fue rechazado o falló. Usar `GET /api/executions` para el historial de programas. Reservar `/api/history` y el PATCH de dispositivos para los usos de la API anterior.

## Pruebas y entrega

1. **Interfaz:** con Vitest, cubrir ejecución de la consola, instrucciones generadas por los botones, refresco de listas, diagnósticos y fallo de red sin reenvío automático.
2. **Instalación limpia:** ejecutar `docker compose up --build` con una base de pruebas nueva. Comprobar que la interfaz abra en el puerto 5173 y muestre los cuatro dispositivos iniciales.
3. **Demo completa:** cargar el ejemplo y ejecutarlo en el navegador. La consulta de luz devuelve `ENCENDIDO`. La luz y el ventilador quedan encendidos, la puerta cerrada y la alarma activada. Verificar el aviso en la interfaz, el correo en Mailpit y el lote en el historial.
4. **Errores y condicionales:** probar `ENCENDER luz_sala@` (léxico), `ENCENDER` (sintáctico), `ENCENDER alarma1` (semántico) y un condicional falso. Verificar que los rechazos no cambien los estados y que el condicional falso omita su acción.
5. **Persistencia:** reiniciar los servicios conservando el volumen y comprobar desde la interfaz los estados, el historial y las notificaciones.
6. **Cierre:** completar el README con instalación, acceso a la consola, pruebas y acceso a Mailpit. Adjuntar evidencia de la demo y, tras integrar las ramas y pasar la instalación limpia, abrir el PR final de `develop` a `main`.

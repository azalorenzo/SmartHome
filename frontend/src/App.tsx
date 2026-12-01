import { useEffect, useState } from "react";
import { api, normalizeDiagnostic } from "./api";
import type {
  Device,
  ExecutionHistoryItem,
  ExecutionResponse,
  NotificationItem,
} from "./types";

const DEMO_SCRIPT = `ENCENDER luz_sala
CONSULTAR luz_sala
ENCENDER ventilador1
ABRIR puerta_principal
ACTIVAR alarma1
SI puerta_principal == ABIERTA ENTONCES CERRAR puerta_principal
NOTIFICAR "Puerta cerrada y alarma activada"
ENVIAR CORREO A "demo@example.com" MENSAJE "Revisión completada"
LISTAR DISPOSITIVOS`;

function isActiveState(state: string): boolean {
  return state === "ENCENDIDO" || state === "ABIERTA" || state === "ACTIVADA";
}

function formatResultData(data: unknown): string {
  if (typeof data === "string") return data;
  return JSON.stringify(data);
}

export default function App() {
  const [source, setSource] = useState<string>(DEMO_SCRIPT);
  const [devices, setDevices] = useState<Device[]>([]);
  const [lastExecution, setLastExecution] = useState<ExecutionResponse | null>(null);
  const [executions, setExecutions] = useState<ExecutionHistoryItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [networkError, setNetworkError] = useState<string | null>(null);

  async function refreshAll() {
    try {
      setNetworkError(null);
      const [devicesData, executionsData, notificationsData] = await Promise.all([
        api.getDevices(),
        api.getExecutions(),
        api.getNotifications(),
      ]);
      setDevices(devicesData);
      setExecutions(executionsData);
      setNotifications(notificationsData);
    } catch (err) {
      setNetworkError(err instanceof Error ? err.message : "Error de conexión con la API");
    }
  }

  useEffect(() => {
    void refreshAll();
  }, []);

  async function handleRun() {
    setLoading(true);
    setNetworkError(null);
    try {
      const response = await api.runExecution(source);
      setLastExecution(response);
      await refreshAll();
    } catch (err) {
      setNetworkError(err instanceof Error ? err.message : "No se pudo ejecutar el programa");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-container">
      <header className="app-header">
        <div>
          <h1>SmartHome</h1>
          <p>Sistema de automatización de dispositivos inteligentes</p>
        </div>
        <button type="button" className="btn-secondary" onClick={() => void refreshAll()}>
          Actualizar datos
        </button>
      </header>

      {networkError && <div className="banner-error">{networkError}</div>}

      {/* Panel de dispositivos */}
      <section aria-label="Panel de dispositivos">
        <div className="devices-grid">
          {devices.map((device) => (
            <article key={device.id} className="device-card">
              <div className="device-header">
                <strong>{device.label}</strong>
                <span className="device-type">{device.type}</span>
              </div>
              <span className="device-id">{device.id}</span>
              <span
                className={`badge ${
                  isActiveState(device.state) ? "badge-active" : "badge-inactive"
                }`}
              >
                {device.state}
              </span>
            </article>
          ))}
        </div>
      </section>

      {/* Consola multilínea + Vista de resultados */}
      <div className="main-grid">
        <section className="panel" aria-label="Consola de instrucciones">
          <h2>Consola de instrucciones</h2>
          <textarea
            className="console-textarea"
            aria-label="Código SmartHome"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder="Escribe aquí las instrucciones SmartHome..."
          />
          <div className="console-actions">
            <button
              type="button"
              className="btn-primary"
              disabled={loading}
              onClick={() => void handleRun()}
            >
              {loading ? "Ejecutando..." : "Ejecutar lote"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setSource(DEMO_SCRIPT)}
            >
              Cargar demo
            </button>
            <button type="button" className="btn-secondary" onClick={() => setSource("")}>
              Limpiar
            </button>
          </div>
        </section>

        <section className="panel" aria-label="Resultados de ejecución">
          <h2>Resultados y diagnósticos</h2>
          {!lastExecution ? (
            <p className="empty-state">Ejecuta un programa para ver sus resultados o diagnósticos.</p>
          ) : (
            <>
              <div className="item-meta">
                <span>Ejecución #{lastExecution.id}</span>
                <span
                  className={`badge ${
                    lastExecution.status === "succeeded"
                      ? "badge-active"
                      : `badge-${lastExecution.status}`
                  }`}
                >
                  {lastExecution.status.toUpperCase()}
                </span>
              </div>

              {lastExecution.diagnostics.length > 0 && (
                <div className="list-scroll">
                  {lastExecution.diagnostics.map((raw, idx) => {
                    const diag = normalizeDiagnostic(raw);
                    return (
                      <div key={idx} className="item-card">
                        <div className="item-meta">
                          <strong>Fase: {diag.phase}</strong>
                          <span>
                            Línea {diag.line}, Columna {diag.column}
                          </span>
                        </div>
                        <div>{diag.message}</div>
                      </div>
                    );
                  })}
                </div>
              )}

              {lastExecution.results.length > 0 ? (
                <div className="list-scroll">
                  {lastExecution.results.map((item, idx) => (
                    <div key={idx} className="item-card">
                      <div className="item-meta">
                        <strong>{item.kind}</strong>
                        <span>Línea {item.line}</span>
                      </div>
                      <pre className="code-preview">{formatResultData(item.data)}</pre>
                    </div>
                  ))}
                </div>
              ) : (
                lastExecution.diagnostics.length === 0 && (
                  <p className="empty-state">El programa finalizó sin salidas observables.</p>
                )
              )}
            </>
          )}
        </section>
      </div>

      {/* Historial + Notificaciones */}
      <div className="main-grid">
        <section className="panel" aria-label="Historial de ejecuciones">
          <h2>Historial de ejecuciones ({executions.length})</h2>
          {executions.length === 0 ? (
            <p className="empty-state">No hay ejecuciones registradas aún.</p>
          ) : (
            <div className="list-scroll">
              {executions.map((exec) => (
                <div key={exec.id} className="item-card">
                  <div className="item-meta">
                    <span>
                      #{exec.id} · {new Date(exec.created_at).toLocaleString()}
                    </span>
                    <span
                      className={`badge ${
                        exec.status === "succeeded"
                          ? "badge-active"
                          : `badge-${exec.status}`
                      }`}
                    >
                      {exec.status}
                    </span>
                  </div>
                  <pre className="code-preview">{exec.source}</pre>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="panel" aria-label="Lista de notificaciones">
          <h2>Notificaciones ({notifications.length})</h2>
          {notifications.length === 0 ? (
            <p className="empty-state">No hay notificaciones registradas aún.</p>
          ) : (
            <div className="list-scroll">
              {notifications.map((notif) => (
                <div key={notif.id} className="item-card">
                  <div className="item-meta">
                    <span>Ejecución #{notif.execution_id ?? "-"}</span>
                    <span>{new Date(notif.created_at).toLocaleString()}</span>
                  </div>
                  <div>{notif.message}</div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
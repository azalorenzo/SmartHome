import type {
  Device,
  Diagnostic,
  DiagnosticRaw,
  ExecutionHistoryItem,
  ExecutionResponse,
  NotificationItem,
} from "./types";

export function normalizeDiagnostic(raw: DiagnosticRaw): Diagnostic {
  return {
    phase: raw.phase ?? raw.fase ?? "desconocida",
    line: raw.line ?? raw.linea ?? 1,
    column: raw.column ?? raw.columna ?? 1,
    message: raw.message ?? raw.mensaje ?? "Error sin detalle",
  };
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(`Error HTTP ${response.status}: ${text || response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  runExecution(source: string): Promise<ExecutionResponse> {
    return fetchJson<ExecutionResponse>("/api/executions", {
      method: "POST",
      body: JSON.stringify({ source }),
    });
  },

  getDevices(): Promise<Device[]> {
    return fetchJson<Device[]>("/api/devices");
  },

  getExecutions(): Promise<ExecutionHistoryItem[]> {
    return fetchJson<ExecutionHistoryItem[]>("/api/executions");
  },

  getNotifications(): Promise<NotificationItem[]> {
    return fetchJson<NotificationItem[]>("/api/notifications");
  },
};
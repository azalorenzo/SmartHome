import { afterEach, describe, expect, it, vi } from "vitest";
import { api, normalizeDiagnostic } from "./api";

describe("normalizeDiagnostic", () => {
  it("normaliza diagnósticos con claves en inglés", () => {
    expect(
      normalizeDiagnostic({
        phase: "lexico",
        line: 2,
        column: 15,
        message: "Carácter inválido '@'",
      })
    ).toEqual({
      phase: "lexico",
      line: 2,
      column: 15,
      message: "Carácter inválido '@'",
    });
  });

  it("normaliza diagnósticos de ejecución con claves en español", () => {
    expect(
      normalizeDiagnostic({
        fase: "ejecucion",
        linea: 8,
        columna: 1,
        mensaje: "Error de conexión SMTP",
      })
    ).toEqual({
      phase: "ejecucion",
      line: 8,
      column: 1,
      message: "Error de conexión SMTP",
    });
  });
});

describe("cliente api SmartHome", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("envía POST /api/executions con el código fuente", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        id: 1,
        status: "succeeded",
        diagnostics: [],
        results: [{ line: 1, kind: "CONTROL", data: "ENCENDIDO" }],
      }),
    });
    vi.stubGlobal("fetch", mockFetch);

    const res = await api.runExecution("ENCENDER luz_sala");
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/executions",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ source: "ENCENDER luz_sala" }),
      })
    );
    expect(res.status).toBe("succeeded");
  });

  it("consulta GET /api/devices, /api/executions y /api/notifications", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [],
    });
    vi.stubGlobal("fetch", mockFetch);

    await api.getDevices();
    await api.getExecutions();
    await api.getNotifications();

    expect(mockFetch).toHaveBeenNthCalledWith(1, "/api/devices", expect.any(Object));
    expect(mockFetch).toHaveBeenNthCalledWith(2, "/api/executions", expect.any(Object));
    expect(mockFetch).toHaveBeenNthCalledWith(3, "/api/notifications", expect.any(Object));
  });
});
export interface Device {
  id: string;
  label: string;
  type: "LUZ" | "VENTILADOR" | "PUERTA" | "ALARMA" | string;
  state: string;
}

export interface DiagnosticRaw {
  phase?: string;
  fase?: string;
  line?: number;
  linea?: number;
  column?: number;
  columna?: number;
  message?: string;
  mensaje?: string;
}

export interface Diagnostic {
  phase: string;
  line: number;
  column: number;
  message: string;
}

export interface ExecutionResultItem {
  line: number;
  kind: string;
  data: unknown;
}

export interface ExecutionResponse {
  id: number;
  status: "succeeded" | "rejected" | "failed";
  diagnostics: DiagnosticRaw[];
  results: ExecutionResultItem[];
}

export interface ExecutionHistoryItem extends ExecutionResponse {
  source: string;
  final_states?: Device[];
  created_at: string;
  finished_at: string | null;
}

export interface NotificationItem {
  id: number;
  execution_id: number | null;
  message: string;
  created_at: string;
}
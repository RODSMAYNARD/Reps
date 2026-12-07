/** Histórico das medições de pressão feitas pelo app (o app guarda; o módulo só tem as regras). */
import type { BloodPressure } from './types';

export interface BloodPressureReading extends BloodPressure {
  /** Quando foi medida (ms desde 1970). */
  at: number;
}

/** Intervalo mínimo entre duas medições automáticas. */
export const AUTO_MEASURE_AFTER_MS = 10 * 60 * 1000;

/** Junta uma medição ao histórico: mais nova primeiro, sem repetir o mesmo instante, com limite de tamanho. */
export function addReading(list: BloodPressureReading[], reading: BloodPressureReading, max = 100): BloodPressureReading[] {
  return [reading, ...list.filter((r) => r.at !== reading.at)].sort((a, b) => b.at - a.at).slice(0, max);
}

/** Medir sozinho só quando a última medição já é antiga. */
export function shouldAutoMeasure(list: BloodPressureReading[], now: number, afterMs = AUTO_MEASURE_AFTER_MS): boolean {
  return !list.length || Math.abs(now - list[0].at) >= afterMs;
}

/**
 * Lado do app da pulseira: o que fica guardado no aparelho e a medição de hora em hora com o app fechado.
 * É importado pelo `index.js` (antes das telas), porque o Android acorda só o JavaScript, sem desenhar nada:
 * por isso aqui não entra tela, tema nem tradução.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { requireOptionalNativeModule } from 'expo';
import { Platform } from 'react-native';
import { addReading, createBandDriver, measureInBackground, type BloodPressureReading, type HealthBandDriver } from '../health/bands';

export const BAND_KEYS = {
  paired: 'reps:band:paired',
  sync: 'reps:band:last',
  /** única medição guardada por uma versão anterior */
  oldBp: 'reps:band:bp',
  history: 'reps:band:bp-history',
  /** '0' = a pessoa desligou a medição com o app fechado */
  background: 'reps:band:background',
  backgroundRun: 'reps:band:background-run',
} as const;

export interface BackgroundRun { at: number; outcome: 'measured' | 'no-reading' | 'failed' }

const TASK = 'reps-band-blood-pressure';

let driver: HealthBandDriver | null = null;
/** Um só driver para a tela e a tarefa (o gerenciador Bluetooth é único no processo). */
export function getBandDriver(): HealthBandDriver | null {
  driver ??= createBandDriver();
  return driver;
}

export async function readHistory(): Promise<BloodPressureReading[]> {
  const [h, old] = await Promise.all([AsyncStorage.getItem(BAND_KEYS.history), AsyncStorage.getItem(BAND_KEYS.oldBp)]);
  return h ? JSON.parse(h) : old ? [JSON.parse(old)] : [];
}

/** Relê antes de gravar: a tela e a tarefa escrevem no mesmo histórico. */
export async function appendReading(reading: BloodPressureReading): Promise<BloodPressureReading[]> {
  const next = addReading(await readHistory(), reading);
  await AsyncStorage.setItem(BAND_KEYS.history, JSON.stringify(next));
  return next;
}

// Build antigo não tem os módulos nativos: conferir antes de carregar.
const native = Platform.OS === 'android' && !!requireOptionalNativeModule('ExpoTaskManager') && !!requireOptionalNativeModule('ExpoBackgroundTask');
/* eslint-disable @typescript-eslint/no-require-imports */
const TaskManager: typeof import('expo-task-manager') | null = native ? require('expo-task-manager') : null;
const BackgroundTask: typeof import('expo-background-task') | null = native ? require('expo-background-task') : null;
/* eslint-enable @typescript-eslint/no-require-imports */

export const backgroundAvailable = native;

async function runTask(): Promise<void> {
  const paired = await AsyncStorage.getItem(BAND_KEYS.paired);
  const d = getBandDriver();
  if (!paired || !d) return;
  const result = await measureInBackground(d, (JSON.parse(paired) as { id: string }).id, await readHistory());
  if (result.outcome === 'recent') return;
  if (result.outcome === 'measured') await appendReading(result.reading);
  const run: BackgroundRun = { at: Date.now(), outcome: result.outcome };
  await AsyncStorage.setItem(BAND_KEYS.backgroundRun, JSON.stringify(run));
}

// Precisa estar no topo do arquivo: o sistema procura a tarefa assim que o JavaScript sobe.
TaskManager?.defineTask(TASK, async () => {
  try {
    await runTask();
    return BackgroundTask!.BackgroundTaskResult.Success;
  } catch {
    return BackgroundTask!.BackgroundTaskResult.Failed;
  }
});

export async function backgroundEnabled(): Promise<boolean> {
  return (await AsyncStorage.getItem(BAND_KEYS.background)) !== '0';
}

/** Agenda ou cancela conforme há pulseira pareada e a chave está ligada. Devolve false se o sistema recusou. */
export async function syncBackground(): Promise<boolean> {
  if (!BackgroundTask || !TaskManager) return false;
  try {
    const wanted = !!(await AsyncStorage.getItem(BAND_KEYS.paired)) && (await backgroundEnabled());
    const registered = await TaskManager.isTaskRegisteredAsync(TASK);
    if (wanted && !registered) await BackgroundTask.registerTaskAsync(TASK, { minimumInterval: 60 });
    if (!wanted && registered) await BackgroundTask.unregisterTaskAsync(TASK);
    return true;
  } catch {
    return false;
  }
}

export async function setBackgroundEnabled(on: boolean): Promise<boolean> {
  await AsyncStorage.setItem(BAND_KEYS.background, on ? '1' : '0');
  return syncBackground();
}

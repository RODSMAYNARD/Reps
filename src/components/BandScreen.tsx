import '../i18n/bandText';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Ionicons } from '@expo/vector-icons';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Linking, ScrollView, View } from 'react-native';
import { bleAvailable, createBandDriver, ensureBlePermissions, pickDay, type BandDevice, type BloodPressure, type HealthBandDriver } from '../health/bands';
import { tr, locale } from '../lib/i18n';
import { colors, radius } from '../lib/theme';
import { PlainText, Text } from './Text';
import { Btn, Header, Screen } from './ui';

type Status = 'idle' | 'searching' | 'connecting' | 'connected';
interface Paired { id: string; name: string }
interface LastSync { at: number; steps: number; distanceM: number; battery: number | null }

const KEY_PAIRED = 'reps:band:paired';
const KEY_SYNC = 'reps:band:last';
const KEY_BP = 'reps:band:bp';

const todayIso = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

export default function BandScreen() {
  const driverRef = useRef<HealthBandDriver | null>(null);
  const [supported] = useState(() => bleAvailable());
  const [status, setStatus] = useState<Status>('idle');
  const [paired, setPaired] = useState<Paired | null>(null);
  const [found, setFound] = useState<BandDevice[]>([]);
  const [searched, setSearched] = useState(false);
  const [battery, setBattery] = useState<number | null>(null);
  const [last, setLast] = useState<LastSync | null>(null);
  const [hr, setHr] = useState<number | null>(null);
  const [bp, setBp] = useState<(BloodPressure & { at: number }) | null>(null);
  const [busy, setBusy] = useState<'sync' | 'hr' | 'bp' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [needsSettings, setNeedsSettings] = useState(false);

  const getDriver = useCallback((): HealthBandDriver | null => {
    if (driverRef.current) return driverRef.current;
    const d = createBandDriver();
    if (!d) return null;
    d.onDisconnected(() => { setStatus('idle'); setError('The band disconnected.'); });
    driverRef.current = d;
    return d;
  }, []);

  useEffect(() => {
    (async () => {
      const [p, l, b] = await Promise.all([AsyncStorage.getItem(KEY_PAIRED), AsyncStorage.getItem(KEY_SYNC), AsyncStorage.getItem(KEY_BP)]);
      if (p) setPaired(JSON.parse(p));
      if (l) setLast(JSON.parse(l));
      if (b) setBp(JSON.parse(b));
    })().catch(() => {});
    return () => { void driverRef.current?.disconnect(); };
  }, []);

  const search = async () => {
    setError(null); setNeedsSettings(false);
    const d = getDriver();
    if (!d) return;
    if (!(await ensureBlePermissions())) { setError('Bluetooth permission is needed to find and connect to the band. Allow it in Settings.'); setNeedsSettings(true); return; }
    setFound([]); setSearched(false); setStatus('searching');
    try {
      await d.scan((dev) => setFound((f) => (f.some((x) => x.id === dev.id) ? f : [...f, dev])), { timeoutMs: 12000 });
    } catch (e) {
      setError((e as Error).message);
    }
    setSearched(true);
    setStatus((s) => (s === 'searching' ? 'idle' : s));
  };

  const connect = async (dev: Paired) => {
    setError(null); setStatus('connecting');
    const d = getDriver();
    if (!d) return;
    try {
      d.stopScan();
      await d.connect(dev.id);
      setPaired(dev);
      await AsyncStorage.setItem(KEY_PAIRED, JSON.stringify(dev));
      setStatus('connected');
      setBattery((await d.battery()).level);
    } catch {
      setStatus('idle');
      setError("Couldn't connect. Make sure no other app is connected to the band and try again.");
    }
  };

  const sync = async () => {
    const d = driverRef.current;
    if (!d || busy) return;
    setBusy('sync'); setError(null);
    try {
      const b = (await d.battery()).level;
      setBattery(b);
      const day = pickDay(await d.syncSteps(3), todayIso());
      const next: LastSync = { at: Date.now(), steps: day?.steps ?? 0, distanceM: day?.distanceM ?? 0, battery: b };
      setLast(next);
      await AsyncStorage.setItem(KEY_SYNC, JSON.stringify(next));
    } catch {
      setError("Couldn't connect. Make sure no other app is connected to the band and try again.");
    }
    setBusy(null);
  };

  const measure = async () => {
    const d = driverRef.current;
    if (!d || busy) return;
    setBusy('hr'); setError(null); setHr(null);
    try {
      const bpm = await d.measureHeartRate();
      if (bpm) setHr(bpm); else setError("Couldn't get a reading. Check the fit and try again.");
    } catch {
      setError('The band disconnected.');
    }
    setBusy(null);
  };

  const measureBp = async () => {
    const d = driverRef.current;
    if (!d || busy) return;
    setBusy('bp'); setError(null);
    try {
      const r = await d.measureBloodPressure();
      if (r) {
        const next = { ...r, at: Date.now() };
        setBp(next);
        await AsyncStorage.setItem(KEY_BP, JSON.stringify(next));
      } else setError("Couldn't get a reading. Check the fit and try again.");
    } catch {
      setError('The band disconnected.');
    }
    setBusy(null);
  };

  const forget = async () => {
    await driverRef.current?.disconnect();
    await AsyncStorage.multiRemove([KEY_PAIRED, KEY_SYNC, KEY_BP]);
    setPaired(null); setLast(null); setBattery(null); setHr(null); setBp(null); setStatus('idle');
  };

  const km = last ? (last.distanceM / 1000).toLocaleString(locale(), { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : null;

  return (
    <Screen>
      <Header title={tr('Fitness band')} />
      <ScrollView contentContainerStyle={{ padding: 16, gap: 12 }}>
        {!supported && (
          <Card tone="warn">
            <Text style={{ fontWeight: '700', color: colors.text }}>Needs the latest app version</Text>
            <Text style={{ color: colors.muted, marginTop: 4 }}>Bluetooth for the band only works in the full app (a development or store build), not in Expo Go or on the web.</Text>
          </Card>
        )}

        <Card tone="warn">
          <Text style={{ fontWeight: '700', color: colors.text }}>One app at a time</Text>
          <Text style={{ color: colors.muted, marginTop: 4 }}>The band talks to only one app at a time. Close QWatch PRO, Gadgetbridge or any other app that uses it, and turn off their Bluetooth connection to the band, before connecting here.</Text>
        </Card>

        {paired && (
          <Card>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
              <View style={{ width: 44, height: 44, borderRadius: 22, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
                <Ionicons name="watch-outline" size={24} color={colors.primary} />
              </View>
              <View style={{ flex: 1 }}>
                <PlainText style={{ fontSize: 17, fontWeight: '700', color: colors.text }}>{paired.name}</PlainText>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 2 }}>
                  <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: status === 'connected' ? colors.success : colors.faint }} />
                  <Text style={{ color: colors.muted }}>{status === 'connected' ? 'Connected' : status === 'connecting' ? 'Connecting…' : 'Not connected'}</Text>
                </View>
              </View>
              {battery != null && status === 'connected' && (
                <View style={{ alignItems: 'flex-end' }}>
                  <PlainText style={{ fontSize: 20, fontWeight: '800', color: colors.text }}>{battery}%</PlainText>
                  <Text style={{ color: colors.muted, fontSize: 12 }}>Battery</Text>
                </View>
              )}
            </View>

            {status === 'connected' ? (
              <View style={{ gap: 8, marginTop: 14 }}>
                <Btn title={tr('Sync')} icon="sync-outline" onPress={sync} loading={busy === 'sync'} disabled={busy !== null} />
                <Btn title={tr('Measure heart rate')} icon="heart-outline" variant="secondary" onPress={measure} loading={busy === 'hr'} disabled={busy !== null} />
                {busy === 'hr' && <Text style={{ color: colors.muted, textAlign: 'center' }}>Measuring… keep the band snug on your wrist</Text>}
                {hr != null && (
                  <View style={{ alignItems: 'center', paddingVertical: 4 }}>
                    <PlainText style={{ fontSize: 34, fontWeight: '800', color: colors.danger }}>{hr}</PlainText>
                    <Text style={{ color: colors.muted }}>bpm</Text>
                  </View>
                )}
                <Btn title={tr('Measure blood pressure')} icon="pulse-outline" variant="secondary" onPress={measureBp} loading={busy === 'bp'} disabled={busy !== null} />
                {busy === 'bp' && <Text style={{ color: colors.muted, textAlign: 'center' }}>Measuring blood pressure… about 30 seconds. Stay still, with the band snug on your wrist and your arm at heart level.</Text>}
                {bp != null && (
                  <View style={{ alignItems: 'center', paddingVertical: 4 }}>
                    <PlainText style={{ fontSize: 34, fontWeight: '800', color: colors.text }}>{bp.systolic}/{bp.diastolic}</PlainText>
                    <Text style={{ color: colors.muted }}>mmHg{bp.heartRate ? ` · ${bp.heartRate} bpm` : ''} · {new Date(bp.at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</Text>
                  </View>
                )}
                <Btn title={tr('Disconnect')} variant="ghost" onPress={async () => { await driverRef.current?.disconnect(); setStatus('idle'); }} disabled={busy !== null} />
              </View>
            ) : (
              <View style={{ gap: 8, marginTop: 14 }}>
                <Btn title={tr('Connect')} onPress={() => connect(paired)} loading={status === 'connecting'} disabled={!supported || status === 'connecting'} />
                <Btn title={tr('Forget band')} variant="ghost" onPress={forget} />
              </View>
            )}
          </Card>
        )}

        {paired && (
          <Card>
            <View style={{ flexDirection: 'row' }}>
              <Metric label="Steps" value={last ? String(last.steps) : '—'} color={colors.success} />
              <Metric label="Distance" value={km ? `${km} km` : '—'} color={colors.warn} />
            </View>
            <PlainText style={{ color: colors.faint, fontSize: 12, marginTop: 10 }}>
              {`${tr('Last sync')}: ${last ? new Date(last.at).toLocaleString() : tr('Never')}`}
            </PlainText>
          </Card>
        )}

        {!paired && (
          <Card>
            <Text style={{ fontWeight: '700', color: colors.text, fontSize: 16 }}>Your band</Text>
            <View style={{ marginTop: 12, gap: 8 }}>
              <Btn title={tr(status === 'searching' ? 'Searching…' : 'Search for band')} icon="bluetooth-outline" onPress={search} loading={status === 'searching'} disabled={!supported || status === 'searching' || status === 'connecting'} />
              {found.map((d) => (
                <Btn key={d.id} title={`${tr('Connect')} · ${d.name}`} variant="secondary" onPress={() => connect({ id: d.id, name: d.name })} loading={status === 'connecting'} />
              ))}
              {searched && found.length === 0 && <Text style={{ color: colors.muted }}>No band found yet. Wake it up by tapping the screen and keep it close.</Text>}
              {status === 'searching' && <ActivityIndicator color={colors.primary} />}
            </View>
          </Card>
        )}

        {error && (
          <Card tone="danger">
            <Text style={{ color: colors.danger }}>{error}</Text>
            {needsSettings && <Btn title={tr('Open settings')} variant="ghost" onPress={() => Linking.openSettings()} />}
          </Card>
        )}

        <Text style={{ color: colors.faint, fontSize: 12, textAlign: 'center' }}>Not tested on every band model yet. Not a medical device.</Text>
      </ScrollView>
    </Screen>
  );
}

function Card({ children, tone }: { children: React.ReactNode; tone?: 'warn' | 'danger' }) {
  const bg = tone === 'warn' ? colors.warnSoft : tone === 'danger' ? colors.dangerSoft : colors.bg;
  return (
    <View style={{ backgroundColor: bg, borderRadius: radius.lg + 4, borderWidth: tone ? 0 : 1, borderColor: colors.border, padding: 16 }}>
      {children}
    </View>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <View style={{ flex: 1 }}>
      <Text style={{ color: colors.muted }}>{label}</Text>
      <PlainText style={{ fontSize: 26, fontWeight: '800', color, marginTop: 2 }}>{value}</PlainText>
      <Text style={{ color: colors.faint, fontSize: 12 }}>Today</Text>
    </View>
  );
}

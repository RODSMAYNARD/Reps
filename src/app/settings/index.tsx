import { router } from 'expo-router';
import { useState } from 'react';
import { ScrollView } from 'react-native';
import { Dialog, Header, ListRow, Screen, Section, Toggle } from '../../components/ui';
import { FEATURES } from '../../lib/constants';
import { tr } from '../../lib/i18n';
import { manageSubscription, usePro } from '../../lib/purchases';
import { useStore } from '../../lib/store';

export default function Settings() {
  const { signOut, deleteAccount, showToast, session, sampleOn, setSampleOn } = useStore();
  const [ask, setAsk] = useState(false);
  const [delAsk, setDelAsk] = useState(false);
  const pro = usePro();
  const go = (p: string) => () => router.push(p as never);
  return (
    <Screen>
      <Header title="Settings" />
      <ScrollView>
        <ListRow icon="person-outline" label="Account" detail={session?.user.email ?? ''} onPress={go('/profile/edit')} />
        <ListRow icon="trophy-outline" label="Reps Pro" onPress={go('/settings/pro')} testID="open-pro" />
        <ListRow icon="speedometer-outline" label="Units" onPress={go('/settings/units')} testID="open-units" />
        <ListRow icon="barbell-outline" label="Workout Settings" onPress={go('/settings/workout')} testID="open-workout-settings" />
        <ListRow icon="notifications-outline" label="Reminders" onPress={go('/settings/reminders')} testID="open-reminders" />
        <ListRow icon="heart-outline" label="Health" onPress={go('/health')} testID="open-health" />
        <ListRow icon="watch-outline" label="Fitness band" onPress={go('/health/band')} testID="open-band" />
        <ListRow icon="chatbubbles-outline" label="Coach Reps" onPress={go('/settings/coach-ai')} testID="open-coach-ai" />
        <ListRow icon="moon-outline" label="Theme" onPress={go('/settings/theme')} />
        <ListRow icon="language-outline" label="Language" onPress={go('/settings/language')} />
        <ListRow icon="share-outline" label="Export Data" onPress={go('/settings/export')} />
        <Section title="Guides" />
        <ListRow icon="information-circle-outline" label="How to get started" onPress={go('/settings/guide')} testID="open-guide" />
        <ListRow icon="clipboard-outline" label="Routine Help" onPress={go('/routines/help')} />
        <Section title="Help" />
        <ListRow icon="help-circle-outline" label="FAQ" onPress={go('/settings/faq')} />
        <ListRow icon="mail-outline" label="Contact Us" onPress={go('/settings/contact')} />
        <ListRow icon="bulb-outline" label="Feature Request" onPress={go('/settings/feature-request')} />
        <ListRow icon="barbell-outline" label="About" onPress={go('/settings/about')} />
        {FEATURES.coach && <><Section title="Reps Coach" /><ListRow icon="people-outline" label="Learn about Reps Coach" onPress={go('/settings/coach')} last /></>}
        {/* Dados de exemplo (2026-11-23): 90 dias de treinos variados só no aparelho, para testar telas e gráficos */}
        <Section title="Developer" />
        <Toggle label="Sample data (90 days)" subtitle="Varied workouts only on this device, never saved. Your real workouts stay as they are." value={sampleOn} onChange={setSampleOn} />
        <ListRow label="Log out" danger onPress={() => setAsk(true)} testID="logout" />
        <ListRow label="Delete Account" danger onPress={() => setDelAsk(true)} testID="delete-account" last />
      </ScrollView>
      <Dialog visible={delAsk} title="Delete your account?" message={`${tr("This permanently deletes your account and all your workouts, routines, measurements and notes. This can't be undone.")}\n\n${tr("If you subscribed to Reps Pro, deleting your account doesn't cancel it. Cancel it in your App Store or Google Play subscriptions to stop billing.")}`} onClose={() => setDelAsk(false)} actions={[{ label: 'Cancel' }, ...(pro ? [{ label: 'Manage subscription', onPress: () => { setDelAsk(false); manageSubscription(); } }] : []), { label: 'Delete forever', danger: true, onPress: async () => { setDelAsk(false); const e = await deleteAccount(); if (e) showToast(e); } }]} />
      <Dialog visible={ask} title="Log out?" message="You can sign back in whenever you like." onClose={() => setAsk(false)} actions={[{ label: 'Cancel' }, { label: 'Log out', danger: true, onPress: () => { setAsk(false); signOut(); } }]} />
    </Screen>
  );
}

/**
 * Liga o módulo compartilhado `rods-health` (repo RODSMAYNARD/rods-health) ao Reps.
 * Importar ESTE arquivo primeiro em toda rota de saúde e em quem usa `lib/health`: o módulo só funciona depois do configureHealth.
 */
import { configureHealth } from 'rods-health';
import '../i18n/bandText'; // textos em pt da Pulseira e das fontes de dados (Ajustes de Saúde)
import { BarChart, Btn, Dialog, Empty, Header, IconButton, Screen, Section, Sheet, TextLink, Toggle } from '../components/ui';
import { PlainText, Text } from '../components/Text';
import { DateScroller, DayHeader, weekdayShort } from '../components/WeekStrip';
import { toDisplayDist, toDisplayWeight } from './format';
import { locale, tr } from './i18n';
import { useStore } from './store';
import { colors, radius } from './theme';

configureHealth({
  appName: 'Reps',
  storageKey: 'reps:health:v1', // a mesma de antes: os dados já guardados continuam valendo
  colors, radius, tr, locale,
  routes: { integrations: '/settings/integrations', measures: '/profile/measures', editProfile: '/profile/edit' },
  useProfile: () => { const { profile } = useStore(); return { profile }; },
  toDisplayDist, toDisplayWeight, weekdayShort,
  ui: { Text, PlainText, Screen, Header, Btn, Empty, IconButton, Sheet, TextLink, BarChart, Dialog, Section, Toggle, DateScroller, DayHeader },
});

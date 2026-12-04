/**
 * Casamento de nomes de exercício por palavras, em qualquer ordem, com sinônimos (2026-12-04).
 * Usado pelo `resolveName` do Coach: a IA escreve "incline dumbbell press" e o catálogo diz "dumbbell incline bench press".
 * Função pura (sem React Native), para poder ser testada fora do app.
 */
const strip = (s: string) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

/** Frases do vocabulário de academia → como o catálogo escreve. Aplicadas depois de trocar hífen por espaço. */
const PHRASES: [RegExp, string][] = [
  [/\bsmith machine\b/g, 'smith'],
  [/\bmachine row\b/g, 'lever seated row'],
  [/\b(?:hip )?(abduction|adduction)(?: machine)?\b/g, 'lever seated hip $1'],
  [/\bchest press machine\b/g, 'lever chest press'],
  [/\bleg (extension|curl) machine\b/g, 'lever $1'],
  [/\bpec deck\b/g, 'lever seated fly'],
  [/\bcrossovers?\b/g, 'cross over'],
  [/\breverse lunges?\b/g, 'rear lunge'],
];
/** Equipamento que o pedido cita precisa existir no candidato (nunca troca halter por barra). */
const EQUIP = new Set(['dumbbell', 'barbell', 'cable', 'smith', 'lever', 'band', 'kettlebell', 'sled', 'ez']);
/** Palavras que o pedido pode citar sem que o catálogo as tenha (perde pontos, não elimina). Só vale com 3+ palavras. */
const SOFT = new Set(['glute', 'single', 'leg', 'standing', 'seated', 'overhead', 'one', 'arm', 'alternate', 'alternating', 'wide', 'close', 'grip']);
/** Variações que mudam o exercício: se o candidato as tem e o pedido não, ele perde pontos. */
const VARIANT = new Set(['incline', 'decline', 'upright', 'reverse', 'lying', 'kneeling', 'twisting', 'jump', 'behind', 'neck', 'one', 'single', 'alternate', 'isometric', 'assisted', 'weighted', 'zottman', 'concentration', 'preacher', 'hammer', 'spider', 'drag', 'stretch', 'pov', 'high', 'low', 'power', 'point', 'pro', 'upper']);

export function nameTokens(name: string): string[] {
  let s = strip(name).replace(/[^a-z0-9]+/g, ' ').trim();
  for (const [re, to] of PHRASES) s = s.replace(re, to);
  return s
    .split(' ')
    .filter(Boolean)
    .map((t) => (t === 'machine' ? 'lever' : t.length > 3 && t.endsWith('s') && !t.endsWith('ss') ? t.slice(0, -1) : t));
}

/** 0 = não casa; senão 30..56 (quanto maior, melhor). `q` = palavras do pedido, `k` = palavras do candidato. */
export function tokenScore(q: string[], k: string[]): number {
  if (!q.length || !k.length) return 0;
  const ks = new Set(k);
  const qs = new Set(q);
  let soft = 0;
  for (const t of qs) {
    if (ks.has(t)) continue;
    if (SOFT.has(t) && q.length >= 3 && !EQUIP.has(t)) soft += 1;
    else return 0;
  }
  if (soft > 1) return 0;
  let score = 56 - soft * 6;
  for (const t of ks) {
    if (qs.has(t)) continue;
    score -= VARIANT.has(t) ? 10 : 2;
  }
  return score >= 30 ? score : 0;
}

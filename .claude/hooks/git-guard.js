// Trava: várias conversas do Claude mexem neste projeto ao mesmo tempo.
// Bloqueia comandos que pegam TODOS os arquivos (e com isso o trabalho pela metade de outra conversa).
// Cada conversa deve adicionar só os arquivos que ela mudou: git add <caminho>.
let raw = '';
process.stdin.on('data', (c) => (raw += c));
process.stdin.on('end', () => {
  let cmd = '';
  try { cmd = JSON.parse(raw).tool_input?.command || ''; } catch { process.exit(0); }
  const bad = [
    /\bgit\s+add\s+(-A|--all|-u|--update)\b/,
    /\bgit\s+add\s+\.(\s|$|;|&|\|)/,
    /\bgit\s+add\s+\*/,
    /\bgit\s+commit\b[^|;&]*\s-[a-zA-Z]*a[a-zA-Z]*(\s|$)/,
    /\bgit\s+commit\s+[^|;&]*--all\b/,
    /\bgit\s+stash\b(?!\s+(list|show))/,
    /\bgit\s+(reset\s+--hard|checkout\s+--\s|checkout\s+\.|restore\s+\.|clean\s+-[a-z]*f)/,
  ];
  if (bad.some((r) => r.test(cmd))) {
    process.stderr.write(
      'Bloqueado pela trava do projeto: outras conversas podem ter mudanças não commitadas neste checkout. ' +
        'Use "git add <arquivo>" só com os arquivos que VOCÊ mudou, e não descarte/guarde mudanças de todos (stash, reset --hard, checkout ., clean).'
    );
    process.exit(2);
  }
  process.exit(0);
});

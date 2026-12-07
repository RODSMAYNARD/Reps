# Pulseira H59_9302 no Rod's Health (Reps, depois ProteinWay)

Data: 04/12/2026. Primeiro teste na pulseira de verdade em 07/12/2026 (ver "Pressão arterial"). Passos conferidos contra o QWatch (iguais). Medir só a frequência cardíaca ainda não foi testado.

## O que ficou pronto
- **Módulo portátil** `src/health/bands/` (sem nada do Reps): `index.ts` (API pública), `types.ts` (tipos normalizados `Battery`, `HeartRateSample`, `StepsInterval`, `DaySteps`) e `qc/` (protocolo, parsers, driver, ponte Bluetooth, testes). Um teste (`portable.test.ts`) falha se alguém importar algo de fora da pasta.
- **Protocolo** (`src/health/bands/qc/protocol.ts`): monta e confere os pacotes de 16 bytes, UUIDs, e os 5 comandos confirmados (hora, bateria, passos, histórico de batimentos, medir batimentos). Os pacotes gerados são idênticos, byte a byte, aos do log.
- **Leitura das respostas** (`parsers.ts`): bateria (68% = `03 44`), passos e distância por intervalo, batimentos (histórico e medição ao vivo, ex.: 75 bpm).
- **Driver** (`driver.ts`): procura só pulseiras `H59_…`, conecta, liga as notificações, acerta o relógio, e usa uma fila (um comando por vez, com tempo limite). Usa a biblioteca Bluetooth injetada, por isso dá para testar sem Bluetooth. `bleClient.ts` liga isso à biblioteca real e pede as permissões do Android.
- **Tela "Pulseira"** (só esta parte é do Reps: `src/components/BandScreen.tsx` + textos em `src/i18n/bandText.ts`; usa o módulo só pelo `index.ts`; rota `/health/band`, aberta em **Ajustes > Band**): cartão com nome, status, bateria, botões Sincronizar e Medir frequência cardíaca, resumo de passos/distância. Funciona junto com QWatch PRO e Gadgetbridge conectados (ver "Convivência com outros apps"). Em português e inglês, com o tema do Reps. Não usa código do Gadgetbridge.
- **Configuração:** dependência `react-native-ble-plx` no `package.json`, plugin no `app.json` (com `BLUETOOTH_SCAN` e `BLUETOOTH_CONNECT`). Precisa de **build de desenvolvimento**; não roda no Expo Go nem na web (a tela avisa).

## O que foi testado
`npm run test:bands` roda 21 testes (todos passam), sem Bluetooth:
- todos os 788 quadros do log fecham o checksum; comandos iguais aos do log;
- bateria 68%; dia 03/12 com 16 pacotes; batimento 75 bpm; histórico de FC com amostras plausíveis a cada 5 min;
- driver com pulseira falsa: conexão, fila, tempo esgotado, quadro com defeito ignorado, desconexão, busca.
Os quadros reais usados estão em `src/health/bands/qc/__tests__/fixtures/h59-notify.txt` (sem o endereço/MAC da pulseira).
Checagem de tipos feita só nos 3 arquivos puros (sem erros). **Não rodei** `tsc` do projeto inteiro nem `expo lint`, porque esta pasta não tem `node_modules`; a tela `BandScreen.tsx` nunca foi desenhada.

## Pontos que precisam da sua decisão ou atenção
1. **Diferença nos passos:** o README da pesquisa dizia que os passos do dia somavam 2.995. No log, o dia 03/12 soma **4.132 passos / 2.848 m** (16 pacotes) e 04/12 (parcial) chegou a 3.019. Os campos estão decodificados de forma consistente, mas confira na pulseira real contra o QWatch/Gadgetbridge antes de confiar no número.
2. **Calorias** vêm num campo cuja escala não está confirmada (parece centésimos de kcal). Marquei como experimental e a tela **não mostra**.
3. **Parar a medição de FC:** o log só mostra o comando de iniciar; o de parar não aparece, então **não envio** nenhum comando desconhecido para a FC. A pulseira deve encerrar sozinha; vale observar no teste. (Para a pressão arterial o log mostra o encerramento, `6a 05`, e ele é enviado; ver a seção abaixo.)
4. **Lockfile:** adicionei `react-native-ble-plx` ao `package.json`, mas **não** atualizei o `package-lock.json`. Antes do build rode `npx expo install react-native-ble-plx` (ou `npm install`) e commite o lock.
5. Sono, SpO2, estresse e VFC (serviço de dados grandes `de5bf728…`) **não** foram implementados: o formato ainda é inferido.
6. Os dados lidos ainda não entram no módulo de saúde compartilhado (`rods-health`); a tela guarda só o último resumo no aparelho. Integrar exige mexer naquele repo (decisão sua).
7. Para publicar na loja, ver a licença do protocolo QC (nota do README da pesquisa).

## Pressão arterial (2026-12-06)
Decifrada a partir do tráfego Bluetooth do QWatch PRO (log HCI do Android, só leitura), com duas medições anotadas: **108/68** e **109/74**.
- Iniciar: `69 05 25 00…` (comando `0x69`, tipo `05`). O byte `0x25` foi igual nas duas medições; **não sei o que significa** (talvez um parâmetro do usuário, como a idade). Fica como argumento de `cmdBloodPressureStart(param = 0x25)`.
- Resposta: `69 05 <erro> <FC> <sistólica> <diastólica> <2 bytes que variam> 00…`. Zeros enquanto mede; em ~25 s aparecem o valor e a FC (por exemplo `69 05 00 4b 6c 44…` = FC 75, 108/68). Os 2 bytes variáveis não foram interpretados.
- Encerrar: `6a 05 00…`, enviado ao fim (sem esperar resposta), como o QWatch faz.
- O resultado só é aceito se plausível (sistólica 60-260, diastólica 30-160, sistólica > diastólica).
- Testes: 6 novos (comandos byte a byte, quadros reais do log, ignora zeros e quadros de FC, valor implausível, timeout encerra a medição). Total: 28.
- A tela Pulseira ganhou **Measure blood pressure** (≈30 s) e guarda a última medição só no aparelho. **Não** grava no Health Connect (isso exigiria a permissão de escrita de pressão e build novo).
- **Testado na pulseira real pelo Reps em 07/12/2026** (build de desenvolvimento): busca, conexão, bateria 62%, 551 passos / 0,37 km e pressão **124/80** (FC 69). Comparação com o QWatch PRO ("Uma medida chave") ~5 min depois: **123/78**, FC 69 (diferença de 1/2 mmHg) e os mesmos **551 passos**. Não é um dispositivo médico.
- O QWatch também mostra uma pressão **automática de hora em hora** guardada na pulseira (ex.: 129/84 às 08:00). O Reps não lê esse histórico (ver a seção abaixo).

## Pressão "automática de hora em hora" do QWatch (investigado em 07/12/2026)
**Não implementado, de propósito.** No tráfego capturado, a pulseira envia só **um número por hora**, e o QWatch mostra um par (sistólica/diastólica). Os pares exibidos não aparecem em nenhuma resposta da pulseira, então tudo indica (inferência) que o app os calcula.
- Pedido: `0d 00…`. Resposta: `0d 00 AA MM DD <intervalo em min> <mapa de 24 bits das horas, little-endian>`, depois `0d 01 <um valor por hora>`, e `0d ff` quando não há mais.
- Exemplos reais: 06/12 20h = `0x43` (67), QWatch mostra 124/89; 06/12 21h = `0x4e` (78), QWatch mostra 128/85. O 67 é igual à frequência cardíaca das 20:00; o 78 não bate com a das 21:00 (71), então o significado exato do número não está confirmado.
- Depois de ler, o QWatch envia `0e 00…`, e a resposta seguinte vem vazia (`0d ff`): parece apagar o que foi lido. **O Reps não deve enviar `0e`.**
- Ajuste do intervalo: `0c 01` lê (`0c 01 01 00 00 17 3b 3c` = ligado, 00:00 a 23:59, a cada 60 min).
- A medição manual (`69 05`) é diferente: o par vem da própria pulseira.

## Medição automática ao abrir a tela (07/12/2026)
- Com a pulseira já pareada, abrir a tela Pulseira reconecta, sincroniza os passos e mede a pressão sozinho (no máximo a cada 10 minutos). Sair da tela solta a pulseira.
- Histórico das medições (até 100, a tela mostra 10) guardado só no aparelho (`reps:band:bp-history`). Regras em `src/health/bands/history.ts` (portátil, com testes).
- Conferido no celular: sem nenhum toque, 124/76 (71 bpm) e 570 passos. O intervalo de 10 minutos foi conferido só por teste automático.
- Com o app fechado não mede: exigiria serviço nativo e build novo.

## Como testar no celular (Android)
1. Não precisa fechar o QWatch PRO nem o Gadgetbridge. Se a busca não achar a pulseira, é porque um deles a está usando: use o campo de endereço (Android).
2. Gere um build de desenvolvimento (precisa da sua autorização; não rodei nenhum) e abra o app.
3. **Ajustes > Band > Search for band** (acorde a pulseira tocando na tela). Aceite as permissões de Bluetooth.
4. Toque em **Connect**: deve aparecer "Connected" e a bateria (compare com o app original).
5. **Sync**: compare passos/distância com o QWatch. **Measure heart rate**: mantenha a pulseira justa e espere até ~40 s.
6. Se não conectar, acorde a pulseira, deixe por perto e confira o Bluetooth.

## Convivência com outros apps (testado em 2026-12-07, Android)
A afirmação inicial de que "a pulseira só fala com um app por vez" estava **errada**. No Android, os apps do mesmo celular dividem uma só conexão Bluetooth.
- Com Gadgetbridge e QWatch PRO conectados, o Reps conectou (pela pulseira já pareada), sincronizou passos e mediu a pressão (122/77, 120/79).
- **A busca não acha** uma pulseira que outro app está usando (conferido: busca de 12 s vazia). A `react-native-ble-plx` no Android só lista conexões feitas por ela mesma.
- Saída para o primeiro pareamento: **conectar pelo endereço** (aparece no cartão da busca quando nada é encontrado; endereço visível no QWatch PRO, aba Dispositivo, ou no Gadgetbridge). Testado: conectou, sincronizou e mediu (123/76).
- Como todos recebem as respostas uns dos outros, o driver filtra por comando e, nas medições, por tipo. Se dois apps pedirem os **mesmos passos ou a mesma medição ao mesmo tempo**, as respostas podem se misturar (não observado).
- iOS: não testado; o campo de endereço não aparece (o iOS não usa endereço).

## Medição com o app fechado (código pronto em 2026-12-07, **ainda não testado**)
- `expo-background-task` + `expo-task-manager` (WorkManager): pede para rodar a cada 60 min; o Android pode atrasar ou pular, conforme a economia de bateria do fabricante.
- Regra no módulo (`background.ts`, 4 testes): pula se há medição de menos de 45 min; conecta pelo endereço pareado, mede, desconecta; se a tela já está conectada, usa a conexão dela.
- Lado do app: `src/lib/band.ts`, importado pelo novo `index.js` (a tarefa precisa existir antes das rotas). Um driver único para tela e tarefa.
- Tela: chave "Medir com o app fechado" (ligada por padrão quando há pulseira; só Android) e "Última vez com o app fechado" para conferir.
- **Exige build novo.** No app instalado antes disso a chave aparece desligada, com "Precisa da versão mais nova do app" (conferido; o resto continua funcionando).
- Testar com um build `preview`: o build de desenvolvimento depende do computador para carregar o código.
- A conferir no aparelho: se roda com o app fechado, de quanto em quanto tempo, e se os temporizadores da medição funcionam sem tela.

## Como copiar para outro app (ProteinWay)
1. Copie a pasta `src/health/bands/` inteira (inclui testes e a fixture) para o mesmo caminho no outro app. Ela só depende de `react-native` e, opcionalmente, de `react-native-ble-plx`.
2. No outro app: instale `react-native-ble-plx` (`npx expo install react-native-ble-plx`), adicione o plugin no `app.json` (veja o do Reps: `isBackgroundEnabled: false`, `neverForLocation: true`, texto do Bluetooth) e as permissões Android `BLUETOOTH_SCAN` e `BLUETOOTH_CONNECT`. Precisa de build de desenvolvimento.
3. Use pela API pública: `import { createBandDriver, ensureBlePermissions, pickDay } from '.../health/bands'`. `createBandDriver()` devolve `null` onde não há Bluetooth nativo.
4. Faça a tela do próprio app (use `src/components/BandScreen.tsx` do Reps como modelo; troque tema, textos e armazenamento). Não copie o `bandText.ts`: lá só tem as traduções do Reps.
5. Para testar: copie o script `test:bands` do `package.json` (Node 22.18+ ou 24, sem Jest).
6. Mantenha uma só cópia como fonte (hoje o Reps); depois pode virar o repo `rods-health` ou pacote próprio.

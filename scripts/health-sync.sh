#!/usr/bin/env bash
# Atualiza o pacote rods-health no Reps SEM quebrar o Metro (2026-12-04).
# Problema antigo: `npm install github:RODSMAYNARD/rods-health` APAGA e recria node_modules/rods-health com o Metro rodando;
# o mapa de arquivos do Metro fica velho ("Unable to resolve rods-health/src/...", tela branca) e era preciso reiniciar tudo.
# Solução: (1) atualiza só o package-lock (sem tocar em node_modules) e (2) copia os arquivos NO LUGAR (o Metro enxerga como edição).
# Uso: 1) editar C:/Claude/rods-health, commitar e dar push;  2) bash scripts/health-sync.sh
set -e
cd "$(dirname "$0")/.."
SRC=/c/Claude/rods-health
if [ -n "$(git -C "$SRC" status --porcelain src)" ]; then echo "AVISO: rods-health tem mudanças não commitadas (o lock vai apontar para o último commit enviado)"; fi
git -C "$SRC" fetch -q origin
if [ "$(git -C "$SRC" rev-parse HEAD)" != "$(git -C "$SRC" rev-parse @{u})" ]; then echo "ERRO: dê push no rods-health antes (HEAD != origin)"; exit 1; fi
npm install github:RODSMAYNARD/rods-health --package-lock-only --ignore-scripts >/dev/null 2>&1
mkdir -p node_modules/rods-health/src
cp -r "$SRC/src/." node_modules/rods-health/src/
cp "$SRC/package.json" node_modules/rods-health/package.json
echo "rods-health $(git -C "$SRC" rev-parse --short HEAD) sincronizado (lock atualizado, node_modules copiado no lugar, Metro intacto)"

#!/usr/bin/env bash
# Installe Chromium pour Playwright sans dépendre des dépôts de paquets tiers de la machine GitHub.
# « playwright install --with-deps » lance « apt-get update », qui échoue dès qu'un dépôt préinstallé et sans
# rapport (packages.microsoft.com, 403 le 13/12/2026) ne répond pas. On écarte ces dépôts, puis on réessaie
# jusqu'à trois fois : les dépendances de Chromium viennent toutes des dépôts Ubuntu.
set -u
for f in /etc/apt/sources.list.d/*; do
  [ -f "$f" ] && grep -q "packages.microsoft.com" "$f" && sudo rm -f "$f" && echo "dépôt écarté : $f"
done
for i in 1 2 3; do
  python -m playwright install --with-deps chromium && exit 0
  echo "Installation du navigateur : essai $i raté, nouvel essai dans 20 s"
  sleep 20
done
echo "Installation du navigateur impossible après trois essais"
exit 1

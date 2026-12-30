#!/bin/bash
# Vérification d'une sauvegarde miroir d'archetype-foot (lecture seule sur GitHub).
set -euo pipefail
M=archetype-foot.git
DATE=$(date -u +%Y%m%dT%H%M%SZ)
echo "== 1. Intégrité des objets (git fsck --full --strict)"
git -C $M fsck --full --strict --no-progress 2>&1 | tee fsck.txt | tail -3
echo "fsck_exit=${PIPESTATUS[0]}"
echo "== 2. Références : miroir contre GitHub (git ls-remote)"
git ls-remote https://github.com/Patzaza81/archetype-foot | sort -k2 > refs_github.txt
git -C $M for-each-ref --format='%(objectname)	%(refname)' | sort -k2 > refs_miroir.txt
echo "refs GitHub: $(wc -l < refs_github.txt)  refs miroir: $(wc -l < refs_miroir.txt)"
# HEAD est symbolique dans ls-remote ; on compare le reste
grep -v "	HEAD$" refs_github.txt > refs_github_sans_head.txt
if diff -q refs_github_sans_head.txt refs_miroir.txt; then echo "REFS_IDENTIQUES"; else echo "REFS_DIFFERENTES (commits arrivés pendant la copie ?)"; diff refs_github_sans_head.txt refs_miroir.txt | head; fi
echo "== 3. Bundle unique (toutes les références)"
git -C $M bundle create ../archetype-foot-$DATE.bundle --all 2>&1 | tail -1
git -C $M bundle verify ../archetype-foot-$DATE.bundle 2>&1 | tail -1
sha256sum archetype-foot-$DATE.bundle | tee archetype-foot-$DATE.bundle.sha256
echo "== 4. Restauration à blanc depuis le bundle"
rm -rf restauration_test && git clone -q --mirror archetype-foot-$DATE.bundle restauration_test/depot.git
git -C restauration_test/depot.git for-each-ref --format='%(objectname)	%(refname)' | sort -k2 > refs_restaurees.txt
if diff -q refs_miroir.txt refs_restaurees.txt; then echo "RESTAURATION_REFS_IDENTIQUES ($(wc -l < refs_restaurees.txt))"; else echo "RESTAURATION_DIFFERENTE"; fi
git -C restauration_test/depot.git fsck --full --no-progress 2>&1 | tail -1; echo "fsck_restaure_exit=${PIPESTATUS[0]}"
git clone -q restauration_test/depot.git restauration_test/checkout
cd restauration_test/checkout
echo "main restauré: $(git rev-parse HEAD)  arbre: $(git rev-parse HEAD^{tree})"
echo "fichiers: $(git ls-files | wc -l)"
git ls-files -s | sha256sum | awk '{print "empreinte_index_main: "$1}'
cd ../..
du -sh $M archetype-foot-$DATE.bundle restauration_test
echo "$DATE" > derniere_sauvegarde.txt

# Journal gelé de Best sélection (Patrick, 18/12/2026)

Best sélection (onglet d'Analyse Verdict, `calculerBestSelection` dans `archetype_verif.js`) était recalculé à chaque affichage et jamais
enregistré : aucun bilan réel n'était possible. Demande de Patrick : « crée un journal pour suivre ces résultats ».

- Code : `verif_best_journal.py` refait EXACTEMENT le même choix en Python sur `data/verif_pronostics/page_verif.json` (mêmes 9 marchés dans
  le même ordre, 5 au plus par marché et par jour de Douala, un match pris une seule fois, note de la matrice figée, même départage).
  Le test `tests/test_verif_best_journal.py::test_meme_choix_que_la_page` compare le choix Python à celui de la page (node) : 52/52 identiques le 18/12/2026.
- Journal : `data/verif_pronostics/best_selection/journal_AAAA-MM.jsonl`, en ajout seulement ; une ligne seulement quand le pronostic d'un
  match change ; un match sorti de Best sélection avant son coup d'envoi reçoit une ligne de retrait et ne compte plus. Seule la dernière
  ligne gelée AVANT le coup d'envoi compte. Bilan réel par marché : `data/verif_pronostics/best_selection/bilan.json`.
- Pipeline : étape « Best sélection (journal gelé, hors tickets) » après Trident. Rien ne change sur la page ni dans l'onglet Catégories.

## Reconstitution d'avant le journal (étude, PAS un bilan réel) : `etudes/best_selection_2026_12/`
Choix de Best sélection rejoué jour par jour sur les paris gelés de Catégories (dernier état avant le coup d'envoi) et leurs critères
enregistrés avant le match, notés avec la matrice figée. Moins de 3,5 buts : 41/53 (77,4 %) du 05/12 au 17/12 (matrice figée en service),
contre 134/179 (74,9 %) pour tous les moins de 3,5 de Catégories ; 78/92 (84,8 %) depuis le 25/11, chiffre trop flatteur (la matrice figée a
été calculée sur les paris du 25/11 au 03/12). Tous marchés depuis le 05/12 : 140/217 (64,5 %).

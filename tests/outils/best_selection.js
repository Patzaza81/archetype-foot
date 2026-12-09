// Exécute calculerBestSelection de archetype_verif.js sur page_verif.json (fonctions extraites du fichier, affichage neutralisé).
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8"); const page = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const prendre = (debut) => { const i = src.indexOf(debut); if (i < 0) throw new Error(debut); let j = src.indexOf("\n", i), prof = 0, k = i;
  for (; k < src.length; k++) { const c = src[k]; if (c === "{" || c === "[" || c === "(") prof++; else if (c === "}" || c === "]" || c === ")") { prof--; if (prof === 0 && (src[k + 1] === "\n" || src[k + 1] === ";")) { k++; break; } } }
  return src.slice(i, k + 1); };
const code = ["function horaire", "const MARCHES_BEST", "function scoreBest", "function candidatBest", "function calculerBestSelection"].map(prendre).join("\n");
const jourFr = (s) => s; const meilleurCombine = () => null; const tendanceMatch = () => null;
const f = new Function("jourFr", "meilleurCombine", "tendanceMatch", code + "\nreturn calculerBestSelection;")(jourFr, meilleurCombine, tendanceMatch);
const r = f(page); const out = {}; r.forEach((v, k) => { out[k] = { marche: v.pari.marche, groupe: v.marche, rang: v.rang, jour: v.jour }; });
console.log(JSON.stringify(out));

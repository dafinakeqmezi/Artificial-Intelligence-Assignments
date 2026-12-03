# 4. Metaheuristics: Local Search — Torso Decompositions (ESA SpOC‑3)

**Kërkesa:** të zgjidhet problemi [Torso Decompositions](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)
duke aplikuar algoritme metaheuristike.

Algoritmet janë aplikuar **me rend**, secili duke vazhduar nga fronti që la i mëparshmi, dhe pas secilit
është matur score‑i zyrtar:

**heuristikë greedy → Hill Climbing → GRASP → Simulated Annealing → Algoritëm Evolutiv → Neuroevolucion**

| Instanca | n | m | **Score final (zyrtar)** | Vektorë |
|---|---|---|---|---|
| easy → `small-graph`   | 1357 | 2 280   | **−1 829 923** | 20 |
| medium → `medium-graph` | 1399 | 13 799  | **−1 721 174** | 20 |
| hard → `large-graph`   | 2426 | 253 895 | **−5 481 473** | 20 |

Score‑i është negativ në të gjitha instancat, sepse platforma e ESA‑s e jep si `−hypervolume`
(sa më i vogël, aq më mirë). Vlerat janë llogaritur lokalisht me një port të kodit zyrtar të vlerësimit;
nuk janë dorëzuar në platformë.

## 1. Problemi dhe vlerësimi zyrtar

Hyrja është një graf i padrejtuar me nyjet `0..n−1`. Zgjidhja është `x = [p_1, …, p_n, t]`: një
permutacion i nyjeve dhe një prag `t`.

* Nyjet eliminohen sipas permutacionit. Kur eliminohet `u`, fqinjët e saj të mbetur lidhen mes vete
  (fill‑in). `d(u)` është numri i fqinjëve të mbetur në atë çast.
* **Torso** janë `n − t` nyjet e fundit. **Gjerësia** është `max d(u)` brenda torsos.
* Dy objektiva: torso sa më e madhe (min `t`) dhe gjerësi sa më e vogël. Dorëzohen deri në 20 zgjidhje.

Kodi i vlerësimit të ESA‑s (i lidhur te faqja e secilit problem) kthen `[width, t]` dhe:

* nëse **ndonjë** nyje e permutacionit, edhe para `t`, ka `d > 500`, atëherë `width = 501`;
* score‑i i leaderboard‑it është `−hypervolume` i pikave `(width, t)` me pikë reference **`(n, n)`**.

Prandaj kufiri teorik është `−n²` (−1 841 449, −1 957 201 dhe −5 885 476), dhe një zgjidhje e rastit te
`small-graph` jep rreth −1.70 milion. `torso_core.official_fitness` është port i drejtpërdrejtë i këtij kodi
dhe përdoret për verifikimin e çdo dorëzimi.

## 2. Modelimi

### Teorema e frontit: një permutacion jep një front të tërë

Le të jetë `parent(u)` fqinji i parë i `u` pas saj në grafin e mbushur (pema e eliminimit). Çdo renditje
topologjike e pemës jep të njëjtin graf të mbushur, pra të njëjtat `d(u)`. Për

```
a(u) = max d(v) për v në shtegun u → rrënjë
```

bashkësia `{u : a(u) ≤ w}` është e mbyllur nga lart, prandaj mund të vihet në fund të permutacionit.
Renditja sipas `a(u)` zbritëse është topologjike dhe jep njëkohësisht, për **çdo** gjerësi `w`:

```
t(w) = #{u : a(u) > w}
```

Pasoja:

* një vlerësim i vetëm (1–8 ms) jep të 501 pikat e frontit të një permutacioni;
* sipërfaqja nën shkallë është `Σ a(u)`, pra problemi dy‑objektivësh kthehet në objektiv skalar;
* çdo permutacion "normalizohet" falas në formën më të mirë të tij (`torso_core.normalize`).

### Vlerësimi i shpejtë

`N⁺(u)` e një nyjeje bashkohet vetëm te prindi i saj, prandaj mjaftojnë `n` operacione OR mbi bitset‑e
(`torso_core.eliminate`): 1.2 ms për easy, 1.5 ms për medium, 7.5 ms për hard.

### Objektivi për një gjerësi të synuar

Score‑i me 20 pika është `Σ_i (w_{i+1} − w_i) · (n − t(w_i))`. Pra për secilën nga 20 gjerësitë e
zgjedhura duhet torso sa më e madhe. Kërkimi lokal minimizon

```
key_w = t(w) + Σ_u min(max(a(u) − w, 0), K) / (K · (n + 1))
```

Termi i dytë është më i vogël se 1 dhe e drejton kërkimin nëpër pllaja. 20 gjerësitë zgjidhen me
programim dinamik ekzakt (`torso_core.select_k`) dhe rizgjidhen pas çdo raundi.

### Heuristika konstruktive: fshirja nga rrënja

Permutacioni ndërtohet nga fundi. Nyja `u` e vendosur para torsos `T` ka `d(u) = |N(C_u) ∩ T|`, ku `C_u`
është komponenta e saj jashtë `T`. Kostoja është madhësia e **kufirit** të komponentës, prandaj torso e
madhe me gjerësi të vogël do të thotë: fshije grafin duke e mbajtur kufirin të vogël sa më gjatë.
Rregulli greedy vendos nyjen që e rrit kufirin më së paku: `Δ(u) = [u ka fqinjë jashtë T] − priv(u)`,
ku `priv(u)` është numri i nyjeve të kufirit që mbyllen kur vendoset `u` (`construct.Sweeper`, 25–65 ms).

### Fqinjësia (e përbashkët për fazat 1–4)

Punohet në rendin e fshirjes; torso për `w` është fillimi i tij dhe "muri" është pozita ku mbaron.

| Lëvizja | Përshkrimi |
|---|---|
| **R** ruin & recreate | mbahet pjesa deri pak para murit, fshihen sërish 10–300 nyje me rregullin greedy + zhurmë |
| **I** insert | një nyje afër murit zhvendoset (futje në torso ose nxjerrje nga torso) |
| **B** block | një bllok prej 2–8 nyjesh zhvendoset si njësi |

Lëvizja zgjidhet me probabilitet proporcional me sukseset e saj. Permutacionet me `d > 500` riparohen
duke rirenditur prefiksin me min‑degree (rendi para torsos nuk ndikon te torso).

## 3. Algoritmet, me rend

| Faza | Algoritmi | Skedari | Thelbi |
|---|---|---|---|
| 0 | Baseline | `construct.py` | permutacion i rastit dhe **min‑degree** |
| 1a | Heuristikë greedy | `stage1_hill_climbing.py` | fshirja nga rrënja me dy rregulla dore, me shumë fillime të randomizuara |
| 1b | **Hill Climbing** | `stage1_hill_climbing.py` | për çdo gjerësi të synuar: pranohet fqinji i parë që nuk është më i keq (edhe lëvizjet anësore) |
| 2 | **GRASP** (reactive) | `stage2_grasp.py` | çdo iteracion: (1) ndërtim greedy i randomizuar nga e para, ku në çdo hap zgjidhet rastësisht një nyje nga lista e kufizuar e kandidatëve `RCL = {u : s(u) ≥ s_max − α(s_max − s_min)}`; (2) hill climbing mbi zgjidhjen e ndërtuar. `α` zgjidhet nga `{0, 0.01, 0.02, 0.05, 0.1, 0.2}` me probabilitet `∝ (D_min / D_i)^10`, ku `D_i` është cilësia mesatare e ndërtimeve me `α_i` |
| 3 | **Simulated Annealing** | `stage3_simulated_annealing.py` | e njëjta fqinjësi, pranim sipas Metropolis‑it `exp(−Δ/T)`, ftohje gjeometrike 1.5 → 0.02 (njësia: nyje të torsos) |
| 4 | **Algoritëm evolutiv** | `stage4_evolutionary.py` | gjenetik me **nisha** (një për gjerësi, si MAP‑Elites) dhe **ishuj**; kryqëzim one‑point në rendin e fshirjes (maja e pemës nga prindi A, pjesa tjetër sipas B); mutacion R/I/B; fëmija zëvendëson banorin e çdo nishe ku është më i mirë |
| 5a | **Neuroevolucion** | `stage5_neuroevolution.py` | evoluohen peshat e një rrjeti (8 veçori → 8 tanh → 1, plus term linear; 88 parametra) që jep prioritetin e fshirjes; `(3+9)`‑ES me vetëpërshtatje të σ; 16 ishuj, secili i specializuar për një brez gjerësish |
| 5b | NE + kërkim lokal | `stage5_neuroevolution.py` | rrjetet e evoluara zëvendësojnë rregullin e dorës brenda lëvizjes R të simulated annealing‑ut |

Rrjeti niset nga rregulli i dorës (shtresa dalëse zero), prandaj individi i parë e riprodhon heuristikën
e fazës 1a dhe evolucioni vetëm mund ta përmirësojë. Të gjitha fazat punojnë në 16 procese paralele dhe
ndajnë një arkiv: për çdo gjerësi `w = 0..500`, `t` më i vogël i gjetur dhe permutacioni i tij.

## 4. Rezultatet

Ekzekutimi: `python run_all.py easy medium hard` (16 bërthama, rreth 9–10 min për instancë). Tabela tregon
score‑in zyrtar me 20 pika **pas** secilës fazë.

| Pas fazës | easy (`small-graph`) | medium (`medium-graph`) | hard (`large-graph`) | Koha |
|---|---|---|---|---|
| permutacion i rastit | −1 701 109 | −1 256 302 ¹ | −4 670 050 ¹ | |
| 0 · min‑degree | −1 813 185 | −1 603 300 | −4 804 429 | 1 s |
| 1a · greedy (fshirje nga rrënja) | −1 829 915 | −1 695 843 | −5 401 675 | 8 s |
| 1b · **hill climbing** | −1 829 923 | −1 712 070 | −5 417 236 | 80 s |
| 2 · **GRASP** | −1 829 923 | −1 712 070 | −5 417 746 | 60 s |
| 3 · **simulated annealing** | −1 829 923 | −1 714 167 | −5 418 644 | 100 s |
| 4 · **algoritëm evolutiv** | −1 829 923 | −1 718 434 | −5 452 389 | 90 s |
| 5a · **neuroevolucion** | −1 829 923 | −1 719 547 | −5 478 645 | 90 s |
| 5b · NE + kërkim lokal | **−1 829 923** | **−1 721 174** | **−5 481 473** | 100 s |

¹ Permutacioni i rastit ka `d > 500`, prandaj vlen vetëm pika `(501, 0)`.

![frontet dhe score-i pas cdo faze](results/fronts_and_stages.png)

Çfarë tregojnë numrat:

* **Ndërtimi vlen më së shumti.** Kalimi nga min‑degree te fshirja nga rrënja jep fitimin më të madh në
  të tri instancat (hard: −4.80 → −5.40 milion në 8 sekonda).
* **easy** ngopet te hill climbing: asnjë fazë tjetër nuk gjen diçka më të mirë.
* **GRASP shton pak ose asgjë** (easy 0, medium 0, hard +510). Ai nis çdo iteracion nga një zgjidhje e re,
  dhe 5 sekonda hill climbing mbi të nuk e arrijnë frontin që faza 1 e ka përmirësuar për 40 sekonda nga
  zgjidhjet më të mira. Te hard, 45 ndërtime të randomizuara e përmirësuan frontin në nivele të veçanta;
  te medium 2 kërkime lokale e përmirësuan frontin e plotë (me 2 njësi), por jo 20 pikat e zgjedhura. Vlerat e `α` u
  përdorën pothuajse njëtrajtësisht, pra asnjëra nuk ndërton dukshëm më mirë se të tjerat.
* **medium:** pas hill climbing (+16 227), fitimet vijnë nga simulated annealing (+2 097), algoritmi
  evolutiv (+4 267), neuroevolucioni (+1 113) dhe NE + kërkim lokal (+1 627).
* **hard:** kërkimi lokal me rregullin e dorës shton pak (hill climbing +15 561, simulated annealing +898).
  Kërcimet e mëdha vijnë nga **algoritmi evolutiv (+33 745)** dhe **neuroevolucioni (+26 256)**. Grafi ka
  tri klika (K500, K400, K300); kryqëzimi kombinon maja të mira pemësh nga gjerësi fqinje, dhe rrjeti mëson
  në çfarë rendi t'i fshijë klikat, gjë që rregulli i dorës nuk e di. Për gjerësi ≥ 298 pikat përputhen me
  kufirin `t ≥ Σ_K max(0, |K| − (w+1))`, pra janë optimale.
* **Kufiri prej 20 pikash kushton.** Me të gjitha pikat e frontit score‑i do të ishte −1 724 359 (medium)
  dhe −5 500 866 (hard).

### 20 vektorët e dorëzuar

Çdo dorëzim ka saktësisht 20 vektorë vendimi. Pikat `(width, t)`:

* **easy:** (0,1356) (1,1084) (2,1068) (3,1044) (4,1012) (5,972) (6,924) (7,867) (8,776) (9,678) (10,574)
  (11,465) (12,352) (13,236) (14,118) (15,0), plus 4 vektorë plotësues (1,1085) (6,925) (10,575) (15,1)
* **medium:** (8,1352) (21,1327) (35,1301) (49,1277) (65,1249) (80,1223) (94,995) (95,899) (100,870)
  (113,847) (125,817) (142,786) (153,759) (165,732) (181,695) (200,655) (219,553) (230,508) (241,467) (255,0)
* **hard:** (24,2261) (39,2178) (57,1985) (78,1841) (92,1686) (108,1276) (127,1112) (147,1029) (162,931)
  (174,824) (195,717) (217,624) (241,504) (267,411) (298,303) (331,236) (365,168) (399,100) (449,50) (499,0)

**Pse easy ka 16 pika të frontit dhe 4 plotësuese.** Një pikë vlen vetëm nëse nuk dominohet, pra pikat e
dobishme kanë gjerësi të ndryshme. Te easy gjithë grafi (`t = 0`) arrihet me gjerësi 15, prandaj çdo pikë
me gjerësi ≥ 16 dominohet nga `(15, 0)`. Mbeten vetëm gjerësitë 0–15, pra më së shumti 16 pika të dobishme,
dhe të 16‑tat janë në dorëzim. 4 vektorët e tjerë janë të njëjtat permutacione me prag `t + 1`; janë zgjidhje
të vlefshme, por të dominuara, dhe nuk e ndryshojnë score‑in. Njëzet pika që nuk dominojnë njëra‑tjetrën do
të kërkonin heqjen e `(15, 0)`, pra score më të keq. Te medium dhe hard të 20 vektorët janë pika të frontit.

### Krahasim me leaderboard‑in

Vlerat më të mira të leaderboard‑it, të lexuara nga faqet e problemeve më 03.12.2026:

| Problemi | Vendi i parë | Rezultati ynë | Ku do të binte |
|---|---|---|---|
| `small-graph`  | −1 829 919 | −1 829 923 | mbi vendin e parë (4 njësi) |
| `medium-graph` | −1 745 122 | −1 721 174 | mes vendit 5 (−1 725 223) dhe 6 (−1 661 858) |
| `large-graph`  | −5 493 062 | −5 481 473 | mes vendit 2 (−5 491 042) dhe 3 (−5 479 264) |

Te medium mbetet hapësirë: vendi i parë është 23 948 njësi më mirë.

## 5. Verifikimi

`python selftest.py` kontrollon në mënyrë të pavarur:

1. shembullin e faqes së detyrës (torso 4, gjerësi 2);
2. vlerësuesin e shpejtë kundrejt portit të kodit zyrtar, për çdo prag `t` (3 318 vlerësime në 150 grafe të rastit);
3. teoremën e frontit (3 891 pika, të rivlerësuara me kodin zyrtar);
4. hypervolume‑in kundrejt numërimit të qelizave dhe zgjedhjen e pikave (DP) kundrejt kërkimit të plotë;
5. të tri dorëzimet në `results/`: permutacione të vlefshme, saktësisht 20 vektorë, asnjë `d > 500`,
   dhe score i barabartë me atë të ruajtur.

## 6. Skedarët dhe ekzekutimi

```
torso_core.py                   grafi, vleresimi i shpejte, porti i fitness-it zyrtar, score, DP, arkivi
construct.py                    fshirja nga rrenja (rregull linear ose rrjet neural), min-degree
common.py                       objektivi key_w, fqinjesia R/I/B, riparimi i prefiksit
stage1_hill_climbing.py         faza 1: heuristika greedy + hill climbing
stage2_grasp.py                 faza 2: GRASP (ndertim greedy i randomizuar me RCL + hill climbing)
stage3_simulated_annealing.py   faza 3: simulated annealing
stage4_evolutionary.py          faza 4: algoritem gjenetik me nisha dhe ishuj
stage5_neuroevolution.py        faza 5: neuroevolucion
run_all.py                      te gjitha fazat me rend, score pas secilit, dorezimi + verifikimi
selftest.py, plots.py           verifikimi i pavarur, grafiket
data/                           easy.gr, medium.gr, hard.gr (nga github.com/esa/SpOC3)
results/                        submission_*.json, *_log.txt, *_stats.json, *_archive.json, *_networks.npy
```

```bash
pip install numpy matplotlib
python run_all.py easy medium hard      # ekzekutimi i plote (~28 min ne 16 berthama)
python run_all.py medium --scale 0.3    # buxhet kohor me i vogel
python selftest.py                      # verifikimi
python plots.py                         # grafiket
```

Dorëzimi: `results/submission_{easy,medium,hard}.json` ngarkohen në https://optimise.esa.int/submit.

**Shënim:** fazat kanë kufi kohor dhe punojnë në procese paralele, prandaj një ekzekutim i ri jep vlera
pak të ndryshme. Numrat e këtij dokumenti janë ata të ekzekutimit të ruajtur në `results/`.

# Detyra 4: Search Trees

Pemët e kërkimit për **8-Puzzle**, **Missionaries and Cannibals** dhe **Rotating Workforce Scheduling**.

**Literatura:** AIMA, kap. 3.1–3.4 (formulimi i problemit, pema e kërkimit, gjendjet e përsëritura, BFS/DFS/IDDFS); Musliu, *Basic Concepts of Problem Solving* dhe *Uninformed Search*; Musliu, Gärtner & Slany (2002), *Efficient generation of rotating workforce schedules*, Discrete Applied Mathematics 118.

## Struktura

| Skedari | Përmbajtja |
|---|---|
| [`search_tree.py`](search_tree.py) | Moduli i përbashkët: `Problem`, `Node`, `build_tree`, BFS/DFS/IDDFS mbi pemë, eksporti në TXT, DOT dhe PNG |
| [`eight_puzzle.py`](eight_puzzle.py) | 8-Puzzle |
| [`missionaries_cannibals.py`](missionaries_cannibals.py) | Missionaries and Cannibals |
| [`rotating_workforce.py`](rotating_workforce.py) | Rotating Workforce Scheduling |
| [`run_all.py`](run_all.py) | Ndërton të tri pemët |
| [`output/`](output/) | Pemët e gjeneruara: `.png` (figura), `.txt` (pemë ASCII), `.dot` (Graphviz) dhe daljet e programeve |

```bash
python run_all.py                       # ose secili veç e veç:
python eight_puzzle.py --depth 4 --dup path
python missionaries_cannibals.py --dup graph      # ose --dup path
python rotating_workforce.py --render-depth 2
```

Kërkohet Python ≥ 3.9. Për figurat PNG nevojitet `matplotlib`. Pa të, krijohen vetëm `.txt` dhe `.dot`, dhe `.dot` mund të vizatohet me `dot -Tpng file.dot -o file.png`.

### Si ndërtohet pema (AIMA, kap. 3.3)

- **Rrënja** është gjendja fillestare. **Fëmijët** e një nyjeje janë gjendjet që fitohen me çdo veprim të aplikueshëm. Nyjet numërohen `#0, #1, …` sipas rendit të gjenerimit (breadth-first).
- Ngjyrat e nyjeve në figura:
  - **blu**: nyje e zgjeruar
  - **e gjelbër**: GOAL
  - **e kuqe**: gjendje ilegale (shkel një constraint)
  - **gri**: gjendje e përsëritur
  - **e verdhë**: rrugë pa dalje, pra asnjë fëmijë i vlefshëm
  - **me vija**: e pazgjeruar, sepse arriti kufirin e thellësisë së figurës
- Eliminimi i gjendjeve të përsëritura (`--dup`):
  - `none`: pema e plotë, ku ciklet janë të mundshme dhe pema mund të jetë e pafundme
  - `path`: një gjendje nuk lejohet nëse është paraardhëse në shtegun aktual
  - `graph`: çdo gjendje zgjerohet vetëm një herë (*graph search*)
- Mbi pemën e ndërtuar ekzekutohen **BFS**, **DFS** dhe **IDDFS**, dhe printohet **rendi i vizitave** të nyjeve. Goal test bëhet kur nyja hiqet nga frontier.

## 1. 8-Puzzle

### Formulimi

| | |
|---|---|
| **Gjendja** | Vendndodhja e 8 pllakave dhe e hapësirës bosh në tabelën 3×3, si tuple me 9 elemente (0 = bosh) |
| **Fillimi** | `1 5 2 / 4 _ 3 / 7 8 6` |
| **Goal** | `1 2 3 / 4 5 6 / 7 8 _` |
| **Veprimet** | Lëvizja e hapësirës bosh: **U** (lart), **D** (poshtë), **L** (majtas), **R** (djathtas). Vetëm brenda tabelës. |
| **Kostoja** | 1 për lëvizje |

### Pema (thellësia 0–4, eliminimi `path`)

![8-Puzzle search tree](output/eight_puzzle_tree.png)

- Nyje: **57**. Sipas thellësisë: 1, 4, 12, 16, 24. Prej tyre 37 janë gjendje të reja dhe 20 janë kthime te prindi (gri), të eliminuara.
- Faktori i degëzimit: 2 kur bosh-i është në qoshe, 3 kur është në buzë, 4 kur është në qendër. Mesatarja e matur në pemë është **b ≈ 2.67**.
- **Goal #37** në thellësinë **4**, me shtegun **U → R → D → D**. Kjo është zgjidhje optimale: distanca Manhattan e gjendjes fillestare = 4.

| Algoritmi | Nyje të vizituara | Max frontier | Goal |
|---|---:|---:|---|
| BFS | 38 | 24 | #37, thellësia 4 |
| DFS | 13 | 8 | #37, thellësia 4 |
| IDDFS (limit 0..4) | 69 (1 + 5 + 17 + 33 + 13) | O(b·d) | #37, thellësia 4 |

**Landscape:** 9! = 362,880 gjendje, nga të cilat vetëm **9!/2 = 181,440** janë të arritshme nga një gjendje e dhënë (paritetet e inversioneve). Pa eliminim, pema deri në thellësinë 4 do të kishte ≤ Σ 4^i = 341 nyje. Në përgjithësi pema ka O(b^d) nyje, me b ≈ 2.67 dhe d deri në 31 (AIMA).

## 2. Missionaries and Cannibals

### Formulimi

| | |
|---|---|
| **Gjendja** | `(M, C, B)`: misionarët dhe kanibalët në **bregun e majtë**, ku `B = 1` nëse barka është majtas. Në figurë: `B3M3C│0M0C`, ku `B` tregon anën e barkës. |
| **Fillimi** | `(3, 3, 1)` |
| **Goal** | `(0, 0, 0)` |
| **Veprimet** | Barka bart 1 ose 2 persona: **1M, 2M, 1C, 2C, 1M1C**. Aplikohet vetëm nëse ka mjaft persona në bregun ku është barka. |
| **Constraint** | Në asnjë breg misionarët (nëse ka) nuk guxojnë të jenë më pak se kanibalët. Gjendjet që e shkelin janë **ilegale** (të kuqe). |
| **Kostoja** | 1 për kalim |

### Pema me eliminim `graph`

![Missionaries and Cannibals search tree](output/missionaries_cannibals_tree.png)

- Nyje: **49**. Prej tyre 11 të zgjeruara, 18 ilegale, 16 të përsëritura, 3 rrugë pa dalje dhe 1 goal.
- **Zgjidhja optimale ka 11 kalime:**

  ```
  (3,3,1) →2C→ (3,1,0) →1C→ (3,2,1) →2C→ (3,0,0) →1C→ (3,1,1) →2M→ (1,1,0) →1M1C→
  (2,2,1) →2M→ (0,2,0) →1C→ (0,3,1) →2C→ (0,1,0) →1M→ (1,1,1) →1M1C→ (0,0,0)
  ```

| Algoritmi | Nyje të vizituara | Max frontier | Goal |
|---|---:|---:|---|
| BFS | 43 | 7 | #46, thellësia 11 (optimale) |
| DFS | 29 | 17 | #46, thellësia 11 |
| IDDFS (limit 0..11) | 252 | O(b·d) | #46, thellësia 11 (optimale) |

**Pema me eliminim `path`** ([`output/missionaries_cannibals_tree_path.png`](output/missionaries_cannibals_tree_path.png)) ka **91 nyje** dhe gjen **4 zgjidhje** optimale me 11 kalime. Krahasimi tregon vlerën e eliminimit të plotë (graph search) të gjendjeve të përsëritura.

**Landscape:**

- 4·4·2 = **32** gjendje sintaksore.
- **20** gjendje legale.
- **16** gjendje legale të arritshme nga `(3,3,1)`.
- Pa eliminim, pema e plotë deri në thellësinë 11 me b ≤ 5 do të kishte ≤ Σ 5^i ≈ **61 milion** nyje. Me eliminim `graph` ka vetëm 49. Hapësira e gjendjeve është e vogël, por pema pa eliminim është e madhe, madje e pafundme pa kufi thellësie, për shkak të cikleve.

## 3. Rotating Workforce Scheduling (RWS)

### Problemi

RWS (Musliu et al., 2002) kërkon një **orar ciklik** për `n` punëtorë. Orari është një matricë `n × 7`. Rreshti `i` është java `i` e ciklit: punëtori që këtë javë punon sipas rreshtit `i`, javën tjetër punon sipas rreshtit `i+1`, dhe pas rreshtit të fundit kthehet te i pari. I gjithë orari lexohet si një **varg ciklik me 7n ditë**.

**Instanca** (e vogël, që pema të mund të vizatohet dhe analizohet plotësisht):

| Parametri | Vlera |
|---|---|
| Punëtorë (javë në cikël) | n = 3 |
| Ndërrimet | **D** (ditë), **N** (natë), **-** (pushim) |
| Kërkesat (temporal requirements) | çdo ditë: 1 × D, 1 × N, pra 1 punëtor pushon |
| Gjatësia e bllokut të punës | 3 – 5 ditë |
| Gjatësia e bllokut të pushimit | 1 – 2 ditë |
| Maksimum net rresht | 3 |
| Sekuencë e ndaluar | **N → D** (nuk fillon ndërrimi i ditës pas natës) |

### Formulimi i pemës

| | |
|---|---|
| **Gjendja** | Orari i pjesshëm: kolonat (ditët) e caktuara deri tani |
| **Fillimi** | Orari bosh `()` |
| **Veprimet** | Caktimi i kolonës së ditës së radhës (Hë, Ma, Më, En, Pr, Sh, Di) si një **permutacion i {D, N, -}** për 3 rreshtat. Ka 6 veprime: `-DN, -ND, D-N, DN-, N-D, ND-`. |
| **Goal** | 7 kolona të caktuara dhe të gjitha constraints e plotësuara në vargun ciklik |
| **Prerja (backtracking)** | Pas çdo kolone kontrollohen sekuencat e ndaluara, gjatësitë maksimale të blloqeve dhe gjatësitë minimale të blloqeve tashmë të mbyllura. Nyja shënohet ilegale nëse shkel një prej tyre. |

Reprezentimi me kolona-permutacione **plotëson automatikisht kërkesat ditore**. Kjo e zvogëlon hapësirën nga `3^21 ≈ 1.05 × 10^10` në `6^7 = 279,936`.

**Objective function** (`objective()` në kod):

```
f(s) = #(sekuenca N→D)  +  Σ_blloqe [max(0, min − gjatësia) + max(0, gjatësia − max)]
       + Σ_blloqe max(0, net_rresht − 3)  +  Σ_ditë (|#D − 1| + |#N − 1|)
```

`f(s) = 0` ⇔ orari është valid.

### Pema: nivelet 0–2

![RWS search tree, levels 0-2](output/rotating_workforce_tree_top.png)

Në çdo nyje, rreshtat janë javët 1–3. Pikat janë ditë ende të pacaktuara. Nyjet e kuqe kanë **N→D** brenda javës.

### Pjesa e pemës që viziton DFS deri te zgjidhja e parë

![RWS DFS subtree](output/rotating_workforce_tree_dfs.png)

### Nëntema me të gjitha 63 zgjidhjet

Kjo figurë tregon vetëm nyjet që ndodhen në shtegun nga rrënja te një zgjidhje. Pjesa tjetër e pemës është prerë nga backtracking-u.

![RWS solutions subtree](output/rotating_workforce_tree_solutions.png)

### Pema e plotë

E gjithë pema me backtracking (**3,931 nyje**, përfshirë çdo nyje të prerë si ilegale) është eksportuar në:

- [`output/rotating_workforce_tree_full.txt`](output/rotating_workforce_tree_full.txt): pemë ASCII, një nyje për rresht, me veprimin `[kolona]`, gjendjen (javët 1/2/3) dhe statusin.
- [`output/rotating_workforce_tree_full.dot`](output/rotating_workforce_tree_full.dot): format Graphviz. Mund të vizatohet me `dot -Tsvg rotating_workforce_tree_full.dot -o tree.svg`.

Me 3,931 nyje, një figurë PNG e pemës së plotë do të ishte e palexueshme. Prandaj pema e plotë jepet si tekst, ndërsa figurat tregojnë pjesët kryesore: nivelet 0–2, pjesën që viziton DFS dhe nëntemën e zgjidhjeve.

Fragment nga `rotating_workforce_tree_full.txt`:

```
#0 ....... / ....... / .......
├── [-DN] → #1 -...... / D...... / N......
│   ├── [-DN] → #7 --..... / DD..... / NN.....
│   │   ├── [-DN] → #43 ---.... / DDD.... / NNN....  [ilegale]     ← pushim 3 ditë > 2
│   │   ├── [-ND] → #44 ---.... / DDN.... / NND....  [ilegale]     ← N → D
│   │   ├── [D-N] → #45 --D.... / DD-.... / NNN....
│   │   │   ├── [-DN] → #187 --D-... / DD-D... / NNNN...  [ilegale]  ← 4 net rresht > 3
```

### Statistikat e pemës së plotë

- **Pema pa prerje:** b = 6, d = 7, pra `Σ 6^i` = **335,923** nyje.
- **Pema me backtracking:** **3,931** nyje. Prej tyre 421 të zgjeruara, 3,213 të prera si ilegale, 234 rrugë pa dalje dhe **63 zgjidhje**. 63 zgjidhje = 21 orare të ndryshme × 3 rrotullime ciklike të rreshtave.

| Algoritmi | Nyje të vizituara | Max frontier |
|---|---:|---:|
| BFS | 2,204 | 1,013 |
| DFS | **58** | O(b·d) |
| IDDFS (limit 0..7) | 4,277 | O(b·d) |

**Zgjidhja e parë e DFS** (`f(s) = 0`):

```
          Hë  Ma  Më  En  Pr  Sh  Di
 Java 1:  -   -   D   D   D   -   -
 Java 2:  D   D   N   N   -   D   D
 Java 3:  N   N   -   -   N   N   N
```

Kontrolli: vargu ciklik `--DDD-- DDNN-DD NN--NNN` ka blloqe pune `DDD`, `DDNN`, `DDNN`, `NNN` (3–4 ditë), pushime 1–2 ditë, maksimum 3 net rresht, asnjë N→D, dhe çdo ditë ka saktësisht 1 D dhe 1 N.

## Përmbledhje krahasuese

| Problemi | Thellësia e zgjidhjes | Nyje në pemë | BFS | DFS | IDDFS |
|---|---:|---:|---:|---:|---:|
| 8-Puzzle (d ≤ 4) | 4 | 57 | 38 | 13 | 69 |
| Missionaries & Cannibals (`graph`) | 11 | 49 | 43 | 29 | 252 |
| RWS (n = 3) | 7 | 3,931 | 2,204 | 58 | 4,277 |

- **BFS** dhe **IDDFS** gjejnë gjithmonë zgjidhjen më të cekët, pra janë optimalë për kosto uniforme. BFS ka nevojë për memorie O(b^d). IDDFS ka nevojë vetëm për O(b·d), por i rivizitas nivelet e cekëta.
- **DFS** ka memorie O(b·d) dhe është shpesh më i shpejti, por nuk garanton optimalitet. Në pemë të pafundme, p.sh. M&C pa eliminim gjendjesh, mund të mos përfundojë fare.
- Në **RWS** të gjitha zgjidhjet janë në thellësinë maksimale 7. Prandaj DFS me backtracking është shumë më efikas: 58 kundrejt 2,204 nyjeve për BFS. I njëjti përfundim u arrit edhe në detyrat 2 (Sudoku) dhe 3 (Latin Square).

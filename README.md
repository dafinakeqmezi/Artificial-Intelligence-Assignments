# Inteligjenca Artificiale: Detyra e parë semestrale (Faza 1)

## Teknikat e Painformuara të Kërkimit (Uninformed Search Techniques)

Implementimi dhe analiza e katër problemeve me teknikat e kërkimit të painformuar (DFS, BFS, IDDFS dhe Backtracking), sipas literaturës së kursit:

- **AIMA:** S. Russell & P. Norvig, *Artificial Intelligence: A Modern Approach*, kap. 3 (Solving Problems by Searching) dhe kap. 6 (CSP).
- **How to Solve It: Modern Heuristics:** Z. Michalewicz & D. B. Fogel, 2nd ed., Springer, 2004, kap. 1–3.
- **Sllajdet e kursit:** N. Musliu, *Basic Concepts of Problem Solving* dhe *Uninformed Search* (TU Wien, DBAI).

| # | Problemi | Teknika | Dosja |
|---|---|---|---|
| 1 | Social Golfers Problem (32 lojtarë, grupe me 4) | **DFS me Backtracking** | [`01_social_golfers/`](01_social_golfers/) |
| 2 | Sudoku Solver (Easy, Medium, Hard) | **BFS me Backtracking** | [`02_sudoku/`](02_sudoku/) |
| 3 | Latin Square (n × n) | **IDDFS dhe Backtracking** | [`03_latin_square/`](03_latin_square/) |
| 4 | Search Trees: 8-Puzzle, Missionaries & Cannibals, Rotating Workforce Scheduling | Ndërtimi i pemës + BFS/DFS/IDDFS | [`04_search_trees/`](04_search_trees/) |

Çdo dosje ka një `README.md` me të gjitha kërkesat e detyrës:

1. **Modelimi i problemit:** formulimi si problem kërkimi sipas AIMA (gjendja, gjendja fillestare, veprimet, modeli i tranzicionit, goal test, kostoja) dhe si CSP (variablat, domain-et, hard dhe soft constraints).
2. **Reprezentimi:** reprezentimi i zgjidhjes dhe reprezentime alternative.
3. **Objective function:** formula, ku `f(s) = 0` ⇔ zgjidhje valide, e implementuar në kod.
4. **Landscape:** madhësia e hapësirës së kërkimit për reprezentime të ndryshme, numri i nyjeve në pemën e plotë dhe në rastin më të keq, kompleksiteti kohor dhe memorik (notacioni O), si dhe shpërndarja ekzakte e `f(s)` për instanca të vogla.
5. **Implementimi:** pseudokodi, kodi i dokumentuar, rezultatet e matura dhe analiza.

## Ekzekutimi

Kërkohet **Python ≥ 3.9**. Detyrat 1–3 përdorin vetëm librarinë standarde. Detyra 4 përdor `matplotlib` (opsional) për figurat PNG.

```bash
pip install -r requirements.txt          # vetëm për figurat e detyrës 4

python 01_social_golfers/social_golfers_dfs.py           # 32 lojtarë: w maksimal me DFS
python 02_sudoku/sudoku_bfs.py --level hard               # easy | medium | hard | all
python 03_latin_square/latin_square.py 5                  # IDDFS + Backtracking për n = 5
python 04_search_trees/run_all.py                         # të tri pemët e kërkimit
```

### Demonstrimi interaktiv (Streamlit)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Aplikacioni ka një faqe për secilën detyrë dhe thërret drejtpërdrejt kodin e tyre: zgjidhja e instancave me parametra të zgjedhur, verifikimi i `f(s)`, tabelat e landscape-it dhe shpërndarjet ekzakte, krahasimet BFS/DFS/IDDFS, si dhe vizatimi i pemëve të kërkimit me rendin e vizitave hap pas hapi.

Çdo program ka `--help` me të gjitha opsionet (`--landscape`, `--compare`, `--benchmark`, …). Daljet e ekzekutimeve janë ruajtur në skedarët `rezultatet_*.txt` dhe në `04_search_trees/output/`.

## Përmbledhje e rezultateve

| Problemi | Rezultati kryesor |
|---|---|
| **Social Golfers 8-4-w** | **Përgjigjja: 10 javë**, që është edhe kufiri teorik ⌊31/3⌋. DFS me backtracking në reprezentimin bazë gjen 9 javë për < 2 ms. Me një reprezentim simetrik, ku javët janë invariante nën grupin (Z₂)³, DFS gjen orarin optimal **10-javor** pas 9.6 milion nyjeve (~200 s), i verifikuar me f(s) = 0. Renditja "lojtar-pas-lojtari" shmang *thrashing*-un e renditjes "javë-pas-jave". |
| **Sudoku** | Të 11 enigmat (5 Easy, 3 Medium, 3 Hard) u zgjidhën me BFS, përfshirë shembullin e faqes sudoku-space.com nga linku i detyrës. Zgjidhja e BFS për të është identike me atë të faqes. Nivelet përcaktohen objektivisht sipas dy teknikave të faqes: *counting* dhe *cross-hatching*. Enigma Hard e Arto Inkala-s kërkoi 2.07 milion nyje, ndërsa pema e plotë ka ~2 × 10^57. Krahasimi tregon që DFS është zakonisht më efikas, sepse zgjidhja është në nivelin e fundit. |
| **Latin Square** | IDDFS zgjidh `n ≤ 6` (me formën e reduktuar). Backtracking zgjidh `n = 50` me 2,402 nyje. Analiza shpjegon pse IDDFS humb përparësinë e tij kur të gjitha zgjidhjet janë në thellësinë maksimale `n²`. |
| **Search Trees** | Pemët e vizatuara (PNG, TXT, DOT) me nyjet ilegale, të përsëritura dhe goal, si dhe rendi i vizitave të BFS/DFS/IDDFS. M&C: zgjidhje optimale me 11 kalime. 8-Puzzle: zgjidhje në thellësinë 4. RWS: 63 orare valide; backtracking e zvogëlon pemën nga 335,923 në 3,931 nyje. Pema e plotë e RWS është eksportuar si TXT dhe DOT, dhe pema e të gjitha zgjidhjeve si PNG. |

## Përfundim i përgjithshëm

- **Zgjedhja e reprezentimit** dhe **thyerja e simetrive** e zvogëlojnë hapësirën e kërkimit me shumë rende madhësie, p.sh. 10^481 → 10^172 te Social Golfers.
- **Backtracking-u** (prerja e degëve që shkelin constraints) i bën të zgjidhshme problemet me hapësira astronomike.
- Te problemet ku **të gjitha zgjidhjet janë në thellësinë maksimale** (Sudoku, Latin Square, Social Golfers, RWS), **DFS me backtracking** është zgjedhja më e mirë. BFS dhe IDDFS janë më të përshtatshëm kur zgjidhja është **e cekët** dhe kërkohet shtegu më i shkurtër (8-Puzzle, Missionaries & Cannibals).

## Faza 2

Detyra e dytë semestrale (A\* për Blocked N-Queens, formula SAT për uljen e mysafirëve, Killer Sudoku si CSP dhe Torso Decompositions me metaheuristika) gjendet në dosjen [`Faza2/`](Faza2/), me README-në, kodin dhe rezultatet e veta.

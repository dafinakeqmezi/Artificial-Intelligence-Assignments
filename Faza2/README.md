# Inteligjenca Artificiale: Detyra e dytë semestrale (Faza 2)

## Teknikat e Informuara të Kërkimit, CSP, SAT dhe Metaheuristikat

Zgjidhja e katër problemeve të [`Detyra2.md`](Detyra2.md), me të njëjtën strukturë si Faza 1: çdo dosje ka një `README.md` me modelimin, reprezentimin, objective function, algoritmet, kodin e dokumentuar dhe rezultatet e matura.

**Literatura:** AIMA (Russell & Norvig), kap. 3.5–3.6 (A\*, heuristikat), kap. 4.1 (local search), kap. 6 (CSP) dhe kap. 7 (SAT); Michalewicz & Fogel, *How to Solve It: Modern Heuristics*, kap. 3–5; sllajdet e kursit (N. Musliu): *Informed Search*, *Constraint Satisfaction Problems*, *SAT*, *Metaheuristics*.

| # | Problemi | Teknika | Dosja |
|---|---|---|---|
| 1 | Blocked N-Queens (ASP Competition 2009) | **A\***, 5 heuristika, heuristikë admissible e propozuar | [`01_blocked_n_queens/`](01_blocked_n_queens/) |
| 2 | Ulja e 100 mysafirëve në 10 tavolina | **Formula SAT** (CNF), kodim i kardinalitetit, SAT solver | [`02_sat_mysafiret/`](02_sat_mysafiret/) |
| 3 | Killer Sudoku | **CSP**: backtracking, forward checking, MAC, GAC, constraints të nënkuptuara | [`03_killer_sudoku/`](03_killer_sudoku/) |
| 4 | Torso Decompositions (ESA SpOC-3) | **Metaheuristika** me rend: heuristikë greedy, Hill Climbing, GRASP, Simulated Annealing, Algoritëm Evolutiv, Neuroevolucion | [`04_torso_decompositions/`](04_torso_decompositions/) |

## Ekzekutimi

Kërkohet **Python ≥ 3.10**.

```bash
pip install -r requirements.txt

python 01_blocked_n_queens/blocked_queens_astar.py demo                    # shembulli zyrtar 4x4
python 02_sat_mysafiret/seating_sat.py solve 02_sat_mysafiret/instances/aheng_1.json
python 03_killer_sudoku/killer_sudoku_csp.py solve 03_killer_sudoku/puzzles/wikipedia.txt --count
python 04_torso_decompositions/run_all.py easy medium hard                 # ~28 min në 16 bërthama
python 04_torso_decompositions/stage6_intensify.py medium hard --cycles 8  # vazhdim, ~46 min
```

Çdo program ka `--help` dhe një komandë verifikimi të pavarur:

| Detyra | Komanda | Çfarë verifikon |
|---|---|---|
| 1 | `blocked_queens_astar.py experiment selftest` | admissibility dhe konsistencën në **të gjitha** gjendjet e tabelave të vogla; optimalitetin kundrejt numërimit të plotë |
| 2 | `seating_sat.py selftest` | modelet e formulës = uljet valide me brute force (40 instanca, 4 kodime) |
| 3 | `killer_sudoku_csp.py selftest` | zgjidhje identike nga çdo konfigurim, unicitet me OR-Tools, GAC kundrejt brute force |
| 4 | `04_torso_decompositions/selftest.py` | teoremën e frontit, vlerësuesin kundrejt portit të fitness-it zyrtar, DP optimal, të tri dorëzimet |

Daljet e eksperimenteve janë ruajtur në skedarët `rezultatet_*.txt` dhe në dosjet `output/`.

## Përmbledhje e rezultateve

| Problemi | Rezultati kryesor |
|---|---|
| **Blocked N-Queens** | A\* në dy formulime. Heuristikat natyrale `h1` (çiftet sulmuese) dhe `h2` (mbretëreshat në konflikt) **nuk janë admissible**: e mbivlerësojnë koston në 82% dhe 99% të instancave dhe kthejnë zgjidhje jo-optimale në 14–35% të rasteve. Heuristika e propozuar **`h4` = mbretëreshat e bllokuara + minimum vertex cover i grafit të konflikteve** është admissible dhe konsistente: 0 shkelje në të 99,818 gjendjet e pesë tabelave të vogla, optimale në 138 nga 138 instanca, me po aq nyje sa heuristikat jo-admissible (3 kundrejt 1,330 të UCS). Shembulli 4×4 i faqes së detyrës zgjidhet dhe jep të njëjtën zgjidhje si ajo e faqes. |
| **SAT** | Formula `Φ = C1 ∧ … ∧ C6` mbi 1000 variabla `x[i,t]`. Me kodimin *sequential counter* për kufizimet e kardinalitetit: **16,780 variabla dhe 41,410 klauzola** (kodimi binomial do të kishte `10^15`). Instanca me 100 mysafirë, 300 çifte të ndaluara dhe 25 të detyrueshme zgjidhet në 0.03 s dhe ulja kalon verifikimin e pavarur. Formula përputhet me numërimin e plotë në 40 instanca të vogla. |
| **Killer Sudoku** | Model CSP me 81 variabla, `AllDifferent` për rreshta, kolona, blloqe dhe kafaze, dhe një constraint shume për çdo kafaz. Të 9 enigmat (shembulli i Wikipedia-s dhe 8 të gjeneruara në katër nivele) kanë zgjidhje unike, të konfirmuar nga OR-Tools CP-SAT. Backtracking pa inferencë nuk i përfundon katër prej tyre brenda 60 s (mbi 75 milion nyje). MAC me GAC për kafazet, MRV dhe constraints të nënkuptuara nga "rregulli i 45-shit" i zgjidh të gjitha me **më së shumti 24 nyje dhe 0.15 s**; enigma e Wikipedia-s zgjidhet vetëm me propagim. |
| **Torso Decompositions** | Një teoremë mbi pyllin e eliminimit e kthen problemin dy-objektivësh në një objektiv skalar mbi renditje. Mbi të punojnë me rend: një heuristikë greedy (fshirje nga rrënja), Hill Climbing, GRASP, Simulated Annealing, një algoritëm evolutiv me nisha dhe neuroevolucioni. Score-i zyrtar i ESA-s (`−hypervolume`, referenca `(n, n)`, 20 vektorë për instancë): **−1,829,923** (easy), **−1,726,692** (medium), **−5,491,623** (hard), kundrejt −1,813,185, −1,603,300 dhe −4,804,429 të baseline-it min-degree. Te `hard` pikat me gjerësi ≥ 299 janë optimale. Të tre dorëzimet në formatin zyrtar janë verifikuar me një port të fitness-it të garës. |

## Përfundim i përgjithshëm

- **Formulimi vendos nëse një teknikë ka kuptim.** A\* kërkon një kosto shtegu, prandaj Blocked N-Queens u formulua si "numri minimal i lëvizjeve" dhe si "numri minimal i fushave të bllokuara". Te Torso, një teoremë e ktheu problemin dy-objektivësh në një objektiv të vetëm.
- **Admissibility nuk mjafton, heuristika duhet të jetë edhe e informuar.** `h3` është admissible por zgjidh 19 nga 48 instancat e mëdha. `h4` është admissible dhe zgjidh 48 nga 48.
- **Inferenca fiton ndaj kërkimit të verbër me shumë rende madhësie.** Te Killer Sudoku, propagimi i constraints e ul kërkimin nga dhjetëra miliona në dhjetëra nyje. Te SAT, kodimi i mirë i kardinalitetit e ul formulën nga `10^15` në 41,410 klauzola.
- **Constraints redundante ndihmojnë:** rregulli i 45-shit te Killer Sudoku nuk shton informacion, por e ul kërkimin me dhjetëra herë (nga 1,715 në 24 nyje te `medium_1`).
- **Te metaheuristikat, ndërtimi i mirë vlen më shumë se kërkimi i gjatë.** Te Torso, kalimi nga min-degree te fshirja greedy nga rrënja jep fitimin më të madh në 8 sekonda. Hill climbing shton mbi të, GRASP pothuajse asgjë (nis nga zgjidhje të reja kundër një fronti tashmë të përmirësuar), ndërsa te grafi i madh algoritmi evolutiv dhe neuroevolucioni japin kërcimet e tjera.
- **Çdo teknikë ka kufirin e vet.** A\* optimal nuk shkallëzohet kur konfigurimi fillestar është larg çdo zgjidhjeje, dhe aty ndihmon Weighted A\*. SAT solveri nuk e vërteton brenda limitit një pamundësi të tipit pigeonhole, që një numërim i thjeshtë e dallon menjëherë.

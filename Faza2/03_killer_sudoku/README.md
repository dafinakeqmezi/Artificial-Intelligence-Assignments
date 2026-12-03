# Detyra 3: Killer Sudoku me Constraint Programming (CSP)

**Literatura:** AIMA, kap. 6 (6.1 përkufizimi i CSP, 6.2 constraint propagation dhe global constraints, 6.3 backtracking search me MRV, forward checking dhe MAC); Musliu, *Constraint Satisfaction Problems*; Rossi, van Beek & Walsh, *Handbook of Constraint Programming* (GAC, implied constraints); rregullat: [sudoku.com/killer](https://sudoku.com/killer); instanca referuese: [Wikipedia, Killer sudoku](https://en.wikipedia.org/wiki/Killer_sudoku).

## 1. Përshkrimi i problemit

Killer Sudoku luhet në fushën `9 × 9` të Sudoku-s. Fusha është e ndarë në **kafaze** (*cages*), grupe qelish të lidhura, secili me një shumë të shënuar në kënd. Rregullat:

1. Çdo rresht, kolonë dhe bllok `3 × 3` përmban numrat `1..9` saktësisht një herë.
2. Shuma e numrave të një kafazi është e barabartë me numrin e shënuar.
3. Asnjë numër nuk përsëritet brenda një kafazi.

Zakonisht nuk jepet asnjë numër fillestar. Në nivelet e lehta të sudoku.com jepen disa.

![Enigma e Wikipedia-s dhe zgjidhja e saj](figures/wikipedia.png)

## 2. Modelimi si CSP

| | |
|---|---|
| **Variablat** | `X[r][c]`, `r, c ∈ {1..9}`: 81 variabla. |
| **Domain-et** | `D(X[r][c]) = {1, …, 9}`. |
| **C1** | `AllDifferent(X[r][1], …, X[r][9])` për çdo rresht `r` (9 constraints). |
| **C2** | `AllDifferent(X[1][c], …, X[9][c])` për çdo kolonë `c` (9). |
| **C3** | `AllDifferent` për çdo bllok `3 × 3` (9). |
| **C4** | `Σ_{q ∈ kafazi k} X[q] = s_k` për çdo kafaz `k`. |
| **C5** | `AllDifferent(X[q] : q ∈ kafazi k)` për çdo kafaz `k`. |
| **C6** | `X[q] = v` për çdo numër të dhënë (opsionale). |

Të gjitha janë **hard constraints**, nuk ka soft constraints. Kafazet formojnë një ndarje të 81 qelive, prandaj `Σ_k s_k = 9 · 45 = 405`. Programi e kontrollon këtë te çdo enigmë.

Për enigmën e Wikipedia-s (29 kafaze): `27 + 2 · 29 = 85` constraints globale. Në formë binare, `AllDifferent` zbërthehet në 814 constraints `X[p] ≠ X[q]`.

**Constraints të nënkuptuara (rregulli i 45-shit).** Çdo rresht, kolonë ose bllok ka shumën 45. Për një rajon `R` të përbërë nga `k` njësi të plota, nëse `S_in` është shuma e kafazeve plotësisht brenda `R`:

```
innies  (qelitë e R jashtë atyre kafazeve)             kanë shumën   45·k − S_in
outies  (qelitë jashtë R të kafazeve që e presin R)    kanë shumën   S_in + S_cross − 45·k
```

Shembull te enigma e Wikipedia-s: në bllokun lart-majtas, kafazet me shumë 3 dhe 25 janë plotësisht brenda bllokut, prandaj tri qelitë e mbetura `(1,3), (2,3), (3,3)` kanë shumën `45 − 28 = 17`. Këto constraints janë **redundante**: nuk e ndryshojnë bashkësinë e zgjidhjeve, por e forcojnë propagimin. Për këtë enigmë programi nxjerr 52 të tilla.

## 3. Reprezentimi

- Qelia `q = 9·r + c`. Domain-i i çdo variable është një **bitmask** me 9 bit, kështu që heqja e një vlere dhe numërimi i vlerave të mbetura janë operacione bit.
- `peers[q]`: qelitë që ndajnë rresht, kolonë, bllok ose kafaz me `q` (constraint-et `≠`).
- Çdo constraint shume: `(shuma, qelitë, a kërkohet AllDifferent)`.

Formati i skedarit të enigmës (një rresht për kafaz, indekset `rreshti,kolona` nga 1):

```
3 1,1 1,2
15 1,3 1,4 1,5
22 1,6 2,5 2,6 3,5
…
given 5,5 9                      # opsionale: numër i dhënë
solution 215647398 368952174 …   # opsionale: zgjidhja e njohur, vetëm për verifikim
```

Kështu mund të futet çdo enigmë nga sudoku.com.

## 4. Objective function

```
f(s) = Σ_{njësitë u} ( 9 − |vlerat e ndryshme në u| )
     + Σ_{kafazet k} ( |Σ_{q∈k} s[q] − s_k| + |k| − |vlerat e ndryshme në k| )
     + |{numra të dhënë të shkelur}|
```

`f(s) = 0` ⇔ `s` është zgjidhje. Funksioni `objective()` është i pavarur nga zgjidhësi dhe verifikon çdo zgjidhje të gjetur.

## 5. Zgjidhësi

Backtracking search (AIMA, Fig. 6.5) me pesë nivele inference dhe dy renditje variablash.

| Niveli | Inferenca pas çdo caktimi |
|---|---|
| `none` | Asnjë. Kontrollohet vetëm që vlera e re të mos bjerë ndesh me variablat e caktuara. |
| `fc` | **Forward checking:** hiqet vlera nga domain-et e fqinjëve dhe shkurtohen kufijtë e shumës në kafazin e variablës. Pa zinxhir. |
| `mac` | **Maintaining Arc Consistency** deri në pikë fikse: `≠` (çdo domain me një vlerë propagohet) dhe **GAC e plotë** për constraint-in e kafazit. |
| `mac+` | `mac` dhe *hidden singles*: nëse një vlerë ka vetëm një qeli të mundshme në një njësi, caktohet aty. |
| `mac45` | `mac+` dhe constraints e nënkuptuara të rregullit të 45-shit. |

**Renditja e variablave:** statike (rresht pas rreshti) ose **MRV**, variabla me domain-in më të vogël.

**GAC për kafazin.** Një vlerë `v` mbetet në domain-in e një qelie vetëm nëse ekziston një caktim i qelive të tjera të kafazit, me vlera të ndryshme nga domain-et e tyre, që jep saktësisht shumën. Mbështetjet gjenden me DFS mbi qelitë e kafazit, me prerje sipas kufijve të shumës së mbetur dhe me memoizim sipas `(indeksi, shifrat e përdorura, shuma e mbetur)`.

```
BACKTRACK(dom):
    if çdo domain ka një vlerë: return zgjidhja
    X ← variabla e pacaktuar e zgjedhur (MRV ose statike)
    for v ∈ dom[X]:
        dom' ← dom me dom'[X] = {v}
        if INFERENCE(dom', X) nuk zbraz asnjë domain:
            rezultati ← BACKTRACK(dom')
            if rezultati ≠ failure: return rezultati
    return failure

PROPAGATE(dom, radha):                                   ▷ niveli mac
    while radha ose constraints "të ndotura" nuk janë bosh:
        për çdo qeli q në radhë me |dom[q]| = 1:
            hiq vlerën nga çdo fqinj p;  nëse dom[p] zbrazet: return false
        për çdo constraint shume të prekur:
            hiq vlerat pa mbështetje (GAC);  nëse është i paplotësueshëm: return false
    return true
```

**I njëjti model në një CP solver industrial.** Funksioni `solve_ortools()` e shkruan modelin C1–C6 në Google OR-Tools CP-SAT (`AddAllDifferent`, shuma lineare) dhe kërkon deri në dy zgjidhje. Përdoret për të konfirmuar zgjidhjen dhe unicitetin.

## 6. Landscape

| Madhësia | Vlera |
|---|---:|
| Caktime të plota `9^81` | 2.0 · 10^77 |
| Rrjeta valide Sudoku (Felgenhauer & Jarvis, 2005) | 6.67 · 10^21 |
| Zgjidhje të çdo enigme të përdorur | 1 |
| Thellësia e pemës së kërkimit | 81 |
| Degëzimi pa inferencë | 9 |

Pema e plotë pa prerje ka `Σ_{i=0..81} 9^i ≈ 2.2 · 10^77` nyje. Numri real i nyjeve varet tërësisht nga inferenca, siç tregon seksioni 8.

## 7. Implementimi

Skedari: [`killer_sudoku_csp.py`](killer_sudoku_csp.py).

```bash
python killer_sudoku_csp.py solve puzzles/wikipedia.txt --count --ortools
python killer_sudoku_csp.py solve puzzles/expert_1.txt --level mac --no-mrv
python killer_sudoku_csp.py generate --level hard --seed 1 -o puzzles/hard_1.txt
python killer_sudoku_csp.py render puzzles/wikipedia.txt -o figures/wikipedia.png
python killer_sudoku_csp.py experiment          # → rezultatet_krahasimi.txt
python killer_sudoku_csp.py selftest
```

**Enigmat** (dosja [`puzzles/`](puzzles/)):

- `wikipedia.txt`: shembulli i njohur i Wikipedia-s, me zgjidhje të publikuar.
- `easy_*`, `medium_*`, `hard_*`, `expert_*`: tetë enigma të gjeneruara në stilin e sudoku.com. Faqja i krijon enigmat në mënyrë dinamike dhe nuk ofron skedarë, prandaj gjeneruesi ndërton një Sudoku të plotë të rastësishëm, e ndan në kafaze të lidhura pa shifra të përsëritura dhe e pranon enigmën vetëm nëse zgjidhja është **unike**. Nivelet dallojnë për nga madhësia e kafazeve; niveli `easy` ka edhe 8 numra të dhënë.

**Verifikimi** (`selftest`): të gjitha konfigurimet me inferencë japin të njëjtën zgjidhje unike në enigma të gjeneruara, OR-Tools e konfirmon unicitetin, GAC e shumës përputhet me numërim të plotë në 300 raste të rastësishme, dhe 476 constraints të nënkuptuara plotësohen nga zgjidhjet e njohura.

## 8. Rezultatet

Dalja e plotë: [`rezultatet_krahasimi.txt`](rezultatet_krahasimi.txt). Limit 60 s për çdo konfigurim.

### 8.1 Nyjet e kërkimit sipas teknikës

Një nyje është një vlerë e provuar për një variabël. Shenja `>` tregon që konfigurimi u ndal nga limiti 60 s.

| Enigma | Kafaze | BT pa inferencë | BT + FC | BT + FC + MRV | MAC | MAC + MRV | MAC+ + MRV | **MAC45 + MRV** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wikipedia | 29 | 363,429 | 9,072 | 4,904 | 46 | 25 | 6 | **0** |
| easy_1 | 34 | 68,052 | 3,433 | 660 | 0 | 0 | 0 | **0** |
| easy_2 | 43 | 13,119 | 718 | 468 | 0 | 0 | 0 | **0** |
| medium_1 | 28 | > 78,542,848 | 6,458,686 | 3,429,059 | 33,598 | 8,075 | 1,715 | **24** |
| medium_2 | 27 | 663,282 | 21,203 | 11,265 | 195 | 297 | 88 | **4** |
| hard_1 | 25 | > 82,551,808 | > 5,887,744 | > 4,872,192 | 127,688 | 6,795 | 534 | **10** |
| hard_2 | 25 | > 75,171,840 | > 7,693,056 | > 5,885,696 | > 171,264 | 291 | 24 | **2** |
| expert_1 | 24 | 17,621,235 | 324,813 | 456,899 | 3,565 | 4,197 | 1,279 | **22** |
| expert_2 | 23 | > 83,644,416 | 3,213,813 | 377,589 | 18,064 | 1,073 | 372 | **3** |

### 8.2 Koha (sekonda)

| Enigma | BT pa inferencë | BT + FC | BT + FC + MRV | MAC | MAC + MRV | MAC+ + MRV | **MAC45 + MRV** | OR-Tools CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wikipedia | 0.25 | 0.05 | 0.04 | 0.01 | 0.01 | 0.01 | **0.01** | 0.01 |
| easy_1 | 0.05 | 0.02 | 0.01 | 0.00 | 0.00 | 0.00 | **0.00** | 0.00 |
| easy_2 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | **0.00** | 0.00 |
| medium_1 | > 60 | 42.27 | 42.69 | 7.25 | 2.40 | 1.22 | **0.15** | 0.16 |
| medium_2 | 0.55 | 0.16 | 0.13 | 0.10 | 0.19 | 0.13 | **0.05** | 0.11 |
| hard_1 | > 60 | > 60 | > 60 | 35.21 | 2.98 | 0.65 | **0.10** | 0.15 |
| hard_2 | > 60 | > 60 | > 60 | > 60 | 0.11 | 0.04 | **0.03** | 0.03 |
| expert_1 | 13.25 | 2.33 | 4.93 | 1.49 | 1.77 | 0.98 | **0.13** | 0.13 |
| expert_2 | > 60 | 21.46 | 3.97 | 7.02 | 0.44 | 0.33 | **0.02** | 0.28 |

### 8.3 Sa zgjidh vetëm propagimi

Numri i qelive (nga 81) që përcaktohen nga propagimi në rrënjë, pa asnjë hap kërkimi:

| Enigma | Constraints të nënkuptuara | MAC | MAC+ | MAC45 |
|---|---:|---:|---:|---:|
| wikipedia | 52 | 0 | 0 | **81** |
| easy_1, easy_2 | 75, 115 | 81 | 81 | 81 |
| medium_1, medium_2 | 43, 39 | 0 | 0 | 2, 1 |
| hard_1, hard_2 | 43, 44 | 0 | 0 | 3, 43 |
| expert_1, expert_2 | 34, 31 | 0 | 0 | 4, 2 |

### 8.4 Korrektësia

- Për të 9 enigmat, të gjitha konfigurimet që përfunduan japin **të njëjtën zgjidhje** me `f(s) = 0`.
- Zgjidhja e enigmës së Wikipedia-s është identike me atë të publikuar.
- Çdo enigmë ka **zgjidhje unike** (kërkim deri në dy zgjidhje), e konfirmuar edhe nga OR-Tools CP-SAT.

## 9. Përfundim

- **Inferenca vendos gjithçka.** Backtracking pa inferencë nuk i përfundon katër nga nëntë enigmat brenda 60 s (mbi 75 milion nyje secila), kurse MAC45 me MRV i zgjidh të gjitha me më së shumti 24 nyje dhe 0.15 s.
- **Forward checking nuk mjafton.** Ai shikon vetëm një hap përpara. Te `hard_1` dhe `hard_2` arrin limitin edhe me MRV.
- **MAC me GAC për kafazin** e zvogëlon kërkimin me rreth dy rende madhësie ose më shumë ndaj forward checking (p.sh. `medium_1`: nga 3,429,059 në 8,075 nyje), sepse constraint-i i shumës propagohet si i tërë, jo vetëm përmes kufijve.
- **MRV ka rëndësi kur propagimi është i fortë:** te `hard_2`, MAC me renditje statike arrin limitin, kurse me MRV mjaftojnë 291 nyje. Nuk ndihmon gjithmonë: te `medium_2` dhe `expert_1` MAC me renditje statike zgjeron pak më pak nyje se me MRV (195 kundrejt 297, dhe 3,565 kundrejt 4,197).
- **Modelimi ka po aq rëndësi sa kërkimi.** Constraints e nënkuptuara të rregullit të 45-shit nuk shtojnë asnjë informacion logjik, por e ulin kërkimin nga 1,715 në 24 nyje (`medium_1`), dhe enigma e Wikipedia-s zgjidhet **vetëm me propagim**. Me to, zgjidhësi në Python ka kohë të të njëjtit rend me OR-Tools CP-SAT (matja e OR-Tools përfshin edhe vërtetimin e unicitetit).
- Enigmat e nivelit `easy`, me kafaze të vogla dhe disa numra të dhënë, zgjidhen nga propagimi pa kërkim. Kjo përputhet me vështirësinë që ndjen një lojtar.

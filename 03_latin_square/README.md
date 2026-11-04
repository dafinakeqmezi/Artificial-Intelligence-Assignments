# Detyra 3: Latin Square, IDDFS dhe Backtracking

**Literatura:** AIMA, kap. 3.4.4–3.4.5 (Depth-limited dhe Iterative Deepening Search, Fig. 3.17–3.18) dhe kap. 6.3 (Backtracking); Michalewicz & Fogel, kap. 1–3; Musliu, *Uninformed Search*; OEIS A000315 dhe A002860 (numri i katrorëve latinë).

## 1. Përshkrimi i problemit

Një **katror latin** i rendit `n` është një matricë `n × n` e mbushur me numrat `1..n`, ku çdo numër shfaqet **saktësisht një herë në çdo rresht dhe në çdo kolonë**. Për një `n` të dhënë, programi printon një katror të tillë.

Shembull nga detyra: hyrja `5`.

```
1 2 3 4 5
5 1 2 3 4
4 5 1 2 3
3 4 5 1 2
2 3 4 5 1
```

## 2. Modelimi i problemit

### 2.1 Si problem kërkimi (AIMA, kap. 3.1)

| Komponenti | Përkufizimi |
|---|---|
| **Gjendja** | Matricë `n × n` e mbushur pjesërisht. |
| **Gjendja fillestare** | Matrica bosh. Me thyerje simetrie, rreshti dhe kolona e parë janë të fiksuar (shih 3.2). |
| **Veprimet** | Vendos `v ∈ {1..n}` në **qelinë e radhës**. Rendi është fiks: rresht pas rreshti. |
| **Modeli i tranzicionit** | `Result(s, v)` = matrica `s` me qelinë e radhës = `v`. |
| **Goal test** | Të gjitha `n²` qelitë janë mbushur dhe `f(s) = 0`. |
| **Kostoja e shtegut** | Nuk ka rëndësi: të gjitha zgjidhjet janë në thellësinë `d = n²` (ose `(n−1)²` me formën e reduktuar). |

### 2.2 Si CSP

- **Variablat:** `x_ij`, `i, j ∈ {1..n}`, gjithsej `n²` variabla.
- **Domain:** `D(x_ij) = {1, …, n}`.
- **Hard constraints:**
  - **C1 (rreshtat):** `AllDiff(x_i1, …, x_in)` për çdo `i`. Në formë binare: `x_ij ≠ x_ik`, `j ≠ k`.
  - **C2 (kolonat):** `AllDiff(x_1j, …, x_nj)` për çdo `j`. Në formë binare: `x_ij ≠ x_kj`, `i ≠ k`.
  - Gjithsej `n²(n−1)` constraints binare (2 · n · C(n,2)).
- **Soft constraints:** nuk ka.

## 3. Reprezentimi i problemit

### 3.1 Reprezentimi i zgjidhjes

Matricë `grid[i][j]`, ku 0 = qeli bosh. Për kontroll të shpejtë mbahen dy bitmask: `row_used[i]`, vlerat e përdorura në rreshtin `i`, dhe `col_used[j]`, vlerat e përdorura në kolonën `j`. Kontrolli i C1 dhe C2 për vlerën `v` bëhet në O(1): `row_used[i] & (1<<v) == 0` dhe `col_used[j] & (1<<v) == 0`.

| ID | Reprezentimi | Constraints që plotësohen automatikisht |
|---|---|---|
| **R1** | Çdo qeli merr 1..n (i përdoruri në kërkim) | asnjë |
| R2 | Çdo rresht është permutacion i `1..n` | C1 |

### 3.2 Thyerja e simetrive (opsioni `--symmetry`)

- `none`: asgjë nuk fiksohet.
- `row`: rreshti i parë = `1 2 … n`. Çdo katror latin mund të shndërrohet në këtë formë me **riemërtim të simboleve**, prandaj nuk humbet asnjë rast ekzistence.
- `reduced` (default): rreshti i parë **dhe** kolona e parë = `1 2 … n`. Kjo quhet **formë e reduktuar**. Çdo katror latin bëhet i tillë me permutim të kolonave dhe pastaj të rreshtave 2..n. Ekziston gjithmonë: p.sh. katrori ciklik `x_ij = (i + j) mod n + 1`.

## 4. Objective function

```
f(s) = Σ_{i=1..n} ( n − |{x_i1, …, x_in}| )  +  Σ_{j=1..n} ( n − |{x_1j, …, x_nj}| )
```

Për çdo rresht dhe kolonë numërohet sa vlera mungojnë, që është i njëjti numër si vlerat e përsëritura.

- `f(s) ≥ 0`, dhe **`f(s) = 0` ⇔ `s` është katror latin**.
- Në reprezentimin R2 termi i parë është gjithmonë 0, dhe mbeten vetëm konfliktet e kolonave.
- Funksioni `objective()` në kod verifikon çdo zgjidhje të gjetur.

## 5. Landscape

### 5.1 Madhësia e hapësirës së kërkimit

Rezultati i `python latin_square.py <n> --landscape`:

| n | R1: `n^(n²)` | R2: `(n!)^n` | R2 + rreshti 1 fiks | Zgjidhje `L(n)` | Të reduktuara `R(n)` |
|---:|---:|---:|---:|---:|---:|
| 3 | 19,683 | 216 | 36 | 12 | 1 |
| 4 | 4.295e9 | 331,776 | 13,824 | 576 | 4 |
| 5 | 2.980e17 | 2.488e10 | 2.074e8 | 161,280 | 56 |
| 6 | 1.031e28 | 1.393e17 | 1.935e14 | 812,851,200 | 9,408 |
| 7 | 2.569e41 | 8.261e25 | 1.639e22 | 6.148e13 | 16,942,080 |
| 8 | 6.277e57 | 6.985e36 | 1.732e32 | 1.088e20 | 535,281,401,856 |

(`L(n) = n!·(n−1)!·R(n)`; vlerat `R(n)` janë nga OEIS A000315.)

### 5.2 Landscape ekzakt për n = 3 dhe n = 4

Enumerim i plotë i R2 (`--landscape` për `n ≤ 4`):

| f(s) | n = 3 (216 gjendje) | n = 4 (331,776 gjendje) |
|---:|---:|---:|
| 0 | 12 (5.56%) | 576 (0.17%) |
| 2 | 108 (50.00%) | 13,824 (4.17%) |
| 3 | 36 (16.67%) | 23,040 (6.94%) |
| 4 | 54 (25.00%) | 88,128 (26.56%) |
| 5 | – | 72,576 (21.88%) |
| 6 | 6 (2.78%) | 88,704 (26.74%) |
| 7–12 | – | 44,928 (13.54%) |

Pjesa e zgjidhjeve bie shpejt me `n`: 5.6% → 0.17% → 6.5 × 10⁻⁴ % për `n = 5`. Nuk ka gjendje me `f = 1`, sepse një vlerë e gabuar në një rresht krijon gjithmonë të paktën dy konflikte kolonash.

### 5.3 Pema e kërkimit dhe kompleksiteti i IDDFS

Për pemë uniforme me degëzim `b = n` dhe thellësi `d = n²`:

- **Nyjet e pemës (DFS/BFS):** `N_DFS = Σ_{i=0..d} b^i = (b^(d+1) − 1)/(b − 1)`.
- **Nyjet që gjeneron IDDFS:** nyjet e nivelit `i` gjenerohen `(d + 1 − i)` herë, sepse përsëriten në çdo iteracion `limit ≥ i`:

  ```
  N_IDDFS = (d+1)·1 + d·b + (d−1)·b² + … + 1·b^d = Σ_{i=0..d} (d+1−i)·b^i
  ```

  Për `n = 5`: `N_DFS ≈ 3.725e17`, `N_IDDFS ≈ 4.657e17`, raporti `≈ 1.25 = b/(b−1)`. Në pemë uniforme, puna e përsëritur e IDDFS është e vogël.
- **Koha:** O(b^d). **Memoria:** O(b·d), njësoj si DFS. **Complete:** po. **Optimal:** po, sepse gjen zgjidhjen më të cekët, njësoj si BFS.

**Kujdes:** pema e Latin Square me backtracking **nuk është uniforme**. Nivelet e mesme kanë shumë nyje konsistente, ndërsa niveli i fundit ka pak (vetëm `L(n)` zgjidhje). Prandaj iteracionet e para "të kota" (`limit < d`) dominojnë koston. Për `n = 6` (`reduced`), iteracioni i fundit kërkon vetëm **52 nyje**, ndërsa iteracionet `limit = 0..24` kërkojnë **1,194,025 nyje** gjithsej.

## 6. Implementimi

Skedari: [`latin_square.py`](latin_square.py). Përmban dy algoritme mbi të njëjtën pemë:

**IDDFS** (AIMA, Fig. 3.17–3.18), me backtracking brenda DLS:

```
IDDFS():
    for limit = 0, 1, 2, …, d:
        result ← DLS(0, limit)
        if result ≠ cutoff: return result

DLS(depth, limit):
    if depth = d: return SOLUTION                     ▷ goal test
    if depth = limit: return cutoff
    (i, j) ← order[depth];  cutoff_occurred ← false
    for v in 1..n:
        if v ∈ row_used[i] or v ∈ col_used[j]: continue      ▷ BACKTRACK (C1, C2)
        place(i, j, v)
        result ← DLS(depth + 1, limit)
        if result = SOLUTION: return SOLUTION
        remove(i, j, v)
        if result = cutoff: cutoff_occurred ← true
    return cutoff if cutoff_occurred else failure
```

**Backtracking** (AIMA, Fig. 6.5): i njëjti DFS rekurziv pa kufi thellësie, që kthehet mbrapa sapo një caktim shkel C1 ose C2.

Opsioni `--value-order cyclic` provon vlerat duke filluar nga `(i + j) mod n + 1`. Kjo është një renditje **statike** e vlerave, pa informacion nga gjendja aktuale.

### Përdorimi

```bash
python latin_square.py 5                             # IDDFS + Backtracking, n = 5
python latin_square.py 6 --algo iddfs                # vetëm IDDFS (printon nyjet për çdo iteracion)
python latin_square.py 5 --algo iddfs --symmetry row # me më pak thyerje simetrie
python latin_square.py 12 --algo backtracking
python latin_square.py 50 --algo backtracking --value-order cyclic
python latin_square.py 4 --landscape                 # landscape (dhe enumerim ekzakt për n ≤ 4)
python latin_square.py --benchmark                   # tabela krahasuese n = 2..8
```

## 7. Rezultatet

Dalja për `n = 5` (`python latin_square.py 5`):

```
=== IDDFS  n = 5, simetria = reduced ===
Statusi: U GJET | nyje = 4,914 | koha = 0.008s
   1 2 3 4 5
   2 1 4 5 3
   3 4 5 1 2
   4 5 2 3 1
   5 3 1 2 4
   Objective f(s) = 0 | katror latin valid = True

=== BACKTRACKING  n = 5, simetria = reduced ===
Statusi: U GJET | nyje = 29 | koha = 0.000s
   (i njëjti katror)
```

### Benchmark: IDDFS kundrejt Backtracking (time-limit 60 s)

| n | IDDFS `none` | IDDFS `row` | IDDFS `reduced` | Backtracking `none` |
|---:|---:|---:|---:|---:|
| 2 | 21 | 6 | 3 | 5 |
| 3 | 326 | 48 | 19 | 11 |
| 4 | 24,861 | 1,025 | 161 | 17 |
| 5 | 13,505,923 (24 s) | 112,545 (0.2 s) | 4,914 | 38 |
| 6 | time-limit | time-limit | **1,194,077 (2.2 s)** | 63 |
| 7 | time-limit | time-limit | time-limit | 132 |
| 8 | time-limit | time-limit | time-limit | 65 |

(Vlerat janë numri i nyjeve të vizituara.)

### Backtracking për n të mëdha (`--symmetry reduced`, time-limit 30 s)

| n | 10 | 12 | 14 | 16 | 18 | 20 | 25 | 50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nyje, renditja `natural` | 1,446 | 9,468 | 1,518,732 | 226 | 3,140,834 | time-limit | time-limit | time-limit |
| nyje, renditja `cyclic` | 82 | 122 | 170 | 226 | 290 | 362 | 577 | 2,402 |

### Analiza

1. **IDDFS e gjen gjithmonë zgjidhjen, por kostoja e tij rritet shumë shpejt.** Arsyeja është struktura e problemit: të gjitha zgjidhjet janë në thellësinë maksimale `d`. Përparësia e IDDFS (optimaliteti i BFS me memorien e DFS) vlen kur zgjidhja është **e cekët** dhe thellësia e saj e panjohur. Këtu thellësia dihet paraprakisht (`d = n²`), prandaj iteracionet `limit < d` janë punë e kotë. Kjo punë e kotë dominon, sepse pema e prerë nuk është uniforme (shih 5.3).
2. **Backtracking (DFS) është algoritmi i duhur për këtë problem:** shkon drejt e në thellësinë `d` dhe gjen zgjidhjen me pak kthime mbrapa. Për `n = 5`, IDDFS viziton **170×** më shumë nyje (4,914 kundrejt 29).
3. **Thyerja e simetrive** e zvogëlon IDDFS deri në **2,700×** për `n = 5` (13.5 milion → 4,914 nyje), sepse eliminon `n!·(n−1)!` kopje ekuivalente të çdo zgjidhjeje.
4. **Thrashing te backtracking-u:** me renditjen natyrale të vlerave, disa `n` (14, 18, 20+) shkaktojnë kthime të shumta mbrapa, sepse një zgjedhje e keqe herët zbulohet vetëm shumë më vonë. Renditja statike `cyclic` e shmang këtë dhe zgjidh `n = 50` me 2,402 nyje (zero backtracks).

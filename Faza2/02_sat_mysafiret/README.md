# Detyra 2: SAT, ulja e 100 mysafirëve në 10 tavolina

**Literatura:** AIMA, kap. 7 (logjika propozicionale, CNF, DPLL, SAT solvers); Musliu, *SAT Problems*; C. Sinz, *Towards an Optimal CNF Encoding of Boolean Cardinality Constraints*, CP 2005 (sequential counter); Biere et al., *Handbook of Satisfiability* (kodimet e kardinalitetit, pigeonhole); Ignatiev et al., *PySAT*, SAT 2018.

## 1. Përshkrimi i problemit

Në një aheng janë ftuar **100 mysafirë** `M1, …, M100`. Ata ulen në **10 tavolina**, secila me **10 karriga**. Jepen:

- gjinia e çdo mysafiri,
- lista `N` e çifteve që **nuk mund** të ulen në të njëjtën tavolinë, p.sh. `(M1, M5)`,
- lista `P` e çifteve që **duhet** të ulen në të njëjtën tavolinë.

Kushtet:

| | Kushti |
|---|---|
| K1 | Çdo mysafir ulet në saktësisht një tavolinë. |
| K2 | Çdo tavolinë ka saktësisht 10 mysafirë. |
| K3 | Për çdo çift `(a, b) ∈ N`: `a` dhe `b` janë në tavolina të ndryshme. |
| K4 | Për çdo çift `(a, b) ∈ P`: `a` dhe `b` janë në të njëjtën tavolinë. |
| K5 | Në çdo tavolinë: `|meshkuj − femra| ≤ 3`. |

**Interpretimi i tekstit.** Kushti i gjinisë ("dallimi nuk mund të jetë më i madh se ±3") lexohet për çdo tavolinë veç e veç. Lista e mysafirëve që duhet të ulen bashkë jepet si çifte; një grup me më shumë se dy mysafirë shprehet si zinxhir çiftesh, p.sh. `{a, b, c}` si `(a, b), (b, c)`.

**Kërkesa:** të definohet formula SAT, e kënaqshme atëherë dhe vetëm atëherë kur ekziston një ulje që plotëson K1–K5.

## 2. Variablat propozicionale

```
x[i,t] = true   ⇔   mysafiri M_i ulet në tavolinën t          i ∈ {1..100},  t ∈ {1..10}
```

Gjithsej `100 · 10 = 1000` variabla. Karrigat brenda një tavoline nuk dallohen, sepse asnjë kusht nuk flet për karrigen konkrete. Një model me `x[i,t,c]` do të kishte 10,000 variabla dhe `10!` kopje simetrike për çdo tavolinë, pa asnjë përfitim.

Shënime: `G = 100` mysafirë, `T = 10` tavolina, `K = 10` karriga, `D = 3`, `M` dhe `F` bashkësitë e meshkujve dhe femrave.

## 3. Formula SAT

```
Φ  =  C1 ∧ C2 ∧ C3 ∧ C4 ∧ C5 ∧ C6
```

### C1: çdo mysafir në të paktën një tavolinë

```
C1  =  ⋀_{i=1..100}  ( x[i,1] ∨ x[i,2] ∨ … ∨ x[i,10] )                          100 klauzola
```

### C2: çdo mysafir në më së shumti një tavolinë

```
C2  =  ⋀_{i=1..100}  ⋀_{1 ≤ t < t' ≤ 10}  ( ¬x[i,t] ∨ ¬x[i,t'] )                 100 · C(10,2) = 4,500 klauzola
```

C1 dhe C2 së bashku japin K1.

### C3: kapaciteti i tavolinës

```
C3  =  ⋀_{t=1..10}  AtMost_10( x[1,t], x[2,t], …, x[100,t] )
```

Mjafton "më së shumti 10". Nga K1 janë ulur saktësisht 100 mysafirë, dhe 10 tavolina me nga më së shumti 10 vende mund t'i mbajnë vetëm nëse secila ka **saktësisht** 10. Pra C1 ∧ C2 ∧ C3 ⟹ K2.

Si formulë e pastër CNF pa variabla shtesë (kodimi binomial), `AtMost_10` thotë: ndër çdo 11 mysafirë, të paktën njëri nuk është në tavolinën `t`.

```
AtMost_10(x[1,t], …, x[100,t])  =  ⋀_{S ⊆ {1..100}, |S| = 11}  ⋁_{i ∈ S} ¬x[i,t]
```

Kjo ka `C(100, 11) ≈ 1.4 · 10^14` klauzola për tavolinë. Është formulë korrekte, por e papërdorshme, prandaj përdoret kodimi i seksionit 4.

### C4: çiftet e ndaluara

```
C4  =  ⋀_{(a,b) ∈ N}  ⋀_{t=1..10}  ( ¬x[a,t] ∨ ¬x[b,t] )                         10 · |N| klauzola
```

### C5: çiftet e detyrueshme

```
C5  =  ⋀_{(a,b) ∈ P}  ⋀_{t=1..10}  ( ¬x[a,t] ∨ x[b,t] ) ∧ ( x[a,t] ∨ ¬x[b,t] )   20 · |P| klauzola
```

Kjo është `x[a,t] ↔ x[b,t]` për çdo tavolinë. Me C1 dhe C2 mjafton njëri drejtim, por të dy i japin solverit më shumë *unit propagation*.

### C6: balanca gjinore

Le të jenë `m_t` dhe `f_t` numri i meshkujve dhe i femrave në tavolinën `t`. Meqë `m_t + f_t = 10`:

```
|m_t − f_t| ≤ 3   ⇔   |2·m_t − 10| ≤ 3   ⇔   m_t ∈ {4, 5, 6}   ⇔   m_t ≤ 6  dhe  f_t ≤ 6
```

```
C6  =  ⋀_{t=1..10}  AtMost_6( x[i,t] : i ∈ M )  ∧  AtMost_6( x[i,t] : i ∈ F )
```

Dy vërejtje:

- Me 10 vende dallimi është gjithmonë numër çift, prandaj "jo më i madh se 3" është praktikisht "jo më i madh se 2".
- Forma e përgjithshme, e vlefshme edhe kur tavolinat nuk mbushen, është `Σ_{i∈M} x[i,t] + Σ_{i∈F} ¬x[i,t] ≤ D + |F|` dhe simetrikja e saj. Programi i ka të dy format (`--gender-mode simple | general`) dhe testi i korrektësisë konfirmon që japin të njëjtat modele.

**Kusht i domosdoshëm:** `40 ≤ |M| ≤ 60`, sepse 10 tavolina me nga më së shumti 6 meshkuj mbajnë vetëm 60.

## 4. Kodimi i `AtMost_k`: sequential counter (Sinz 2005)

Për `x_1 + … + x_n ≤ k` shtohen variablat ndihmëse

```
s[i,j] = true  ⇐  ndër x_1, …, x_i të paktën j janë true          i ∈ {1..n−1},  j ∈ {1..k}
```

dhe klauzolat:

```
(¬x_1 ∨ s[1,1])
(¬s[1,j])                                       për 1 < j ≤ k
(¬x_i ∨ s[i,1])                                 për 1 < i < n
(¬s[i−1,1] ∨ s[i,1])                            për 1 < i < n
(¬x_i ∨ ¬s[i−1,j−1] ∨ s[i,j])                   për 1 < i < n,  1 < j ≤ k
(¬s[i−1,j] ∨ s[i,j])                            për 1 < i < n,  1 < j ≤ k
(¬x_i ∨ ¬s[i−1,k])                              për 1 < i ≤ n          ▷ tejkalimi i numëruesit ndalohet
```

Gjithsej `2nk + n − 3k − 1` klauzola dhe `(n − 1)·k` variabla ndihmëse. Kodimi ruan *arc consistency* nën unit propagation: sapo `k` literale bëhen true, të tjerat detyrohen false.

Shembull, `AtMost_1(x_1, x_2, x_3)`: `(¬x_1 ∨ s_1) ∧ (¬x_2 ∨ s_2) ∧ (¬s_1 ∨ s_2) ∧ (¬x_2 ∨ ¬s_1) ∧ (¬x_3 ∨ ¬s_2)`, pra `2·3·1 + 3 − 3 − 1 = 5` klauzola.

## 5. Madhësia e formulës

Për instancën kryesore (49 meshkuj, 51 femra, `|N| = 300`, `|P| = 25`), dalja e `python seating_sat.py formula`:

| Grupi | Klauzola | Variabla ndihmëse | Formula e numërimit |
|---|---:|---:|---|
| C1 të paktën një tavolinë | 100 | 0 | `G` |
| C2 më së shumti një tavolinë | 4,500 | 0 | `G · C(T, 2)` |
| C3 kapaciteti | 20,690 | 9,900 | `T · (2GK + G − 3K − 1)` |
| C4 çiftet e ndaluara | 3,000 | 0 | `T · |N|` |
| C5 çiftet e detyrueshme | 500 | 0 | `2T · |P|` |
| C6 balanca gjinore | 12,620 | 5,880 | `T · Σ_{g ∈ {M,F}} (13·n_g − 19)`, `n_M = 49`, `n_F = 51` |
| **Gjithsej** | **41,410** | **15,780** | variabla gjithsej: **16,780** |

Krahasim:

| Kodimi | Variabla | Klauzola |
|---|---:|---:|
| Sequential counter, C6 e thjeshtuar (i përdoruri) | 16,780 | 41,410 |
| Sequential counter, C6 në formën e përgjithshme | 115,840 | 239,590 |
| Binomial, pa variabla ndihmëse | 1,000 | ≈ 1.4 · 10^15 |

## 6. Korrektësia e formulës

`python seating_sat.py selftest` krahason formulën me **numërim të plotë** në 40 instanca të vogla të rastësishme (2–4 tavolina, 2–5 karriga, `D ∈ {0..3}`, çifte të rastësishme):

- me brute force gjenden të gjitha uljet valide sipas K1–K5,
- me SAT solver gjenden të gjitha modelet e formulës, të projektuara në `x[i,t]`,
- dy bashkësitë duhet të jenë **identike**, për katër kodime (sequential ose binomial, C6 e thjeshtuar ose e përgjithshme).

Rezultati: përputhje e plotë në të 40 instancat (6,426 ulje valide gjithsej). Gjithashtu u kontrollua numri i klauzolave `2nk + n − 3k − 1`.

Çdo zgjidhje e kthyer nga solveri kalon edhe nëpër `check_seating()`, një verifikues i pavarur që i kontrollon K1–K5 drejtpërdrejt mbi ulje.

## 7. Implementimi

Skedari: [`seating_sat.py`](seating_sat.py).

| Hapi | Funksioni |
|---|---|
| Leximi ose gjenerimi i instancës (JSON) | `Instance.load`, `generate` |
| Ndërtimi i CNF | `encode` (C1–C6), `at_most_k_seq`, `at_most_k_binomial` |
| Eksporti në DIMACS | `CNF.to_dimacs` → [`output/aheng_1.cnf`](output/aheng_1.cnf) |
| Zgjidhja | `solve_cnf` (PySAT: CaDiCaL 1.5.3, Glucose 4, MiniSat 2.2) |
| Dekodimi dhe verifikimi | `decode`, `check_seating` |
| Para-kontrolli numërues | `precheck` |

```bash
pip install python-sat
python seating_sat.py formula                                    # madhësia e formulës
python seating_sat.py generate --seed 1 --cannot 300 --must 25 -o instances/aheng_1.json
python seating_sat.py solve instances/aheng_1.json --dimacs output/aheng_1.cnf
python seating_sat.py selftest                                   # formula kundrejt brute force
python seating_sat.py experiment                                 # → rezultatet_sat.txt
```

Formati i instancës: `{"guests": 100, "tables": 10, "chairs": 10, "max_gender_diff": 3, "gender": "MFFM…", "cannot": [[1,5], …], "must": [[2,7], …]}`. Numri i variablës në DIMACS është `x[i,t] = (i − 1)·10 + t`.

**Thyerja e simetrisë (opsionale, `--symmetry`).** Tavolinat janë të këmbyeshme, pra çdo zgjidhje ka `10! = 3,628,800` kopje. Shtohen klauzolat njësi `¬x[i,t]` për `t > i` (mysafiri `i` ulet në një nga `i` tavolinat e para), që nuk humbin asnjë zgjidhje deri në riemërtim të tavolinave.

## 8. Rezultatet

Dalja e plotë: [`rezultatet_sat.txt`](rezultatet_sat.txt).

### 8.1 Instanca kryesore

[`instances/aheng_1.json`](instances/aheng_1.json): 49 meshkuj, 51 femra, 300 çifte të ndaluara, 25 çifte të detyrueshme.

- Kodimi: 0.01 s. Zgjidhja me CaDiCaL: **0.03 s**. Statusi: **SAT**.
- Verifikimi i pavarur: **0 shkelje**.

```
Tavolina  1 (5 M, 5 F, dallimi 0): M1m M2m M3m M6f M7f M8f M12f M15m M47f M96m
Tavolina  2 (4 M, 6 F, dallimi 2): M4f M10f M13f M14f M17f M19m M50m M56m M76f M93m
Tavolina  3 (4 M, 6 F, dallimi 2): M5f M9f M11f M20f M21f M22m M24m M26f M31m M66m
…
Tavolina 10 (5 M, 5 F, dallimi 0): M80f M81f M82f M88f M89m M90f M91m M94m M97m M100m
```

### 8.2 Instanca të pazgjidhshme

| Instanca | Arsyeja | SAT solver (limit 60 s) | Para-kontrolli |
|---|---|---|---|
| `aheng_unsat_grup11.json` | 11 mysafirë që duhet të ulen bashkë | UNSAT, 0.03 s | UNSAT |
| `aheng_unsat_gjinia.json` | 7 meshkuj që duhet të ulen bashkë (7 M + 3 F, dallimi 4) | UNSAT, 0.29 s | UNSAT |
| `aheng_unsat_kontradikte.json` | `(M1, M2)` njëkohësisht i ndaluar dhe i detyrueshëm | UNSAT, 0.03 s | UNSAT |
| `aheng_unsat_70_meshkuj.json` | 70 meshkuj, por vetëm `10 · 6 = 60` vende për meshkuj | **TIMEOUT** | UNSAT |

Rasti i fundit është mësimdhënës. Formula është korrekte dhe e pakënaqshme, por pamundësia është argument numërimi i tipit *pigeonhole*. Për formulat pigeonhole dihet se vërtetimet me rezolucion janë eksponenciale (Haken 1985), dhe solverët CDCL bazohen në rezolucion: edhe me variablat ndihmëse të numëruesve, solveri nuk e gjeti vërtetimin brenda 60 s. `precheck()` e dallon këtë menjëherë me aritmetikë: `|M| ≤ T · 6`, madhësia dhe përbërja gjinore e grupeve të detyrueshme (union-find), dhe çiftet e ndaluara brenda një grupi.

### 8.3 Çifte të ndaluara krejt të rastësishme

50 meshkuj, 50 femra, pa çifte të detyrueshme, 5 instanca për çdo `|N|`, limit 20 s:

| `|N|` | Dendësia e çifteve | SAT | TIMEOUT | Koha mes. (s) | Koha max (s) |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.00 | 5 | 0 | 0.29 | 0.55 |
| 500 | 0.10 | 5 | 0 | 0.55 | 1.62 |
| 1000 | 0.20 | 5 | 0 | 0.24 | 0.36 |
| 1200 | 0.24 | 5 | 0 | 0.09 | 0.15 |
| 1300 | 0.26 | 5 | 0 | 0.22 | 0.29 |
| 1400 | 0.28 | 5 | 0 | 1.89 | 3.37 |
| 1500 | 0.30 | 1 | 4 | 18.92 | 20.26 |
| 2000 | 0.40 | 0 | 5 | 20.48 | 21.35 |

Deri në 1,400 çifte të ndaluara (28% e të gjitha çifteve) çdo instancë zgjidhet brenda 3.4 s. Rreth 1,500 çifteve vështirësia rritet befas dhe solveri nuk përfundon brenda 20 s. Pa çifte të detyrueshme dhe pa gjini, problemi është ngjyrosje e barabartë e një grafi me 10 ngjyra, dhe kjo sjellje është tipike afër pragut të ngjyrosshmërisë. Për instancat pa përgjigje nuk dihet nëse janë të zgjidhshme.

### 8.4 Ndikimi i kodimit dhe i solverit (instanca kryesore)

| Kodimi dhe solveri | Variabla | Klauzola | Statusi | Koha (s) |
|---|---:|---:|---|---:|
| Sequential counter, C6 e thjeshtuar, CaDiCaL | 16,780 | 41,410 | SAT | 0.03 |
| Sequential counter, C6 e përgjithshme, CaDiCaL | 115,840 | 239,590 | SAT | 7.69 |
| C6 e thjeshtuar me thyerje simetrie, CaDiCaL | 16,780 | 41,455 | SAT | 0.03 |
| C6 e thjeshtuar, Glucose 4 | 16,780 | 41,410 | SAT | 0.20 |
| C6 e thjeshtuar, MiniSat 2.2 | 16,780 | 41,410 | SAT | 0.10 |

Thjeshtimi i C6, i mundshëm sepse tavolinat mbushen plot, e bën formulën 6 herë më të vogël dhe zgjidhjen rreth 250 herë më të shpejtë. Thyerja e simetrisë shton vetëm 45 klauzola njësi dhe në këtë instancë të lehtë nuk e ndryshon kohën.

## 9. Përfundim

- Problemi modelohet me **1000 variabla** `x[i,t]` dhe formulën `Φ = C1 ∧ … ∧ C6`: dy grupe klauzolash për "saktësisht një tavolinë", klauzola binare për çiftet, dhe tri kufizime kardinaliteti për tavolinë (kapaciteti, meshkujt, femrat).
- Kufizimet e kardinalitetit janë pjesa e vetme jo-triviale. Kodimi binomial është formulë e vlefshme por me `10^15` klauzola. Sequential counter e zvogëlon në **41,410 klauzola dhe 16,780 variabla**.
- Formula u verifikua kundrejt numërimit të plotë në 40 instanca të vogla dhe zgjidhet në 0.03 s për instancën me 100 mysafirë.
- SAT nuk është mjeti i duhur për argumente numërimi: instanca me 70 meshkuj nuk vërtetohet e pamundur brenda limitit, edhe pse një kontroll aritmetik e dallon menjëherë.

# Detyra 1: Social Golfers Problem, DFS me Backtracking

**Literatura:** AIMA (Russell & Norvig), kap. 3 (formulimi i problemit, DFS) dhe kap. 6 (CSP, backtracking); Michalewicz & Fogel, *How to Solve It: Modern Heuristics*, kap. 1–3; Musliu, *Basic Concepts of Problem Solving* dhe *Uninformed Search* (sllajdet e kursit); CSPLib, problemi `prob010` (Social Golfers).

## 1. Përshkrimi i problemit

32 lojtarë golfi luajnë një herë në javë, gjithmonë në grupe me nga 4. **Për sa javë mund të luajnë në mënyrë që asnjë çift lojtarësh të mos jetë në të njëjtin grup më shumë se një herë?**

Forma e përgjithshme e problemit: a mund të planifikohen `n = g × p` lojtarë në `g` grupe me nga `p` lojtarë për `w` javë, në mënyrë që asnjë çift lojtarësh të mos luajë në të njëjtin grup më shumë se një herë? Instanca jonë është **g = 8, p = 4, n = 32** (shënimi `8-4-w`).

## 2. Modelimi i problemit

Problemi modelohet në dy mënyra që plotësojnë njëra-tjetrën:

### 2.1 Si problem kërkimi (AIMA, kap. 3.1)

| Komponenti | Përkufizimi |
|---|---|
| **Gjendja** | Orari i pjesshëm: për çdo javë, grupi i caktuar për secilin lojtar (ose "ende i pacaktuar"). |
| **Gjendja fillestare** | Orari bosh. Me thyerjen e simetrisë, java 1 është e fiksuar (shih 3.3). |
| **Veprimet** | Lojtari i radhës `i` në javën e radhës `w` vendoset në grupin `k ∈ {0..g-1}`. |
| **Modeli i tranzicionit** | `Result(s, x[w][i] = k)` = orari `s` me lojtarin `i` të shtuar në grupin `k` të javës `w`. |
| **Goal test** | Të gjitha `n·w` caktimet janë bërë dhe `f(s) = 0` (asnjë constraint nuk shkelet). |
| **Kostoja e shtegut** | Nuk ka rëndësi: të gjitha zgjidhjet janë në të njëjtën thellësi `n·w`. Kërkojmë **një** zgjidhje të vlefshme, jo shtegun më të lirë. |

### 2.2 Si Constraint Satisfaction Problem (AIMA, kap. 6)

- **Hard constraints:**
  - **C1 (madhësia e grupit):** çdo grup në çdo javë ka saktësisht `p` lojtarë.
  - **C2 (socializimi):** dy lojtarë `i ≠ j` janë në të njëjtin grup në **më së shumti një** javë.
  - **C3 (partition):** çdo lojtar luan saktësisht në një grup në javë. Ky kusht plotësohet automatikisht nga reprezentimi i zgjedhur.
- **Soft constraints:** nuk ka. Megjithatë, versioni i optimizimit, ku synojmë sa më shumë javë `w`, mund të shihet si objektiv shtesë.

## 3. Reprezentimi i problemit

### 3.1 Reprezentimi i zgjidhjes (variablat dhe domain-i)

Reprezentimi i përdorur në implementim:

```
Variablat:   x[w][i]  për w = 1..W (java),  i = 0..n-1 (lojtari)      → n·W variabla
Domain:      D(x[w][i]) = {0, 1, …, g-1}  (indeksi i grupit)          → |D| = g = 8
Constraints: C1:  |{ i : x[w][i] = k }| = p                ∀ w, k
             C2:  |{ w : x[w][i] = x[w][j] }| ≤ 1           ∀ i < j
```

Ky reprezentim e plotëson automatikisht C3, sepse çdo lojtar merr saktësisht një vlerë grupi në javë. Kështu mbeten për t'u kontrolluar vetëm C1 dhe C2.

Shembull: java 1 në tabelën e detyrës (`0,1,2,3 | 4,5,22,23 | …`) në këtë reprezentim shkruhet `x[1] = [0,0,0,0, 1,1,2,2, …]`.

Në kod mbahen edhe dy struktura ndihmëse për efikasitet: `schedule[w][k]`, lista e lojtarëve të grupit, dhe `met[i]`, një *bitmask* i lojtarëve që `i` ka takuar tashmë. Me to, kontrolli i C2 bëhet me një operacion `AND` në kohë O(1).

### 3.2 Reprezentime alternative (për krahasim në landscape)

| ID | Reprezentimi | Madhësia e hapësirës |
|---|---|---|
| R1 | Çdo "slot" (java, grupi, pozita) merr një lojtar `0..n-1` | `n^(n·w)` |
| R2 | Çdo javë është një permutacion i `n` lojtarëve, të ndarë në blloqe me nga `p` | `(n!)^w` |
| **R3** | **Lojtar → grup** (ai që përdoret) | `g^(n·w)` |
| R4 | Çdo javë është një ndarje e pa-renditur e lojtarëve në `g` grupe | `P^w`, ku `P = n! / ((p!)^g · g!)` |

R2 dhe R4 plotësojnë C1 automatikisht. R4 është më kompakti sepse eliminon edhe simetritë brenda grupit dhe ndërmjet grupeve.

### 3.3 Thyerja e simetrive

Simetritë nuk ndryshojnë ekzistencën e zgjidhjes, por e zmadhojnë pemën. Në implementim (opsioni `--no-symmetry` i çaktivizon) përdoren tri thyerje:

1. **Riemërtimi i lojtarëve:** java 1 fiksohet në `{0,1,2,3}, {4,5,6,7}, …, {28,29,30,31}`. Çdo zgjidhje mund të shndërrohet në këtë formë me një permutacion të emrave.
2. **Renditja e grupeve:** grupet në një javë renditen sipas lojtarit më të vogël. Prandaj lojtari `i` mund të hapë **vetëm grupin e parë bosh**.
3. **Renditja e javëve:** javët 2..w janë të ndërrueshme. Partneri më i vogël i lojtarit 0 ndryshon çdo javë, prandaj kërkojmë `partner₀(2) < partner₀(3) < … < partner₀(w)`.

## 4. Objective function

**Objective function** (minimizim):

```
f(s) = Σ_{i<j} max(0, m_ij − 1)  +  Σ_{w,k} | |G_wk| − p |
```

ku `m_ij` = numri i javëve në të cilat lojtarët `i` dhe `j` janë në të njëjtin grup, dhe `|G_wk|` = madhësia e grupit `k` në javën `w`.

- Termi i parë numëron **takimet e përsëritura** (shkeljet e C2).
- Termi i dytë numëron **shkeljet e madhësisë së grupit** (C1). Në reprezentimin R4 ky term është gjithmonë 0.
- **`f(s) = 0` ⇔ `s` është zgjidhje e vlefshme.** Funksioni `objective()` në kod e llogarit këtë vlerë dhe përdoret për të verifikuar çdo zgjidhje të gjetur.

**Versioni i optimizimit** i pyetjes "për sa javë?": `max w` ashtu që ekziston `s` me `f(s) = 0`. Programi e zgjidh duke provuar `w = 1, 2, 3, …` me radhë.

**Kufiri i sipërm:** çdo javë, lojtari takon `p − 1 = 3` lojtarë të rinj, dhe gjithsej ka `n − 1 = 31` lojtarë të tjerë. Prandaj:

```
w ≤ ⌊(n − 1)/(p − 1)⌋ = ⌊31/3⌋ = 10
```

## 5. Landscape

### 5.1 Madhësia e hapësirës së kërkimit për instancën 8-4-10

Rezultati i `python social_golfers_dfs.py --landscape`:

| Reprezentimi | Madhësia |
|---|---|
| R1: `n^(n·w)` = 32^320 | ≈ 10^481.6 |
| R2: `(n!)^w` = (32!)^10 | ≈ 10^354.2 |
| R3: `g^(n·w)` = 8^320 | ≈ 9.745 × 10^288 |
| R4: `P^w`, me `P` = 32!/(24^8 · 8!) = 59,287,247,761,257,140,625 | ≈ 5.366 × 10^197 |
| R4 + java 1 fikse + javë të pa-renditura: `C(P−1, w−1)` | ≈ 2.494 × 10^172 |

Rezultati: zgjedhja e reprezentimit dhe thyerja e simetrive e zvogëlojnë hapësirën me më shumë se **300 rende madhësie**, por ajo mbetet shumë e madhe për enumerim të plotë.

### 5.2 Pema e kërkimit dhe kompleksiteti i DFS

Pema e kërkimit në reprezentimin R3, me javën 1 të fiksuar, ka:

- **Faktori i degëzimit:** `b = g = 8`
- **Thellësia:** `d = n·(w−1)`. Për `w = 10`, `d = 288`. Të gjitha zgjidhjet janë në këtë thellësi.
- **Nyjet në pemën e plotë:** `1 + b + b² + … + b^d = (b^(d+1) − 1)/(b − 1)`. Për `w = 10` kjo jep ≈ 1.406 × 10^260 nyje, dhe për `w = 9` ≈ 1.774 × 10^231.
- **Rasti më i keq për DFS:** vizitohet e gjithë pema, pra **kohë O(b^d)**. **Memoria O(b·d)** (në implementimin rekurziv: O(d)), sepse ruhet vetëm shtegu aktual dhe vlerat e provuara në çdo nivel.
- DFS është **complete** në këtë pemë, sepse thellësia është e fundme, por **jo optimal**. Kjo nuk ka rëndësi këtu, sepse të gjitha zgjidhjet kanë kosto të njëjtë.

Backtracking-u (kontrolli i C1 dhe C2 para zgjerimit) e pret pothuajse të gjithë pemën. Për `w = 9`, DFS vizitoi vetëm **328 nyje** nga ~10^231 të mundshme.

### 5.3 Landscape ekzakt për një instancë të vogël (3-2-w, n = 6)

Për instancën 3-2-w, enumerimi i plotë i R4 tregon shpërndarjen e vlerave të `f(s)` (`python social_golfers_dfs.py -g 3 -p 2 -w 5 --landscape`):

| f(s) | w = 4 (50,625 gjendje) | w = 5 (759,375 gjendje) |
|---:|---:|---:|
| 0 | 720 (1.42%) | 720 (0.095%) |
| 1 | 4,320 (8.53%) | – |
| 2 | 9,720 (19.20%) | 32,400 (4.27%) |
| 3 | 18,720 (36.98%) | 64,800 (8.53%) |
| 4 | 8,640 (17.07%) | 210,600 (27.73%) |
| 5 | 7,020 (13.87%) | 192,240 (25.32%) |
| 6 | 840 (1.66%) | 177,600 (23.39%) |
| ≥7 | 645 (1.27%) | 81,015 (10.67%) |

Interpretimi:

- **Kontroll i saktësisë:** për `w = 5` ka saktësisht `720 = 6 × 5!` zgjidhje. Grafi K₆ ka 6 1-faktorizime, dhe javët mund të renditen në 5! mënyra, prandaj numri përputhet me teorinë.
- Zgjidhjet janë një pjesë **gjithnjë e më e vogël** e hapësirës kur `w` rritet: 1.42% → 0.095%. Për 8-4-10 kjo pjesë është praktikisht zero.
- Shumica e gjendjeve kanë vlera të mesme të `f`. Landscape-i ka shumë **plateau**, pra gjendje fqinje me të njëjtën `f`. Kjo i bën problemet e tilla të vështira edhe për local search.

## 6. Implementimi: DFS me Backtracking

Skedarët: [`social_golfers_dfs.py`](social_golfers_dfs.py) (DFS në reprezentimin bazë, të gjitha instancat `g-p-w`) dhe [`social_golfers_orbit_dfs.py`](social_golfers_orbit_dfs.py) (DFS në reprezentimin simetrik për 8-4-10, shih 7.2). Të dy përdorin vetëm librarinë standarde të Python ≥ 3.9.

Algoritmi, sipas pseudokodit të backtracking-ut në AIMA, Fig. 6.5:

```
DFS(depth):
    nodes += 1
    if depth == numri_i_variablave: return TRUE              ▷ goal test
    (w, i) ← order[depth]                                    ▷ renditje statike
    for k in 0..g-1:                                         ▷ domain, renditje statike
        if |G[w][k]| = p:            continue                ▷ C1
        if G[w][k] bosh dhe është hapur tashmë një grup bosh: break   ▷ simetria 2
        if met[i] ∩ G[w][k] ≠ ∅:     continue                ▷ C2 → backtrack
        if shkel renditjen e javëve: continue                ▷ simetria 3
        assign(x[w][i] = k)
        if DFS(depth + 1): return TRUE
        unassign(x[w][i] = k);  backtracks += 1              ▷ BACKTRACK
    return FALSE
```

Algoritmi mbetet **i painformuar**: renditja e variablave dhe e vlerave është **statike** dhe nuk përdor heuristikë si MRV ose LCV. Implementimi ofron dy renditje statike të variablave:

- `--order player` (default): `x[2][0], x[3][0], …, x[w][0], x[2][1], …`, pra të gjitha javët e lojtarit `i` caktohen para lojtarit `i+1`.
- `--order week`: `x[2][0], x[2][1], …, x[2][31], x[3][0], …`, pra javë pas jave.

### Përdorimi

```bash
python social_golfers_dfs.py                     # 8-4-w: kërkon w maksimal (time-limit 60s për çdo w)
python social_golfers_dfs.py -w 9                # vetëm instanca 8-4-9, me orarin e printuar
python social_golfers_dfs.py --order week        # renditja javë-pas-jave (për krahasim)
python social_golfers_dfs.py -g 3 -p 3           # instancë tjetër (9 lojtarë në grupe me 3)
python social_golfers_dfs.py -g 3 -p 2 -w 5 --no-symmetry
python social_golfers_dfs.py --landscape         # llogaritja e landscape

# 10 javë (optimumi) - DFS mbi reprezentimin simetrik (~3-4 min), shih 7.2
python social_golfers_orbit_dfs.py
python social_golfers_orbit_dfs.py --automorphisms literatura_aguado_2004.txt
```

## 7. Rezultatet

### 7.1 Instanca 8-4-w (32 lojtarë), time-limit 60 s për çdo w

| w | `--order player`: statusi | nyje | backtracks | koha | `--order week`: statusi | nyje |
|---:|---|---:|---:|---:|---|---:|
| 1–5 | zgjidhje | ≤ 129 | 0 | < 1 ms | zgjidhje | ≤ 129 |
| 6 | zgjidhje | 169 | 8 | < 1 ms | **time-limit** | 7.2–15.2 milion |
| 7 | zgjidhje | 201 | 8 | < 1 ms | – | – |
| 8 | zgjidhje | 296 | 71 | 1 ms | – | – |
| **9** | **zgjidhje** | **328** | 71 | 1–2 ms | – | – |
| 10 | time-limit | 15–31 milion* | 15–31 milion* | 60 s | – | – |

\* Kufiri është kohor (60 s), prandaj numri i nyjeve varet nga shpejtësia e kompjuterit: 14.9 milion në një makinë, 31.4 milion në një tjetër. Në asnjë rast nuk u gjet zgjidhje për w = 10.

**Orari i gjetur për 9 javë** (`f(s) = 0`, i verifikuar me `validate()`):

```
Week 1  | 0,1,2,3   | 4,5,6,7   | 8,9,10,11  | 12,13,14,15 | 16,17,18,19 | 20,21,22,23 | 24,25,26,27 | 28,29,30,31
Week 2  | 0,4,8,12  | 1,5,9,13  | 2,6,10,14  | 3,7,11,15   | 16,20,24,28 | 17,21,25,29 | 18,22,26,30 | 19,23,27,31
Week 3  | 0,5,10,15 | 1,4,11,14 | 2,7,8,13   | 3,6,9,12    | 16,21,26,31 | 17,20,27,30 | 18,23,24,29 | 19,22,25,28
Week 4  | 0,6,16,22 | 1,7,17,23 | 2,4,18,20  | 3,5,19,21   | 8,14,24,30  | 9,15,25,31  | 10,12,26,28 | 11,13,27,29
Week 5  | 0,7,18,21 | 1,6,19,20 | 2,5,16,23  | 3,4,17,22   | 8,15,26,29  | 9,14,27,28  | 10,13,24,31 | 11,12,25,30
Week 6  | 0,9,17,24 | 1,8,16,25 | 2,11,19,26 | 3,10,18,27  | 4,13,21,28  | 5,12,20,29  | 6,15,23,30  | 7,14,22,31
Week 7  | 0,11,20,31| 1,10,21,30| 2,9,22,29  | 3,8,23,28   | 4,15,16,27  | 5,14,17,26  | 6,13,18,25  | 7,12,19,24
Week 8  | 0,13,19,30| 1,12,18,31| 2,15,17,28 | 3,14,16,29  | 4,9,23,26   | 5,8,22,27   | 6,11,21,24  | 7,10,20,25
Week 9  | 0,14,23,25| 1,15,22,24| 2,12,21,27 | 3,13,20,26  | 4,10,19,29  | 5,11,18,28  | 6,8,17,31   | 7,9,16,30
```

### 7.2 Zgjidhja optimale: 10 javë

**Përgjigjja e pyetjes së detyrës: 32 lojtarë mund të luajnë 10 javë**, që është edhe kufiri i sipërm teorik. Orari i mëposhtëm u gjet nga **DFS me backtracking** (`social_golfers_orbit_dfs.py`) pas 9,587,979 nyjeve, në afërsisht 200 s:

```
Week 1  | 0,1,8,9    | 2,3,10,11  | 4,5,12,13  | 6,7,14,15  | 16,17,18,19 | 20,21,22,23 | 24,25,30,31 | 26,27,28,29
Week 2  | 0,2,29,31  | 1,3,28,30  | 4,6,25,27  | 5,7,24,26  | 8,14,19,21  | 9,15,18,20  | 10,12,17,23 | 11,13,16,22
Week 3  | 0,3,5,6    | 1,2,4,7    | 8,10,13,15 | 9,11,12,14 | 16,21,26,31 | 17,20,27,30 | 18,23,24,29 | 19,22,25,28
Week 4  | 0,7,17,22  | 1,6,16,23  | 2,5,19,20  | 3,4,18,21  | 8,11,29,30  | 9,10,28,31  | 12,15,25,26 | 13,14,24,27
Week 5  | 0,10,16,24 | 1,11,17,25 | 2,8,18,26  | 3,9,19,27  | 4,14,20,28  | 5,15,21,29  | 6,12,22,30  | 7,13,23,31
Week 6  | 0,11,20,26 | 1,10,21,27 | 2,9,22,24  | 3,8,23,25  | 4,15,16,30  | 5,14,17,31  | 6,13,18,28  | 7,12,19,29
Week 7  | 0,12,21,28 | 1,13,20,29 | 2,14,23,30 | 3,15,22,31 | 4,8,17,24   | 5,9,16,25   | 6,10,19,26  | 7,11,18,27
Week 8  | 0,13,19,30 | 1,12,18,31 | 2,15,17,28 | 3,14,16,29 | 4,9,23,26   | 5,8,22,27   | 6,11,21,24  | 7,10,20,25
Week 9  | 0,14,18,25 | 1,15,19,24 | 2,12,16,27 | 3,13,17,26 | 4,10,22,29  | 5,11,23,28  | 6,8,20,31   | 7,9,21,30
Week 10 | 0,15,23,27 | 1,14,22,26 | 2,13,21,25 | 3,12,20,24 | 4,11,19,31  | 5,10,18,30  | 6,9,17,29   | 7,8,16,28
Objective f(s) = 0  | valid = True
```

Çdo lojtar takon 30 nga 31 lojtarët e tjerë. Çiftet `{x, x+4}` brenda çdo blloku me 8 lojtarë (`{0,4}`, `{1,5}`, …) nuk takohen kurrë.

**Si u arrit?** Algoritmi mbetet DFS me backtracking. Ndryshoi **reprezentimi**:

1. **Vëzhgimi nga literatura.** Orari i publikuar i A. Aguado-s (2004, [`literatura_aguado_2004.txt`](literatura_aguado_2004.txt)) është i njëjti nga i cili është marrë shembulli i javës 1 në tekstin e detyrës. Programi ynë e verifikon atë (`f(s) = 0`) dhe gjen që ka **grup automorfizmash me rend 8**, izomorf me (Z₂)³: 7 permutacione me 16 cikle me gjatësi 2, plus identiteti. Komanda: `python social_golfers_orbit_dfs.py --automorphisms literatura_aguado_2004.txt`.
2. **Reprezentimi simetrik** (teknika e "grupit të automorfizmave të përshkruar", Kramer–Mesner, nga teoria e dizajneve kombinatorike):
   - Lojtari shkruhet si `(r, g)`, me `r ∈ {0..3}` dhe `g ∈ (Z₂)³ = {0..7}`.
   - Grupi G vepron si `(r, g) → (r, g ⊕ t)`.
   - Kërkohen vetëm orare ku **çdo javë është invariante nën G**.
   - 496 çiftet e lojtarëve bien në 76 orbita. Prej tyre 4 orbita (16 çifte) janë çiftet që nuk takohen kurrë, prandaj **72 orbita duhet të mbulohen saktësisht një herë**.
   - Ka **4,800 java kandidate** G-invariante.
3. **Kërkimi DFS:**
   - nyja = javët e zgjedhura deri tani
   - variabla = orbita e parë e pambuluar sipas një **renditjeje statike**
   - vlerat = javët që e mbulojnë këtë orbitë
   - backtrack kur një javë do ta mbulonte një orbitë për herë të dytë, pra kur shkelet C2
   - goal = 10 javë me `f(s) = 0`
4. **Landscape i reprezentimit të ri:** zgjedhja e 10 javëve nga 4,800 jep `C(4800, 10) ≈ 1.77 × 10^30` gjendje, krahasuar me ≈ 2.5 × 10^172 në R4. Pema ka thellësi `d = 10` dhe degëzim deri në 1,184.

Ky kërkim është **i plotë vetëm brenda orareve G-invariante**. Gjen zgjidhje, por nuk mund të provojë mosekzistencën e zgjidhjeve të përgjithshme. Orari i gjetur **nuk është kopje** e orarit të Aguado-s. Nga literatura u mor vetëm ideja e simetrisë, ndërsa DFS e ndërtoi orarin nga zero.

### 7.3 Analiza

1. **DFS me backtracking në reprezentimin bazë gjen 9 javë për 32 lojtarë në më pak se 2 ms**, por jo 10 javë: 15–31 milion nyje në 60 s (varësisht nga kompjuteri), dhe 205 milion nyje në 15 min në një provë të veçantë. U provuan edhe renditje të rastësishme të vlerave me rinisje (*randomized restarts*, 4 × ~107 milion nyje) dhe kufizimi σ(x) = x+16, pa sukses. Me **reprezentimin simetrik** (7.2), DFS gjen optimumin prej **10 javësh**. Mësimi kryesor: te kërkimi i painformuar, **reprezentimi i problemit** përcakton madhësinë e pemës dhe shpesh ka më shumë rëndësi se vetë algoritmi.
2. **Renditja e variablave ka efekt dramatik**, edhe pse të dyja renditjet janë statike dhe të painformuara:
   - Me renditjen *javë-pas-jave*, DFS i plotëson javët 2–5 në mënyrë "greedy", duke krijuar strukturën e dy gjysmave të ndara `{0..15}` dhe `{16..31}`. Pas 5 javësh, lojtari 0 i ka takuar të gjithë lojtarët 1..15, ndërsa lojtarët 16..31 janë takuar të gjithë me njëri-tjetrin. Prandaj java 6 është e pamundur.
   - Gabimi është bërë në javën 2, por *chronological backtracking* duhet të provojë së pari të gjitha alternativat e javëve 3–5. Ky është fenomeni i njohur **thrashing**.
   - Renditja *lojtar-pas-lojtari* i "përzien" gjysmat herët (java 4 në tabelën më lart) dhe shmang këtë kurth.
3. **Thyerja e simetrive** zvogëlon hapësirën R4 me faktorin ≈ `P · (w−1)!` (≈ 2.15 × 10^25 për 8-4-10), pa humbur zgjidhje.
4. Për instancat e vogla (3-2-5 dhe 3-3-4, ky i fundit është struktura e planit afin AG(2,3)), DFS gjen orarin optimal (`w` = kufiri i sipërm) menjëherë.

## 8. Përgjigjet e pyetjeve të detyrës

### Pyetja 1: Për sa javë mund të luajnë 32 lojtarë në grupe me nga 4, pa u takuar dy lojtarë më shumë se një herë?

**Përgjigjja: 10 javë.**

- **Pse jo më shumë?** Çdo javë lojtari takon 3 lojtarë të rinj, dhe gjithsej ka 31 lojtarë të tjerë. Pas 10 javësh ka takuar 30 prej tyre, prandaj java e 11-të do të kërkonte 3 të rinj, ndërsa ka mbetur vetëm 1. Kufiri `⌊31/3⌋ = 10` nuk mund të kapërcehet.
- **Pse saktësisht 10?** Orari 10-javor ekziston: u gjet nga DFS me backtracking (seksioni 7.2) dhe u verifikua me `f(s) = 0`.
- Java 1 e shembullit në tekstin e detyrës (`0,1,2,3 | 4,5,22,23 | 6,7,20,21 | 8,25,26,27 | 9,10,11,24 | 12,13,15,30 | 14,28,29,31 | 16,17,18,19`) është java 1 e orarit të njohur 10-javor të Aguado-s (2004). Edhe ai orar kontrollohet me programin tonë dhe del `f(s) = 0` ([`literatura_aguado_2004.txt`](literatura_aguado_2004.txt)).

### Pyetja 2: A është e mundur të planifikohen n = g × p lojtarë në g grupe me p lojtarë për w javë, pa u takuar dy lojtarë më shumë se një herë?

**Përgjigjja: varet nga `g`, `p` dhe `w`. Nuk është gjithmonë e mundur.**

1. **Kusht i nevojshëm:** `w ≤ ⌊(n − 1)/(p − 1)⌋`, me të njëjtin argument si më lart. Për `w` më të madh, përgjigjja është gjithmonë **jo**.
2. **Kushti nuk është i mjaftueshëm.** Kufiri nuk arrihet gjithmonë. DFS me backtracking e vërteton këtë për instancat e vogla: kur DFS e shteron gjithë pemën pa gjetur zgjidhje (statusi `NUK KA ZGJIDHJE`), kjo është **provë** që zgjidhja nuk ekziston. Thyerja e simetrive nuk humb asnjë zgjidhje, prandaj kërkimi mbetet i plotë.
3. **Për një instancë konkrete**, përgjigjja jepet nga programi: `python social_golfers_dfs.py -g G -p P` provon `w = 1, 2, …` deri te kufiri.

Rezultatet e DFS (`python social_golfers_dfs.py -g G -p P`, time-limit 60 s):

| Instanca g-p | n | Kufiri `⌊(n−1)/(p−1)⌋` | Maksimumi i gjetur nga DFS | Kufiri arrihet? |
|---|---:|---:|---:|---|
| 2-2 | 4 | 3 | 3 | po |
| 2-3 | 6 | 2 | **1** (w = 2: e vërtetuar e pamundur, 3 nyje) | **jo** |
| 3-2 | 6 | 5 | 5 | po |
| 3-3 | 9 | 4 | 4 | po |
| 4-2 | 8 | 7 | 7 | po |
| 4-3 | 12 | 5 | **4** (w = 5: e vërtetuar e pamundur, 229,790 nyje) | **jo** |
| 4-4 | 16 | 5 | 5 | po |
| 5-3 | 15 | 7 | 7 (problemi klasik i Kirkman-it, 15 vajzat e shkollës) | po |
| 5-4 | 20 | 6 | ≥ 2 (w = 3 nuk përfundoi brenda 60 s) | i pavendosur nga DFS |
| **8-4** | **32** | **10** | **10** (seksioni 7.2) | **po** |

Shembull i thjeshtë pse 2-3 nuk arrin kufirin: java 1 i ndan 6 lojtarët në `{0,1,2}` dhe `{3,4,5}`. Çdo grup me 3 lojtarë në javën 2 përmban, sipas parimit të kafazit të pëllumbave, të paktën 2 lojtarë nga i njëjti grup i javës 1, të cilët janë takuar tashmë. Prandaj java 2 është e pamundur, dhe DFS e vërteton këtë pas vetëm 3 nyjeve.

**Përfundimi:** problemi i përgjithshëm është problem vendimi (*decision problem*). Përgjigjja "po" vërtetohet duke gjetur një orar me `f(s) = 0`, ndërsa përgjigjja "jo" vërtetohet duke shteruar hapësirën e kërkimit. DFS me backtracking i bën të dyja për instancat e vogla. Për instancat e mëdha (p.sh. 5-4 me w ≥ 3), hapësira është shumë e madhe për t'u shteruar brenda kohës së dhënë. Prandaj nevojiten reprezentime më të mira, si ai simetrik në 7.2, ose rezultate nga teoria e dizajneve kombinatorike.

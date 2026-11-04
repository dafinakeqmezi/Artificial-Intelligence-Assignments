# Detyra 2: Sudoku Solver, BFS me Backtracking

**Literatura:** AIMA, kap. 3 (BFS, kompleksiteti) dhe kap. 6 (Sudoku si CSP, backtracking); Michalewicz & Fogel, kap. 1–3; Musliu, *Basic Concepts of Problem Solving* dhe *Uninformed Search*; Felgenhauer & Jarvis (2005), *Mathematics of Sudoku I*; [sudoku-space.com: What is Sudoku?](http://www.sudoku-space.com/sudoku.php) (linku në tekstin e detyrës).

## 1. Përshkrimi i problemit

Sudoku është një tabelë 9×9 e ndarë në 9 kuti 3×3. Disa qeli janë të dhëna. Duhet të plotësohen qelitë bosh me numrat 1–9 ashtu që çdo numër të shfaqet **saktësisht një herë** në çdo rresht, në çdo kolonë dhe në çdo kuti 3×3. Programi zgjidh enigma në tri nivele: **Easy, Medium, Hard**.

Sipas burimit të detyrës ([sudoku-space.com](http://www.sudoku-space.com/sudoku.php)):

- Një Sudoku ka **të paktën 17** numra të dhënë, normalisht **22–30**.
- Ekzistojnë **6,670,903,752,021,072,936,960** tabela të mundshme.
- Për fillestarët përshkruhen dy teknika:
  - **counting**: një qeli ka vetëm një numër të mundshëm
  - **cross-hatching**: një numër ka vetëm një vend të mundshëm në rresht, kolonë ose rajon

### 1.1 Kriteri i niveleve

Nivelet përcaktohen në mënyrë objektive me këto dy teknika (`python sudoku_bfs.py --analyze`):

| Niveli | Kriteri |
|---|---|
| **Easy** | Zgjidhet plotësisht vetëm me *counting* + *cross-hatching*, me ≥ 30 numra të dhënë. |
| **Medium** | Zgjidhet ende vetëm me *counting* + *cross-hatching*, por me 22–29 numra të dhënë, pra më shumë hapa. |
| **Hard** | **Nuk** zgjidhet me këto dy teknika. Kërkon kërkim (provë-gabim). |

Rezultati i analizës për 11 enigmat. Të gjitha kanë **zgjidhje unike**, të verifikuar me numërues zgjidhjesh.

| Niveli | të dhëna | hapa *counting* | hapa *cross-hatching* | qeli që mbeten | Burimi |
|---|---:|---:|---:|---:|---|
| Easy | 31 | 19 | 31 | 0 | **sudoku-space.com, shembulli "How to solve a Sudoku" (Step 1)** |
| Easy | 30 | 13 | 38 | 0 | Wikipedia, shembulli standard |
| Easy | 32 | 10 | 39 | 0 | Project Euler 96, Grid 01 |
| Easy | 30 | 13 | 38 | 0 | Project Euler 96, Grid 02 |
| Easy | 30 | 12 | 39 | 0 | Project Euler 96, Grid 04 |
| Medium | 28 | 12 | 41 | 0 | Project Euler 96, Grid 03 |
| Medium | 25 | 19 | 37 | 0 | Grid 02 me 5 numra të hequr* |
| Medium | 24 | 17 | 40 | 0 | Wikipedia me 6 numra të hequr* |
| Hard | 23 | 0 | 2 | **56** | enigmë me 23 të dhëna |
| Hard | 21 | 0 | 0 | **60** | Arto Inkala (2012), "World's hardest Sudoku" |
| Hard | 17 | 0 | 3 | **61** | enigmë minimale me 17 të dhëna |

\* Enigmat e derivuara u krijuan duke hequr numra të dhënë një nga një. Një numër hiqej vetëm nëse zgjidhja mbetej unike dhe e zgjidhshme vetëm me dy teknikat bazë.

## 2. Modelimi i problemit

### 2.1 Si problem kërkimi (AIMA, kap. 3.1)

| Komponenti | Përkufizimi |
|---|---|
| **Gjendja** | Tabela 9×9, ku disa qeli janë bosh (0). |
| **Gjendja fillestare** | Enigma e dhënë. |
| **Veprimet** | Vendos vlerën `v ∈ {1..9}` në **qelinë e radhës bosh**. Rendi i qelive është fiks: rresht pas rreshti, nga e majta në të djathtë. |
| **Modeli i tranzicionit** | `Result(s, v)` = tabela `s` me qelinë e radhës të mbushur me `v`. |
| **Goal test** | Asnjë qeli bosh dhe `f(s) = 0`. |
| **Kostoja e shtegut** | Nuk ka rëndësi: çdo zgjidhje është në thellësinë `k` = numri i qelive bosh. |

### 2.2 Si CSP (AIMA, kap. 6.2.6)

- **Variablat:** `X = {x_rc : qelia (r, c) është bosh}`, gjithsej `k` variabla. Për Easy, k = 49–51; për Medium, k = 53–57; për Hard, k = 58–64.
- **Domain:** `D(x_rc) = {1, …, 9}`. Qelitë e dhëna kanë domain me një vlerë.
- **Hard constraints:** 27 constraints *AllDifferent*:
  - 9 rreshta: `AllDiff(x_r1, …, x_r9)`
  - 9 kolona: `AllDiff(x_1c, …, x_9c)`
  - 9 kuti 3×3: `AllDiff(qelitë e kutisë b)`
  - Në formë binare: `x_a ≠ x_b` për çdo dy qeli "fqinje" (peers), pra 81·20/2 = **810 constraints binare**.
  - Qelitë e dhëna nuk ndryshohen.
- **Soft constraints:** nuk ka.

## 3. Reprezentimi i problemit

**Reprezentimi i zgjidhjes:** një varg me 81 vlera (`bytes` në Python), rresht pas rreshti, ku 0 = bosh. Kjo është forma më e drejtpërdrejtë dhe e lejon BFS të ruajë shumë gjendje në memorie në mënyrë kompakte (81 bajt për gjendje).

Struktura ndihmëse: `PEERS[c]` = 20 qelitë që ndajnë rresht, kolonë ose kuti me qelinë `c`. Kontrolli i konsistencës për vlerën `v` në qelinë `c` bëhet si `v ∉ {s[p] : p ∈ PEERS[c]}`.

**Reprezentime alternative** (për landscape):

| ID | Reprezentimi | Constraints që plotësohen automatikisht |
|---|---|---|
| **R1** | Çdo qeli bosh merr 1..9 (i përdoruri) | asnjë |
| R2 | Çdo rresht është një permutacion i numrave që mungojnë | rreshtat |

## 4. Objective function

```
f(s) = Σ_{u ∈ U} ( |vlerat jo-bosh në u| − |vlerat e ndryshme në u| )  +  #qelitë_bosh(s)
```

ku `U` = 27 njësitë (9 rreshta, 9 kolona, 9 kuti).

- Termi i parë numëron **përsëritjet** (konfliktet) në çdo njësi.
- Termi i dytë penalizon qelitë e pambushura, që një tabelë e pjesshme të mos konsiderohet zgjidhje.
- **`f(s) = 0` ⇔ `s` është tabelë e plotë dhe valide.** Funksioni `objective()` verifikon çdo zgjidhje. Përveç kësaj, `respects_givens()` kontrollon që numrat e dhënë nuk janë ndryshuar.

Gjatë BFS, gjendjet e pjesshme mbahen gjithmonë me **0 përsëritje** falë backtracking-ut. Prandaj për to `f(s)` = numri i qelive që ende mungojnë.

## 5. Landscape

### 5.1 Madhësia e hapësirës për secilën enigmë

Rezultati i `python sudoku_bfs.py --landscape`:

| Niveli | Enigma | të dhëna | k (bosh) | R1: `9^k` | R2: `Π (m_r)!` | Nyjet e pemës së plotë `Σ_{i=0..k} 9^i` |
|---|---|---:|---:|---:|---:|---:|
| Easy | sudoku-space.com (Step 1) | 31 | 50 | 5.154e47 | 1.101e23 | 5.798e47 |
| Easy | Wikipedia | 30 | 51 | 4.638e48 | 2.407e23 | 5.218e48 |
| Easy | Project Euler 96, Grid 01 | 32 | 49 | 5.726e46 | 7.802e21 | 6.442e46 |
| Easy | Project Euler 96, Grid 02 | 30 | 51 | 4.638e48 | 5.617e23 | 5.218e48 |
| Easy | Project Euler 96, Grid 04 | 30 | 51 | 4.638e48 | 2.809e23 | 5.218e48 |
| Medium | Project Euler 96, Grid 03 | 28 | 53 | 3.757e50 | 1.376e25 | 4.227e50 |
| Medium | Grid 02 me 5 numra të hequr | 25 | 56 | 2.739e53 | 5.945e27 | 3.081e53 |
| Medium | Wikipedia me 6 numra të hequr | 24 | 57 | 2.465e54 | 2.774e28 | 2.773e54 |
| Hard | enigmë me 23 të dhëna | 23 | 58 | 2.219e55 | 1.248e29 | 2.496e55 |
| Hard | Arto Inkala (2012) | 21 | 60 | 1.797e57 | 6.992e30 | 2.022e57 |
| Hard | enigmë minimale (17 të dhëna) | 17 | 64 | 1.179e61 | 2.467e34 | 1.326e61 |

(`m_r` = numri i qelive bosh në rreshtin `r`.)

Krahasim: numri i **të gjitha** tabelave valide 9×9 është 6,670,903,752,021,072,936,960 ≈ 6.67 × 10^21 (Felgenhauer & Jarvis, 2005; e njëjta shifër jepet edhe në sudoku-space.com). Çdo enigmë e mirë ka **saktësisht një** zgjidhje. Kjo u verifikua për të 11 enigmat me `count_solutions()` (`--analyze`). Pra ka 1 zgjidhje ndër ~10^48–10^61 gjendje.

### 5.2 Pema e kërkimit dhe kompleksiteti i BFS

- **Faktori i degëzimit:** `b ≤ 9`. Pas prerjes nga backtracking, faktori efektiv është shumë më i vogël, ~1.1–2.
- **Thellësia e zgjidhjes:** `d = k`. Të gjitha zgjidhjet janë në thellësinë maksimale.
- **BFS pa prerje:** do të gjeneronte `b + b² + … + b^d = O(b^d)` nyje. **Koha O(b^d) dhe memoria O(b^d)**, sepse BFS ruan në frontier të gjithë nivelin aktual (AIMA, Fig. 3.13).
- **Complete:** po, sepse `b` dhe `d` janë të fundme. **Optimal:** po, për kosto uniforme. Këtu optimaliteti nuk sjell përfitim, sepse çdo zgjidhje ka të njëjtën thellësi.
- **Dobësia kryesore:** zgjidhja ndodhet në nivelin e **fundit**, prandaj BFS duhet të zgjerojë **të gjitha** gjendjet konsistente të niveleve `0..d−2` (dhe një pjesë të `d−1`) para se ta arrijë. Memoria rritet sipas gjerësisë maksimale të pemës (`max_frontier` në tabelën më poshtë).

## 6. Implementimi: BFS me Backtracking

Skedari: [`sudoku_bfs.py`](sudoku_bfs.py). Enigmat janë në [`puzzles/easy.txt`](puzzles/easy.txt), [`puzzles/medium.txt`](puzzles/medium.txt) dhe [`puzzles/hard.txt`](puzzles/hard.txt).

**Si kombinohet BFS me backtracking?** BFS e përshkon pemën nivel pas niveli me radhë **FIFO**. Backtracking-u realizohet si **kontroll i konsistencës para gjenerimit të fëmijës**: nëse vlera `v` shkel një constraint (rresht, kolonë ose kuti), dega braktiset menjëherë dhe nuk futet kurrë në radhë. Nyjet pa asnjë fëmijë të vlefshëm (`dead-ends`) thjesht nuk vazhdohen. Kështu algoritmi "kthehet mbrapa" nga çdo degë e pavlefshme, por vazhdon në rend breadth-first me degët e tjera.

```
BFS-SUDOKU(enigma):
    empties ← qelitë bosh në rend fiks (rresht pas rreshti)
    frontier ← FIFO-queue me (enigma, 0)
    while frontier jo bosh:
        (s, d) ← POP(frontier)                          ▷ nyja më e cekët
        c ← empties[d]
        for v in 1..9:
            if v ∈ {s[p] : p ∈ PEERS[c]}: pruned++; continue    ▷ BACKTRACK: dega pritet
            child ← s me s[c] = v
            if d + 1 = |empties|: return child          ▷ goal test në gjenerim (AIMA)
            PUSH(frontier, (child, d + 1))
        if asnjë fëmijë: dead_ends++
    return FAILURE
```

Programi ka edhe një **DFS me backtracking** (`--compare`) vetëm për krahasim me BFS.

### Përdorimi

```bash
python sudoku_bfs.py                      # zgjidh të gjitha nivelet: easy, medium, hard
python sudoku_bfs.py --level easy         # vetëm një nivel (easy | medium | hard)
python sudoku_bfs.py --puzzle "53..7....6..195....98....6.8...6...34..8.3..17...2...6.6....28....419..5....8..79"
python sudoku_bfs.py --compare            # tabela BFS vs DFS
python sudoku_bfs.py --landscape          # llogaritja e landscape
python sudoku_bfs.py --analyze            # uniciteti + niveli sipas counting/cross-hatching
```

## 7. Rezultatet

Të gjitha 11 enigmat u zgjidhën me BFS. Çdo zgjidhje ka `f(s) = 0` dhe respekton numrat e dhënë.

| Niveli | të dhëna | BFS nyje të gjeneruara | BFS degë të prera | BFS max frontier | BFS koha | DFS nyje | DFS koha |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy (sudoku-space) | 31 | 4,665 | 37,309 | 490 | 0.008 s | 2,320 | 0.003 s |
| Easy | 30 | 4,632 | 37,040 | 738 | 0.01 s | 4,209 | 0.01 s |
| Easy | 32 | 929 | 7,417 | 146 | 0.003 s | 201 | 0.001 s |
| Easy | 30 | 2,170 | 17,352 | 235 | 0.006 s | 295 | 0.001 s |
| Easy | 30 | 4,299 | 34,378 | 728 | 0.02 s | 1,683 | 0.007 s |
| Medium | 28 | 22,919 | 183,337 | 3,616 | 0.04 s | 19,023 | 0.03 s |
| Medium | 25 | 58,077 | 464,608 | 7,987 | 0.09 s | 9,652 | 0.02 s |
| Medium | 24 | 127,437 | 1,019,480 | 22,090 | 0.2 s | 98,187 | 0.14 s |
| Hard | 23 | 76,703 | 613,611 | 8,543 | 0.12 s | 10,008 | 0.02 s |
| Hard | 21 | 2,068,781 | 16,550,233 | 356,812 | 3–7 s | 49,559 | 0.07–0.13 s |
| Hard | 17 | 4,214,307 | 33,714,444 | 363,528 | 7–15 s | 3,252,581 | 4.6–10 s |

(Kohët ndryshojnë pak nga një ekzekutim në tjetrin. Numri i nyjeve është gjithmonë i njëjtë.)

Shembull: enigma e faqes **sudoku-space.com** (linku i detyrës). Faqja e zgjidh me *cross-hatching* dhe *counting* në 9 hapa. Zgjidhja që gjen BFS është **identike** me zgjidhjen e faqes në Step 9, dhe kjo u verifikua automatikisht.

```
. . . | 9 . . | 7 2 8      6 3 4 | 9 1 5 | 7 2 8
2 7 8 | . . 3 | . 1 .      2 7 8 | 6 4 3 | 5 1 9
. 9 . | . . . | 6 4 .      5 9 1 | 2 7 8 | 6 4 3
------+-------+------      ------+-------+------
. 5 . | . 6 . | 2 . .      4 5 7 | 3 6 9 | 2 8 1
. . 6 | . . . | 3 . .      9 8 6 | 4 2 1 | 3 5 7
. 1 . | . 5 . | . . .      3 1 2 | 8 5 7 | 4 9 6
------+-------+------      ------+-------+------
1 . . | 7 . 6 | . 3 4      1 2 5 | 7 8 6 | 9 3 4
. . . | 5 . 4 | . . .      8 6 3 | 5 9 4 | 1 7 2
7 . 9 | 1 . . | 8 . 5      7 4 9 | 1 3 2 | 8 6 5
```

Shembull i dytë: zgjidhja e enigmës Easy (Wikipedia).

```
5 3 . | . 7 . | . . .      5 3 4 | 6 7 8 | 9 1 2
6 . . | 1 9 5 | . . .      6 7 2 | 1 9 5 | 3 4 8
. 9 8 | . . . | . 6 .      1 9 8 | 3 4 2 | 5 6 7
------+-------+------      ------+-------+------
8 . . | . 6 . | . . 3      8 5 9 | 7 6 1 | 4 2 3
4 . . | 8 . 3 | . . 1      4 2 6 | 8 5 3 | 7 9 1
7 . . | . 2 . | . . 6      7 1 3 | 9 2 4 | 8 5 6
------+-------+------      ------+-------+------
. 6 . | . . . | 2 8 .      9 6 1 | 5 3 7 | 2 8 4
. . . | 4 1 9 | . . 5      2 8 7 | 4 1 9 | 6 3 5
. . . | . 8 . | . 7 9      3 4 5 | 2 8 6 | 1 7 9
```

### Analiza

1. **Niveli i vështirësisë korrelon me numrin e të dhënave:** më pak të dhëna do të thotë më shumë qeli bosh `k`, një pemë më e thellë dhe më shumë nyje. Nga Easy në Hard, numri i nyjeve rritet afërsisht **1,000 herë**.
2. **Vështirësia "njerëzore" ≠ vështirësia për kërkimin e painformuar.** Enigma Hard me 23 të dhëna nuk zgjidhet me teknikat logjike, por BFS e zgjidh me më pak nyje (76,703) se Medium me 24 të dhëna (127,437). Arsyeja: BFS/DFS nuk "arsyetojnë" si njeriu. Kostoja e tyre varet nga sa herët pritet pema me rendin fiks të qelive, rresht pas rreshti, jo nga teknikat që i duhen njeriut. Për enigmat ekstreme (Inkala, 17 të dhëna) të dyja matjet përputhen: ato janë njëkohësisht më të vështirat për njeriun dhe për BFS.
3. **Backtracking-u është vendimtar.** Për enigmën Hard (Inkala), pema e plotë ka ~2 × 10^57 nyje, ndërsa BFS me prerje gjeneron vetëm ~2 × 10^6. Pa prerje, BFS do të ishte i pamundur.
4. **BFS kundrejt DFS:** për Sudoku, DFS është zakonisht më i mirë, sepse zgjidhja është në nivelin më të thellë dhe DFS shkon drejt e atje. BFS duhet të përfundojë së pari pothuajse të gjitha nivelet e mëparshme. Memoria e BFS (deri në ~360,000 gjendje në frontier) është shumë më e madhe se ajo e DFS, që është O(d) = O(81). Kjo konfirmon analizën teorike: **BFS përshtatet kur zgjidhja është e cekët, DFS kur zgjidhja është thellë dhe pema e fundme.**
5. Programi ka kufi memorieje (`--max-frontier`, default 6 milion gjendje), që BFS të mos e konsumojë gjithë RAM-in për enigma ekstreme.

## 8. Zgjerim: variantet e Sudoku-s nga sudoku-space.com

Faqja e detyrës ofron edhe variante të Sudoku-s. Në modelin tonë një variant ndryshon **vetëm bashkësinë e constraints** (njësitë *AllDifferent*), ndërsa variablat, domain-et, BFS dhe objective function mbeten të njëjta. Prandaj programi i mbështet me opsionin `--variant`:

| Varianti | Constraints shtesë | Njësi | Peers për qeli |
|---|---|---:|---:|
| `classic` | – | 27 | 20 |
| `x` (X-Sudoku) | 2 diagonalet kryesore: `AllDiff` | 29 | 20–26 |
| `hyper` (Hyper Sudoku) | 4 rajone shtesë 3×3 (rreshtat 2–4 / 6–8 × kolonat 2–4 / 6–8) | 31 | 20–26 |

Enigmat janë transkriptuar nga faqja ([`puzzles/variant_x.txt`](puzzles/variant_x.txt), [`puzzles/variant_hyper.txt`](puzzles/variant_hyper.txt)). Që të dyja kanë **zgjidhje unike** sipas rregullave të variantit. Kjo konfirmon edhe saktësinë e transkriptimit.

| Varianti | të dhëna | BFS nyje | BFS max frontier | Koha | f(s) |
|---|---:|---:|---:|---:|---:|
| X-Sudoku | 22 | 55,105 | 5,626 | 0.09 s | 0 |
| Hyper Sudoku | 23 | 6,897 | 1,682 | 0.01 s | 0 |

```bash
python sudoku_bfs.py --variant x
python sudoku_bfs.py --variant hyper
python sudoku_bfs.py --variant x --analyze
```

Constraints shtesë **zvogëlojnë** pemën e kërkimit, sepse më shumë degë priten herët. Hyper Sudoku, edhe pse ka vetëm 23 të dhëna, kërkoi vetëm 6,897 nyje. Variantet *Even/Odd*, *Stairstep* (rajone të parregullta), *Samurai* (5 tabela të mbivendosura) dhe *16×16* nuk janë përfshirë. Megjithatë, të njëjtin model mund t'i mbulojë duke ndryshuar domain-et ose njësitë.

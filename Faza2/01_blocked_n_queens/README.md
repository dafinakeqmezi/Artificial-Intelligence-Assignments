# Detyra 1: Blocked N-Queens me A\*

**Literatura:** AIMA, kap. 3.5 (A\* search, admissibility, consistency), kap. 3.6 (heuristic functions, relaxed problems, dominance) dhe kap. 4.1 (complete-state formulation); Musliu, *Informed Search*; Pohl (1970) për Weighted A\*; përshkrimi i problemit: [ASP Competition 2009, Blocked N-Queens](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml) (Namasivayam & Truszczyński).

## 1. Përshkrimi i problemit

Në një tabelë `N × N` disa fusha janë **të bllokuara**. Duhen vendosur `N` mbretëresha në fusha të pabllokuara ashtu që asnjë çift të mos sulmohet: asnjë rresht, kolonë ose diagonale nuk ka dy mbretëresha.

Formati i hyrjes dhe i daljes është ai i garës (fakte ASP, indekset nga 1):

```
num(1). num(2). num(3). num(4).            % madhësia N = 4
block(1,1). block(2,2). block(4,3).        % fushat e bllokuara (rreshti, kolona)
```

```
queen(1,3). queen(2,1). queen(3,4). queen(4,2).     % dalja: një mbretëreshë për çdo rresht
```

```
# . Q .        # = fushë e bllokuar
Q # . .        Q = mbretëreshë
. . . Q
. Q # .
```

Ky është shembulli i faqes zyrtare. Programi gjen të njëjtën zgjidhje, e cila është edhe e vetmja (numërim i plotë, [`rezultatet_0_demo.txt`](rezultatet_0_demo.txt)).

## 2. Modelimi i problemit

A\* kërkon një **kosto shtegu**: ai gjen shtegun më të lirë, jo vetëm një zgjidhje. Në formulimin e zakonshëm (vendos një mbretëreshë për rresht, kosto 1 për hap) të gjitha zgjidhjet janë në thellësinë `N`, pra çdo shteg kushton `N` dhe A\* nuk ka çfarë të optimizojë. Prandaj përdoren dy formulime ku kostoja ka kuptim.

### 2.1 F1: formulimi me gjendje të plota (kryesori)

| Komponenti | Përkufizimi |
|---|---|
| **Gjendja** | `q = (q_1, …, q_N)`, `q_r` = kolona e mbretëreshës së rreshtit `r`. Çdo rresht ka saktësisht një mbretëreshë. |
| **Gjendja fillestare** | Një konfigurim i dhënë `s0` (p.sh. të gjitha në kolonën 1, ose zgjidhja eksplicite e N-Queens pa bllokime). |
| **Veprimet** | Lëviz një mbretëreshë brenda rreshtit të saj në një fushë **të pabllokuar**. Deri në `N(N−1)` veprime. |
| **Modeli i tranzicionit** | `Result(q, (r, c)) = q` me `q_r = c`. |
| **Goal test** | `f(q) = 0`: asnjë çift sulmues dhe asnjë mbretëreshë në fushë të bllokuar. |
| **Kostoja e shtegut** | 1 për çdo lëvizje. A\* kthen **numrin minimal të lëvizjeve** nga `s0` deri te një zgjidhje. |

**Lema 1.** `h*(s) = min_S d_H(s, S)`, ku `S` kalon nëpër të gjitha zgjidhjet dhe `d_H` është numri i rreshtave ku `s` dhe `S` dallojnë. *Arsyetimi:* çdo lëvizje ndryshon një rresht, pra duhen të paktën `d_H` lëvizje. Anasjelltas, çdo mbretëreshë e gabuar mund të çohet drejt e në fushën e saj te `S`, sepse ajo fushë është e pabllokuar. Pra A\* në F1 gjen **zgjidhjen më të afërt** me konfigurimin fillestar.

### 2.2 F2: formulimi konstruktiv me kosto shkeljesh

| Komponenti | Përkufizimi |
|---|---|
| **Gjendja** | Vendosje e pjesshme pa sulme (disa rreshta kanë mbretëreshë). |
| **Gjendja fillestare** | Tabela bosh. |
| **Veprimet** | Zgjidhet rreshti ose kolona me më së paku fusha të lira të pasulmuara (MRV) dhe vendoset një mbretëreshë në një fushë të pasulmuar të tij. |
| **Kostoja e veprimit** | 0 nëse fusha është e lirë, **1 nëse është e bllokuar**. |
| **Goal test** | Të `N` mbretëreshat janë vendosur. |
| **Kostoja e shtegut** | Numri i fushave të bllokuara të përdorura. Kosto `0` ⇔ instanca është e zgjidhshme. Kosto `> 0` ⇔ instanca është e pazgjidhshme dhe A\* jep "zgjidhjen më pak të keqe". |

F2 nuk kërkon konfigurim fillestar dhe vërteton edhe pazgjidhshmërinë. Për instanca të zgjidhshme të gjitha nyjet e zgjeruara kanë `f = 0`, prandaj A\* sillet si DFS i renditur dhe heuristika shërben vetëm për prerje.

### 2.3 Si CSP

- **Variablat:** `q_r`, `r ∈ {1..N}`. **Domain:** `D(q_r) = {c : (r, c) ∉ B}`.
- **Hard constraints:** `q_r ≠ q_s` (kolonat), `q_r − r ≠ q_s − s` dhe `q_r + r ≠ q_s + s` (diagonalet), për çdo `r < s`. Gjithsej `3·C(N, 2)` constraints binare.
- **Soft constraints:** nuk ka në problemin origjinal. Te F2, "mos përdor fushë të bllokuar" trajtohet si soft constraint me peshë 1.

## 3. Reprezentimi

Gjendja e F1 është një `tuple` me `N` numra. Për çdo gjendje ndërtohet **grafi i konflikteve** `G_s`: kulmet janë mbretëreshat, brinjët janë çiftet sulmuese. Mbretëreshat në të njëjtën vijë (kolonë, diagonale, antidiagonale) formojnë një klikë. `B_s` është bashkësia e mbretëreshave në fusha të bllokuara.

Te F2 gjendja mbahet me bitmask për rreshta, kolona dhe diagonale, kështu që fushat e pasulmuara të një rreshti gjenden me disa operacione bit.

## 4. Objective function

```
f(s) = P(s) + b(s)
P(s) = numri i çifteve sulmuese = |E(G_s)|
b(s) = numri i mbretëreshave në fusha të bllokuara = |B_s|
```

`f(s) ≥ 0` dhe `f(s) = 0` ⇔ `s` është zgjidhje. Funksioni `objective()` verifikon çdo zgjidhje të gjetur.

## 5. Heuristikat (kërkesa 2)

Janë përcaktuar pesë heuristika për F1. Tri të parat janë kërkesa 2, dy të fundit janë propozimi i kërkesës 3.

| | Heuristika | Përkufizimi | Kostoja | Admissible |
|---|---|---|---|---|
| **h1** | çiftet sulmuese | `h1(s) = P(s) + b(s) = f(s)` | O(N) | **Jo** |
| **h2** | mbretëreshat problematike | numri i mbretëreshave që janë në konflikt ose në fushë të bllokuar | O(N) | **Jo** |
| **h3** | teprica maksimale në një vijë | `max( max_ℓ (m_ℓ − 1), b(s) )`, `m_ℓ` = mbretëresha në vijën `ℓ` | O(N) | Po |
| **h4** | vertex cover | `b(s) + τ(G_s − B_s)`, `τ` = minimum vertex cover | eksponenciale në rastin më të keq, e vogël në praktikë | **Po** (propozimi) |
| **h5** | matching | `b(s) + |M|`, `M` = matching maksimal greedy në `G_s − B_s` | O(\|E\|) | Po |

**Pse h1 dhe h2 nuk janë admissible.** Te shembulli zyrtar me `s0 = (1,1,1,1)`: `h1 = 7` dhe `h2 = 4`, kurse `h* = 3`. Një lëvizje e vetme mund të zgjidhë shumë çifte njëherësh (h1 i numëron të gjitha), dhe për një çift sulmues mjafton të lëvizë njëra mbretëreshë (h2 i numëron të dyja).

**Pse h3 është admissible.** Te zgjidhja më e afërt `S*`, mbretëreshat e palëvizura nuk sulmohen, pra në çdo vijë mbetet më së shumti një e palëvizur. Nga `m` mbretëresha të një vije lëvizin të paktën `m − 1`. Gjithashtu çdo mbretëreshë e bllokuar duhet të lëvizë.

## 6. Heuristika admissible e propozuar (kërkesa 3)

### 6.1 Çfarë treguan rezultatet e kërkesës 2

Nga eksperimentet e seksionit 9:

1. **h1 dhe h2 e mbivlerësojnë koston** në 82% dhe 99% të instancave dhe humbin optimalitetin në 14% të tyre (Eksperimenti 1). Në 46,656 gjendjet e një tabele 6×6 ato mbivlerësojnë në 68% dhe 50% të gjendjeve.
2. **h3 nuk mbivlerëson asnjëherë, por është e dobët:** mesatarisht 37% e `h*`. Zgjeron 11 herë më shumë nyje se h1 dhe zgjidh vetëm 19 nga 48 instancat e mëdha.
3. Në Eksperimentin 1 kostoja e vërtetë bie **ndërmjet h3 dhe h2**: `h3(s0)` nuk e kalon asnjëherë, `h2(s0)` e kalon në 89 nga 90 instanca. h2 numëron *të gjitha* mbretëreshat në konflikt, kurse është e domosdoshme të lëvizë vetëm *një nënbashkësi* e tyre që prek çdo konflikt.

Përfundimi: duhet numëruar bashkësia **më e vogël** e mbretëreshave që mbulon çdo çift sulmues. Ky është minimum vertex cover i grafit të konflikteve.

### 6.2 Përkufizimi

```
h4(s) = b(s) + τ( G_s − B_s )
```

Mbretëreshat e bllokuara lëvizin gjithsesi. Për konfliktet ndërmjet të tjerave merret mbulesa minimale.

### 6.3 Vërtetimi i admissibility

Le të jetë `S*` zgjidhja më e afërt dhe `D` bashkësia e rreshtave ku `s` dallon nga `S*`. Sipas Lemës 1, `|D| = h*(s)`.

- `B_s ⊆ D`, sepse `S*` nuk ka mbretëresha në fusha të bllokuara.
- Për çdo çift sulmues `{a, b}` të `s`: `a ∈ D` ose `b ∈ D`. Përndryshe të dyja do të mbeteshin në vend dhe `S*` do të kishte një çift sulmues.

Pra `D \ B_s` është vertex cover i `G_s − B_s`, dhe `h*(s) = |D| ≥ b(s) + τ(G_s − B_s) = h4(s)`. ∎

### 6.4 Konsistenca

Për një lëvizje `s → s'` të mbretëreshës `r`: një mbulesë optimale e `s'` së bashku me `r` është mbulesë e vlefshme për `s`, sepse të gjitha mbretëreshat e tjera kanë të njëjtat pozicione. Pra `h4(s) ≤ 1 + h4(s')`. Meqë `h4(goal) = 0`, h4 është **konsistente** dhe A\* nuk ka nevojë të ri-hapë nyje.

### 6.5 Dominanca

```
h3(s) ≤ h4(s) ≤ h*(s)      dhe      h5(s) ≤ h4(s) ≤ min(h1(s), h2(s))
```

Një vijë me `m` mbretëresha është klikë, dhe mbulesa e një klike ka `m − 1` kulme, prej nga `h3 ≤ h4`. h4 dominon çdo heuristikë tjetër admissible të përcaktuar këtu, pra A\* me h4 nuk zgjeron më shumë nyje se me to (AIMA, kap. 3.6.1).

### 6.6 Llogaritja

Vertex cover është NP-hard, por grafi i konflikteve ka më së shumti `N` kulme dhe zakonisht vetëm disa brinjë. Përdoret *branch & reduce* (`τ(G) = min(1 + τ(G − v), deg(v) + τ(G − N(v)))`, me reduktimin e kulmeve me shkallë 1) dhe një cache sipas bashkësisë së brinjëve. **h5** është varianti i lirë: një matching maksimal `M` jep `|M| ≤ τ ≤ 2|M|`, pra mbetet admissible me kosto lineare.

### 6.7 Heuristika e F2

`h_F2(n) = (rreshta të pavendosur) − ν_free`, ku `ν_free` është matching-u maksimal rresht–kolonë vetëm me fusha të lira të pasulmuara. Kjo është kostoja optimale e **problemit të relaksuar** pa constraints të diagonaleve (problem assignment-i), prandaj është admissible dhe konsistente (AIMA, kap. 3.6.2). Nëse nuk ekziston matching i përsosur as me fushat e bllokuara, nyja është dead end (`h = ∞`).

## 7. Landscape

| N | Gjendje të F1: `N^N` | Degëzimi i F1: `≤ N(N−1)` | Gjethe të F2: `≤ N!` | Zgjidhje të N-Queens pa bllokime |
|---:|---:|---:|---:|---:|
| 4 | 256 | 12 | 24 | 2 |
| 6 | 46,656 | 30 | 720 | 4 |
| 8 | 16,777,216 | 56 | 40,320 | 92 |
| 10 | 1.0e10 | 90 | 3,628,800 | 724 |
| 12 | 8.9e12 | 132 | 4.8e8 | 14,200 |
| 20 | 1.0e26 | 380 | 2.4e18 | 3.9e10 |

**A\* në F1:** koha dhe memoria janë `O(b^d)` në rastin më të keq, me `b ≈ N(N−1)` dhe `d = h*(s0)`. Numri real i nyjeve varet nga gabimi i heuristikës: me h4 në Eksperimentin 1 zgjerohen mesatarisht 3 nyje, kundrejt 1,330 të UCS.

## 8. Implementimi

Skedari: [`blocked_queens_astar.py`](blocked_queens_astar.py).

```
A*(s0, h, W = 1):
    OPEN ← {s0},  g(s0) ← 0
    loop:
        n ← nyja në OPEN me f(n) = g(n) + W·h(n) minimale        ▷ barazimet: h më e vogël
        if GoalTest(n): return shtegu deri te n
        CLOSED ← CLOSED ∪ {n}
        for çdo pasardhës n' i n:
            if g(n) + c(n, n') < g(n'):
                g(n') ← g(n) + c(n, n');  prind(n') ← n
                hiq n' nga CLOSED nëse është aty                 ▷ ri-hapje, vetëm për h jo-konsistente
                shto n' në OPEN
```

- **Graph search me ri-hapje**, që rezultati të jetë korrekt edhe për h1 dhe h2 (jo-konsistente).
- `W = 1` është A\* klasik. `W > 1` është **Weighted A\***: për `h` admissible kostoja e kthyer është `≤ W ·` optimumi.
- Te F2 përdoret *partial expansion*: fëmijët me kosto 1 gjenerohen vetëm kur kufiri i kërkimit arrin `f = g + 1`.

Komandat kryesore:

```bash
python blocked_queens_astar.py demo                                        # shembulli zyrtar 4x4
python blocked_queens_astar.py solve instances/example_4x4.lp --board      # F2: instancë në formatin ASP
python blocked_queens_astar.py solve instances/gen_n12_k3.lp --mode repair --heuristic cover
python blocked_queens_astar.py random --n 12 --blocked 12 --moves 3 --seed 1
python blocked_queens_astar.py experiment all                              # të gjitha eksperimentet
```

Dosja [`instances/`](instances/) përmban shembullin e faqes së detyrës (`example_4x4.lp`) dhe një instancë të gjeneruar me konfigurim fillestar (`gen_n12_k3.lp`).

## 9. Rezultatet

Të gjitha daljet janë ruajtur në skedarët `rezultatet_*.txt`.

### 9.1 Verifikim shterues i admissibility dhe konsistencës

Për tabela të vogla llogaritet `h*` për **të gjitha** `N^N` gjendjet (BFS mbrapsht nga zgjidhjet) dhe krahasohet me çdo heuristikë ([`rezultatet_7_verifikimi.txt`](rezultatet_7_verifikimi.txt)).

| Instanca | Gjendje | `h*` mes. | h1 > h\* | h2 > h\* | h3 mes. | h4 mes. | h5 mes. | Shkelje të h3, h4, h5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| zyrtare 4×4 | 256 | 3.00 | 64.8% | 59.8% | 1.50 | 1.99 | 1.84 | 0 |
| N = 5, 4 bllokime | 3,125 | 3.01 | 86.3% | 90.8% | 1.64 | 2.46 | 2.24 | 0 |
| N = 5, 6 bllokime | 3,125 | 3.52 | 81.6% | 76.8% | 1.80 | 2.60 | 2.45 | 0 |
| N = 6, 6 bllokime | 46,656 | 5.00 | 67.5% | 49.8% | 1.84 | 3.03 | 2.72 | 0 |
| N = 6, 9 bllokime | 46,656 | 5.00 | 76.7% | 51.3% | 2.03 | 3.18 | 2.97 | 0 |

h3, h4 dhe h5 nuk e kalojnë `h*` në asnjë gjendje dhe nuk kanë asnjë shkelje konsistence. h1 dhe h2 kanë deri në 263,160 çifte jo-konsistente. A\* me h3, h4, h5 ktheu saktësisht `h*(s0)` në 75 fillime të rastësishme.

### 9.2 Eksperimenti 1: optimaliteti (N = 6–8, 90 instanca, UCS si referencë)

| Heuristika | Zgjidhje optimale | Tepricë max | `h(s0) > h*(s0)` | Nyje mes. | Nyje max |
|---|---:|---:|---:|---:|---:|
| h0 = 0 (UCS) | 90/90 | 0 | 0/90 | 1,330 | 12,291 |
| h1 çiftet | 77/90 | 3 | 74/90 | 3 | 30 |
| h2 mbretëreshat | 77/90 | 2 | 89/90 | 3 | 23 |
| h3 max-vijë | 90/90 | 0 | 0/90 | 34 | 328 |
| **h4 vertex-cover** | **90/90** | 0 | 0/90 | **3** | 36 |
| h5 matching | 90/90 | 0 | 0/90 | 5 | 55 |

h4 është po aq e shpejtë sa heuristikat jo-admissible dhe e ruan optimalitetin. Ndaj UCS zgjeron rreth 440 herë më pak nyje.

### 9.3 Eksperimenti 2: shkallëzimi (N = 10–30, 48 instanca, limit 10 s)

| Heuristika | Të zgjidhura | Optimale ndër të zgjidhurat |
|---|---:|---:|
| h1 çiftet | 48/48 | 31/48 |
| h2 mbretëreshat | 48/48 | 32/48 |
| h3 max-vijë | 19/48 | 19/19 |
| **h4 vertex-cover** | **48/48** | **48/48** |
| h5 matching | 47/48 | 47/47 |

Shembull (N = 15, k = 5): h1 kthen mesatarisht 7.67 lëvizje dhe h2 6.33, kurse optimumi është 5.00. h3 nuk e zgjidh asnjë brenda limitit.

### 9.4 Eksperimenti 3: të gjitha mbretëreshat në kolonën 1

| N | h1: kosto / nyje | h2: kosto / nyje | h3: kosto / nyje | **h4: kosto / nyje** | h5: kosto / nyje |
|---:|---:|---:|---:|---:|---:|
| 6 | 7 / 36 | 5 / 11 | 5 / 261 | **5 / 5** | 5 / 376 |
| 8 | 8 / 13 | 7 / 72 | 7 / 45,424 | **7 / 11** | 7 / 33,943 |
| 9 | 9 / 10 | 8 / 50 | limit | **8 / 353** | limit |
| 10 | 11 / 64 | 9 / 187 | limit | **9 / 174** | limit |

Grafi i konflikteve në `s0` është klika `K_N`, prandaj `h4(s0) = N − 1 = h*(s0)`: heuristika është ekzakte në fillim. h1 kthen zgjidhje jo-optimale për çdo `N`.

### 9.5 Eksperimenti 4: instancë pa konfigurim fillestar

Fillimi është zgjidhja eksplicite e N-Queens pa bllokime, me 10% të fushave të bllokuara rastësisht ([`rezultatet_4_formula.txt`](rezultatet_4_formula.txt)).

- Kur asnjë mbretëreshë nuk bie në fushë të bllokuar (5 nga 12 raste), `s0` është tashmë zgjidhje.
- Kur bllokohen 1–4 mbretëresha, duhen 4–8 lëvizje (optimumi i vërtetuar është 4–6 për N ≤ 12), sepse zhvendosja e një mbretëreshe krijon konflikte të reja. Këtu `h4(s0)` është larg `h*`: A\* me h4 zgjeron deri në 4,278 nyje për N = 12 dhe arrin limitin 20 s në 4 nga 4 rastet jo-triviale me N ≥ 16.
- **Weighted A\* me `W = 2`** i zgjidh të 12 rastet, me rreth 4 deri në 10 herë më pak nyje dhe me të njëjtën kosto si A\* optimal në të tri rastet ku ky i fundit përfundoi.

### 9.6 Eksperimenti 5: Weighted A\* me h4

Në instancat e Eksperimentit 2 (fillim afër zgjidhjes) inflacioni nuk ndihmon: `W = 3` e rrit koston mesatare nga 5.00 në 6.33 (N = 20, k = 5) pa ulur qëndrueshëm numrin e nyjeve. Arsyeja është se aty h4 është pothuajse ekzakte. Weighted A\* ia vlen vetëm kur heuristika admissible është larg `h*`, si në Eksperimentin 4.

### 9.7 Eksperimenti 6: F2 në instanca të dendura në stilin e garës

Çdo fushë bllokohet me probabilitet `p ∈ {0.4, 0.5, 0.6, 0.7}`, N = 8–16, 60 instanca. Statusi krahasohet me OR-Tools CP-SAT.

- **Pajtim 60/60** me referencën: 30 të zgjidhshme (kosto 0) dhe 30 të pazgjidhshme (kosto 1–3).
- Më e vështira kërkoi 722 nyje dhe 0.12 s.
- Kostoja minimale u verifikua edhe me numërim të plotë në 60 instanca të tjera (N = 5–8) për tri heuristikat e F2.

## 10. Përfundim

- **Kërkesa 1:** A\* u aplikua në dy formulime. F1 gjen zgjidhjen më të afërt me një konfigurim fillestar. F2 zgjidh instancën nga tabela bosh dhe vërteton pazgjidhshmërinë: pajtim 60/60 me një zgjidhës referues në instanca të dendura deri në `N = 16`.
- **Kërkesa 2:** tri heuristikat natyrale sillen ndryshe. h1 dhe h2 janë të shpejta por jo-admissible dhe kthejnë zgjidhje jo-optimale në 14–35% të rasteve. h3 është admissible por shumë e dobët.
- **Kërkesa 3:** heuristika e propozuar **h4 = b(s) + τ(G_s − B_s)** është admissible dhe konsistente (e vërtetuar dhe e verifikuar në të gjitha gjendjet e tabelave të vogla), dominon h3 dhe h5, dhe në eksperimente ishte optimale në 138 nga 138 instanca me numër nyjesh të krahasueshëm me heuristikat jo-admissible.
- **Kufizimi:** kur fillimi është larg çdo zgjidhjeje, `h4` mbetet shumë nën `h*` dhe A\* optimal nuk shkallëzohet. Aty ndihmon Weighted A\*, me çmimin e garancisë së optimalitetit.

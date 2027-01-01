# 1.5.4 Beta – gyorsabb felismerés és rövid REEL

- Három megbízható, egyező geometriájú kép továbbra is szükséges. Egyetlen rövid, önálló REEL-jellel alátámasztott kiesés (legfeljebb 0,24 mp) nem törli a jelöltet; nincs elavult bemenet, a SHAKE/eszköztár és a hosszabb kiesés törli.
- A megerősítés előtti mérhető haladást és geometriát megőrzi a gyors fogásokhoz, de nem képez belőlük visszamenőleges vezérlési mintát. Az eredményhez továbbra is friss vizuális bizonyíték és végállapot szükséges; 86% nem siker.
- Független felirat mellett, megerősített markerrel és szigorú geometriával 16–225 px széles kontrollcsíkot teszteltünk mesterséges képeken. Nincs igazolás minden élő bot mechanikájára.
- Régióalapú fényességvizsgálat, gyorsítótárazott progress-sáv, vektorizált marker- és eszköztárkeresés. 199 korábbi REEL-képen a fő detektor medián 31,65 → 1,78 ms, azonos kimenettel. Nem teljes játékkésés-mérés.
- 190 alkalmazás-, 64 integrációs és 12 hosztolási teszt helyben sikeres. A két korábbi videó 433 képén egyező besorolás, fázis, marker és fogásösszesítés. [Mérés és korlátok](docs/FAST_REEL_VALIDATION.md). Windows/macOS build folyamatban a közzétételkor; élő játék és különleges botképességek továbbra is ellenőrizetlenek.

# 1.5.3 Beta – speciális botok alapkövetése

- REEL indulás üres haladáscsík mellett: független felirat, valódi geometria, vékony jelölő és látható üres progresscsík szükséges. A hiányzó haladást továbbra sem használja eredményként.
- Színes csík szélén lévő marker felismerése. Az eltakaródó feliratot legfeljebb 0,8 mp-ig friss, szigorú csík- és progressgeometriával áthidalja, az átmeneti detektor saját maga nem hosszabbíthatja ezt az időt.
- Vektorizált geometriai keresés: 45 helyi szintetikus mintán a medián 88,68 → 25,67 ms. A teljes élő pipeline és a fogási arány nem mért.
- Névtelen, kézi JSON-diagnosztika az utolsó 90 mp számszerű képfelismeréséből. Nincs felvétel, ablakadat vagy automatikus feltöltés.
- 169 alkalmazás-, 64 integrációs és 12 hosztolási teszt sikeres helyben. A két korábbi videó 433 képkockáján a besorolás, a jelölők és a 3 igazolt siker változatlanok. A Black Fairy Soul Judgement képi mintája és élő vezérlése még nincs igazolva; a speciális művelet kézi. [Mérési jegyzőkönyv](docs/SPECIAL_REEL_VALIDATION.md).

# 1.5.2 Beta – pontosabb horgászat

- REEL: a fehér csík szélére kerülő haljelölő felismerése; a független REEL-jelzés mellett színes csík követése átmenetileg hiányzó haladáscsík esetén is. A hiányzó haladást nem találja ki.
- Időbélyeg-alapú, szűrt sebességbecslés, csíkszélességhez igazított fékezés és kisebb holtsáv a gyorsabb, keskeny botokhoz. Képkieséskor megszűnik a régi sebesség és a lenyomás; a friss képen újra követ.
- A program automatikus REEL módban a rövid képkieséskor elengedi a bemenetet, és csak azonos, fókuszban lévő ablak friss képével folytat. A 6 másodperces vészőrség megtartva, hosszú érvényes lenyomás 4,8 mp-nél röviden megszakad. F9, fókuszvesztés, tartós képkiesés és álló kép továbbra is leállít.
- A két korábbi, 6 képkocka/mp-en elemzett felvételen 197/199 helyett 199/199 REEL-észlelésben volt jelölő; a két széli hibát szemrevételezéssel is ellenőriztük. 3 megerősített siker mindkét változattal. 960 mesterséges vezérlési szcenárió alapján javult a csíkon belüli követési idő (nem valós fogási arány).
- 216 alkalmazás-/integrációs és 12 hosztolási teszt helyben sikeres. A Windows és macOS kiadási build a GitHub Actions feladata. Az élő játék és az összes bot különleges mechanikája még nincs igazolva. [Ellenőrzési jegyzőkönyv](docs/REEL_VALIDATION.md).

# 1.5.1 Beta

- Külön engedélyezhető automatikus programfrissítés, letöltés, szünetben történő telepítés és újraindítás.
- A frissítő csak a szabványos, írható Windows vagy macOS telepítésre használható. A GitHub-kiadási SHA-256 és méret ismételt ellenőrzése szükséges; macOS-en az ellenőrzött alkalmazás-ZIP-et használja.
- A horgászat, megfigyelés, prompt, modelltanítás és függőben lévő közösségi feladat nem szakad meg. Legalább 15 mp szünet szükséges az átadáshoz.
- A tanulás és a profilok lemezre mentése; külön mentés az UpdateBackups könyvtárban. Meghibásodáskor visszaállítási kísérlet, egy kiadás automatikus újrapróbálkozásának megakadályozása.
- A v1.5.1-et még egyszer kézzel kell telepíteni. Nincs kiadói aláírás; a teljes élő frissítési folyamat végfelhasználói gépen még nem igazolt.

# 1.5.0 Beta

- Négy áttekinthető fül: Horgászat, AI, Prompt, Beállítások.
- A botválasztó, START, STOP és Tanulj tőlem az első oldalon; az egyedi botprofil indítás előtt automatikusan betöltődik.
- A részletes AI-műveletek és az egyéb eszközök a haladó nézetben maradtak elérhetők.
- Magyar feliratos oktatóvideó az alkalmazás valódi bemutató módjáról, játékvezérlés nélkül.
- Az automatika és a közösségi adatmegosztás továbbra is külön engedélyt igényel.

# 1.4.0 Beta

- Színfüggetlen geometriai REEL-jelölt felismerése többféle vezérlőcsíkhoz. Új színes csíkhoz a független horgászati felirat, a jelölő és a haladássáv szükséges; a korábbi megerősítési szabályok maradnak.
- 222 dokumentált botnév, 183 statisztikás tétel (Fisch Wiki lista és Black Fairy adatlap, 2027-01-01). A frissítés csak tényadatokat tölt le, nem játékutasításokat. Szünetben válassz botprofilt; egyedi nevet továbbra is beírhatsz.
- A Black Fairy Rod szerepel a közös botlistában. A Soul Judgement és a többi különleges művelet képi felismerése nem igazolt, automatikus aktiválást nem ígérünk.
- GitHub-frissítéskeresés induláskor és hatóránként, platformnak megfelelő telepítő kézi letöltése SHA-256 és méret ellenőrzéssel. A telepítés kézzel történik, korábbi mentéseket nem törlünk.
- A wiki-katalógus napi, kikapcsolható frissítése. Hálózati vagy adathibánál a helyi katalógus megmarad.
- A közösségi helyi szerver az új botlistát kezeli. Központi, folyamatosan elérhető HTTPS-szolgáltatás még nincs telepítve.

# 1.3.1 Beta

- Windows x64, Apple Silicon és Intel macOS összeállítás egyetlen GitHub-folyamatban.
- Az Intel DMG átmeneti lemezkép-hibájára újrapróbálkozás, minden Mac kiadáshoz ellenőrzött alkalmazás-ZIP.
- Az új verziók ellenőrzött csomagjai és SHA-256 fájlja GitHub Release-ben is elérhetővé válnak, korábbi verzió felülírása nélkül.
- A közösségi adatküldés memóriabeli várakozási sort és korlátozott újrapróbálkozást használ. Az adatmegosztás továbbra is csak külön engedéllyel indul.
- A Mac élő játékvezérlése még nincs igazolva, és a Mac csomag nincs Developer ID-val aláírva vagy notarizálva.

# 1.2.0 Beta az 1.1.0 változathoz képest

- A gyorsbillentyűk és a képfelvétel külön szálat kaptak. A STOP felengedés után ment. A kurzor és a felismerés ugyanazon kliensablak koordinátáit használja.
- A WAIT önmagában nem elég. Dobáshoz három eszköztáras kép kell 0,65 másodpercen belül, legalább 0,2 másodpercnyi időközzel az első és utolsó között. A tartós lenyomás korlátja 6 mp, a változatlan REEL-é 12 mp. A kezelőfelület 350 ms felett elutasítja a képet.
- Az eredményjelzést kétszer kell látni legfeljebb 2,5 mp különbséggel. A második jel legfeljebb 3 mp, az első és a végső haladás legfeljebb 4 mp régi lehet. A REEL legalább 1,8 mp-re tűnjön el, az eszköztár legalább két képen, legalább 0,45 mp különbséggel látszódjon. A sikerhez legalább 95% csúcs, 94% utolsó és 82% előző érték kell. Ezért a 86%-os üzenet nem elég.
- A profil eseményazonosítóval párosítja a zárómintát. Javításkor érvényteleníti a régi rásegítést. Az automatikus visszalépéshez legalább négy megerősített rásegítéses és három alapmérés szükséges ugyanazon profilban, legfeljebb 25% rásegítéses eredménnyel és legalább 35 százalékpontos lemaradással. A halak nehézsége nincs külön egyeztetve.
- A tárolt csoportok közül az első a teszt, a második a validáció, a többi a tanítás. Legalább 12–12 félretett és 32 valós tanítóminta kell. A rásegítéshez legalább 160 valós minta, állapotonként 24 és elfogadott modell szükséges. A végső teszt pontszáma tájékoztató. A gördülő tároló ürülésével a csoportok változhatnak.
- Szigorúbb magyar értelmezés, közös helyi kliens, tervjóváhagyás, görgetés, profilkezelés, diagnosztika és videós CSV került a kiadásba. A CPU-telepítő új buildfolyamata nem futtat pipet a célgépen.

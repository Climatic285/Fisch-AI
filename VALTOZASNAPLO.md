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

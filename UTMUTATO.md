# Fisch AI 1.5.3 Beta • Gyors útmutató

A Windows x64 telepítő és a chiphez illő Mac alkalmazás a [kiadások](https://github.com/Climatic285/Fisch-AI/releases) oldalán található. A helyi összeállításról a [Windows útmutató](BUILD.md) és a [Mac útmutató](MAC.md) szól. A korábbi példányt ne futtasd párhuzamosan. A mentések első megnyitása előtt zárt alkalmazás mellett másold külön helyre a teljes adatkönyvtárat: Windows: `%LOCALAPPDATA%\FischAI`; Mac: `~/Library/Application Support/FischAI`. A régi verzió nem feltétlenül érti az új NPZ-formátumot.

## Négy fő fül

- **Horgászat:** válaszd ki a botot, START, STOP, Tanulj tőlem.
- **AI:** kézi megfigyelés, modellállapot, fogási eredmények és haladó tanítás.
- **Prompt:** utasítás, előnézet, jóváhagyás, indítás.
- **Beállítások:** háttér, frissítések, haladó játékvezérlés, további eszközök.

## Első próba

1. A Horgászat és Prompt füleken hagyd kikapcsolva az automatikus horgászatot és a billentyűvezérlést. A Beállítások → Haladó beállítások alatt válaszd ki az ablakot. A felismerő a kliens közepén lévő 16:9-es területet látja, ezért más képaránynál levághatja a széleket.
2. A Beállítások → Haladó beállítások → Felismerési próba gombbal indíts próbát. Az öt másodperces visszaszámlálás alatt válts a játékra. Horgássz kézzel. A próba kijelzi a felismerést, nem állítja át a játékot. A REEL melletti kérdőjel mérhetetlen haladást jelent.
3. F9 után nézd meg a Naplót. Fókuszvesztés, képkiesés vagy túl hosszú lenyomás esetén ellenőrizd a célablakot, csak utána indítsd újra. Az app elrejthető, a játék vezérléséhez a Robloxnak előtérben kell maradnia. Az X viselkedése beállítható. A Kilépés bezárja a programot.
4. F6 indítja a kézi játék megfigyelését. F8 a beállított horgászati módot indítja, F7 az előnézetben jóváhagyott tervet. A STOP és F9 megszakítja a visszaszámlálást is. Az ablakváltás megszakíthatja a folyamatot. A próbát és a megfigyelést ne keverd össze az engedélyezett aktív vezérléssel.
5. A kék keretes SHAKE használatához a játékban kapcsold be a UI Navigation Toggle beállítást. A program nem módosítja a Roblox beállításait. A közvetlen REEL is támogatott.

## Tanulás és javítás

Válaszd ki a bot nevét az adatgyűjtés előtt. A modell és a minták profilonként külön élnek. Az eredménynapló, a konfiguráció és a kutatási előzmények közösek. A mintagyűjtés, háttértanítás és rásegítés külön kapcsolható. A kézi tanítás visszaolvasott mintákkal is kérhető. A puszta szimuláció nem elég a rásegítéshez.

A fogáslistában jelölj ki egy lezárt eseményt. F10 veszteséget, F11 sikert rögzít a fókuszban lévő listán. A visszavonás az eredeti eredményt állítja vissza. A javítás után taníts újra. Azonosító nélküli régi mintákat nem kapcsolunk utólag fogásokhoz. A profilmentés csak a modellre és a mintákra vonatkozik. Teljes visszaállításhoz bezárt programnál az együtt mentett fájlokat használd.

## Utasítások és adatvédelem

Próbáld ki az „Ugorj kétszer” vagy „Balra 1,5 mp” szöveget. A lépések, a cél és a jogosultságok ellenőrzése után külön hagyd jóvá a tervet. A taktikakereső internetet használ. Ellenőrizd a kimenő kérdést, ne adj meg személyes adatot. A hivatkozások helyességét nyisd meg és ellenőrizd külön. Az Ollama opcionális helyi szolgáltatás. A találatok nem indítanak műveletet. Megszakításkor egy már elküldött kérés még futhat a hálózati időkorlátig.

Hiba után állítsd le az AI-t, de ne indíts új munkamenetet. A Beállítások haladó részén, az Adatkezelés / közösség → Névtelen diagnosztika mentése (JSON) gombbal mentsd el az utolsó legfeljebb 90 mp felismerési adatait. A fájl csak verziót, számlálókat, ismert katalógusbeli botnevet, relatív időt és képi mérőszámokat tartalmaz; képernyőkép, név, ablakadat és billentyűnapló nélkül. A mentés kézi; a közösségi szerver nem kapja meg. A normál session.log ezzel szemben ablakadatokat is tartalmazhat. A videós CSV-t a BUILD.md szerint készítheted el. A képi felismerés tévedhet, különösen takarás, más képarány vagy megváltozott játékfelület esetén.

## Közösségi tanulás

A fogások megosztása és a közös modell használata külön, alapból kikapcsolt lehetőség. A [közösségi útmutató](KOZOSSEG.md) bemutatja a helyi szervert, a kulcskezelést és a közös szerver üzembe helyezésének feltételeit. Zárt, meghívásos központi HTTPS-próba működik; a nyilvános belépés nem elérhető.


## Program- és wiki-frissítések

A Horgászat fülön a botlistából válassz, illetve ismeretlen bothoz gépelj egyedi nevet és nyomd meg a Betöltés gombot. A botstatisztikák tájékoztatók; különleges készséget a játékban még kézzel kell használni, ha nincs igazolt detektor. A Beállítások lapon kikapcsolható az automatikus GitHub- és wiki-ellenőrzés. Új kiadásnál a Telepítő letöltése ellenőrzi a csomag méretét és SHA-256 kivonatát. Nyisd meg a Letöltések mappáját, lépj ki a Fisch AI-ból, és futtasd az EXE-t vagy telepítsd a megfelelő Mac DMG/ZIP csomagot. Az unsigned telepítő és a GitHub-kivonat nem helyettesíti a kiadói aláírást. Frissítés előtt továbbra is készíts adatmentést.

### Automatikus telepítés (v1.5.1-től)

1. A v1.5.1-et telepítsd kézzel a meglévő verzióra, bezárt Fisch AI mellett.
2. A Beállítások → Program- és botadat-frissítések alatt pipáld be az **Automatikus letöltés, telepítés és újraindítás szünetben** kapcsolót. Alapból ki van kapcsolva.
3. Amikor új kiadás érkezik, legalább 15 másodperc szünet szükséges az átadáshoz; ha horgászol, tanítasz vagy feladat fut, a telepítés vár. A kapcsoló kikapcsolásával az átadás előtt megszakítható.
4. A tanulás és a profilok az adatkönyvtárban maradnak; az UpdateBackups mappa külön mentést kap. Sikertelenségnél nézd meg a Naplót és az UpdateBackups / Updates mappákat. Ugyanazt a verziót a program nem telepíti újra automatikusan; a kapcsoló ki- és visszakapcsolásával kérhető újrapróba.
5. Csak a szabványos, írható telepítés támogatott; Macen a FischAI.app az Applications vagy a saját Applications mappában legyen. Nem kér rendszergazdai jogot. A frissítés után a Mac engedélyek újra kérése szükséges lehet. A kiadás SHA-256 ellenőrzése nem kiadói aláírás.

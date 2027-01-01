# Fisch AI 1.3.0 Beta • Közösségi tanulás

Az alapbeállítás helyi. A szolgáltatás külön indítható, az alkalmazás nem csatlakozik magától. A telepítő nem tartalmaz nyilvános szervercímet, közös kulcsot vagy valódi felhasználói adatokat.

## Saját gépes próba

1. A telepítés után a Start menüből indítsd a **Fisch AI helyi szerver** programot. Hagyd nyitva a konzolt. Forrásból a megfelelő parancs a projekt gyökerében a `python community_server.py`.
2. Nyisd meg a `%USERPROFILE%\.fisch-community\keys.json` fájlt. A local mező idézőjelek közötti értékét másold ki. Tartsd titokban, ne küldd el chatben. Az adatbázis ugyanitt a data.sqlite3.
3. A Fisch AI-ban válaszd ki a helyi botprofilt, majd az adatkezelési oldalon hagyd meg a http://127.0.0.1:8765 címet. Illeszd be a kulcsot, és válaszd ki a tényleges horgászbotot. A béta nyolc típust ismer.
4. Válaszd ki a megosztást és/vagy a közös modell használatát. Szünetben kattints az **Alkalmazás** gombra. A nulla fogást mutató számláló is sikeres kapcsolat. A megosztáshoz a helyi mintagyűjtésnek is működnie kell.
5. A **Kapcsolat bontása** törli a kulcsot a beviteli mezőből és leállítja az új kéréseket. A már elküldött kérés beérkezhet. A szervert a konzolban Ctrl+C állítja le.

## Mit osztasz meg?

A lekérés a kiválasztott bot típusát és a hitelesítéshez szükséges kulcsot küldi. Megosztáskor csak a bekapcsolás után kezdett, legalább 12 érvényes mintás, megerősített siker vagy veszteség kerülhet a szerverre. A csomag fogásonként véletlen azonosítót, bottípust, eredményt, kézi vagy automatikus módot és 18 összesített szavazatot tartalmaz. Nincs kép, Roblox-név, helyi profilnév vagy teljes mozgássor. A szerver a kulcshoz rendelt álnevet és a beérkezés idejét tárolja. A kapcsolat IP-címe a kiszolgáló számára látható lehet. A rendszer nem anonim. A helyi eredményjavítás nem módosítja a már elküldött adatot. Foglalt kapcsolatnál vagy hálózati hibánál egy fogás kimaradhat. Visszamenőleges feltöltés nincs.

## Mit tanul?

A közös modell botonként külön szavazási táblát épít. A hal helyzete, sebessége és az előző egérállapot szerint csoportosítja a kézzel elért sikereket. Helyzetenként legalább három külön kulcs kell, kulcsonként legalább három nettó egyező szavazattal és összesen legalább 80% egyetértéssel. A többi eredmény csak a közös számlálóba kerül. Egyetlen helyi kulccsal az összesítés próbálható ki.

A táblát ötpercenként és feltöltés után frissítjük. Ha a helyi neurális rásegítés eltérne az alapvezérléstől és a közös modell ellenzi, az alapvezérlés marad. A közös modell nem írja át a helyi hálózat súlyait. Az **Előző közös modell** az előző memóriabeli táblára vált és leállítja az automatikus cserét az újabb alkalmazásig. A kapcsolati hiba visszaállítja a helyi döntést.

## Több résztvevő

A 127.0.0.1 mindig a saját géped. Közös használathoz egy üzemeltetőnek egyetlen szervert kell futtatnia, előtte HTTPS fordított proxyval. A 8765-ös port maradjon kizárólag helyi. Csak a POST /v1 útvonalat engedélyezd, állíts be forgalomkorlátot és tiltsd a kulcsok, kéréstartalmak és IP-címek naplózását. A kliens a HTTPS alapcímet várja útvonal nélkül. A keys.json fájlba résztvevőnként külön véletlen álnevet és egyedi kulcsot írj, majd indítsd újra a szervert. Új kulcs a Python secrets.token_urlsafe(32) függvényével készíthető. Ne kerüljön a kulcsfájl vagy az adatbázis GitHubra.

A kiszolgáló kulcsonként percenként 12 feltöltést fogad, az ismétlődő azonosítókat kiszűri. A hitelesítés nem bizonyítja, hogy egy minta valódi. A 30 napnál régebbi sorok a következő érvényes kéréskor törlődnek. Az üzemeltető a szerver leállítása után törölheti az adott résztvevő sorait a catches táblából a slot mező alapján, és visszavonhatja a kulcsot. A már letöltött táblák a következő frissítésig megmaradhatnak. Nyilvános szolgáltatás előtt külön adatvédelmi és biztonsági felülvizsgálat szükséges.

# Fisch AI – PythonAnywhere (zárt próba)

A **v1.5.1** klienssel kompatibilis WSGI adapter nem igényel új pip-csomagokat vagy a kliens újratelepítését. Az ingyenes PythonAnywhere webalkalmazás egyetlen workerrel fut; a kód nem egy tartós Bash-konzolban futó TCP-szerver. A SQLite-adatbázis az otthoni könyvtárban marad újratöltéskor. A szolgáltató ingyenes webappját havonta meg kell újítani.

**Adatvédelem:** kizárólag saját és kifejezetten beleegyező meghívott résztvevők próbája. A szerver nem kér Roblox-nevet, felvételeket vagy helyi profilnevet. A hosztoló azonban saját hozzáférési naplókat készít, amelyek IP-címet is tartalmazhatnak; a PythonAnywhere dokumentációja szerint az access log nem tiltható le egyes kérésekre. Ezért a szolgáltatást nem tekintjük anonimnak, és nyilvános, korlátlan adatgyűjtést még nem nyitunk meg. A résztvevőket előre tájékoztatni kell az adatkezelésről, visszavonásról és a hosztolóról. Kulcsok, adatbázis és hozzáférési naplók **soha ne kerüljenek a nyilvános GitHubra**.

## Telepítés

1. [PythonAnywhere EU](https://eu.pythonanywhere.com/pricing/) – Beginner, ingyenes csomag. Jelentkezz be, és nyiss egy Bash konzolt.
2. Futtasd a terminálon:

```bash
cd "$HOME"
git clone --depth 1 https://github.com/Climatic285/Fisch-AI.git
cd "$HOME/Fisch-AI"
python3.12 -m unittest discover -s hosting -p 'test_*.py'
python3.12 community_server.py --data-dir "$HOME/.fisch-community-host" --list
```

A legutóbbi parancs létrehozza a privát adattárolót, és csak a résztvevő álnevét írja ki, nem a kulcsot. A kulcsfájl a GitHub klónon **kívül** van.

3. A **Web** fülön válaszd az **Add a new web app → Manual configuration → Python 3.12** lehetőséget. A szabad webapphelyet használjuk; meglévő webalkalmazást nem kell törölni.
4. Nyisd meg a webapp WSGI configuration file linkjét, és állítsd be:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "Fisch-AI"))

from hosting.pythonanywhere import create_app
application = create_app(Path.home() / ".fisch-community-host")
```

5. A Web fülön kapcsold be a **Force HTTPS** lehetőséget, majd kattints a **Reload** gombra.
6. Nyisd meg a saját HTTPS domain `/health` végpontját. A várt válasz: `{"service":"Fisch AI community pilot","status":"ok"}`. Ez csak az alkalmazás elérhetőségét jelzi, a tanulást külön ellenőrizzük.
7. A **Files** fülön a saját fiókodban nyisd meg a `.fisch-community-host/keys.json` fájlt. A local mező értékét privát módon másold a Fisch AI-ba (nem chatbe és nem URL-be). A Beállítások → Haladó beállítások → Adatkezelés / közösség lapon add meg a HTTPS alapcímet, **útvonal nélkül**, és a kulcsot. Válassz botprofilt, elsőként csak a közös modell lekérését engedélyezd, majd alkalmazd.

## Korlátok és visszavonás

- Zárt próba: legfeljebb 20 résztvevő, személyenként 20 hitelesített kérés/perc, 500 új megosztott eredmény/nap és 30 000 megőrzött friss rekord. A keret elérésekor az új feltöltést elutasítjuk, az összesítés lekérdezhető marad.
- A helyi Store 30 napnál régebbi fogássorokat érvényes kéréskor törli. A hosszabb távú aggregált tudás későbbi fejlesztés, nem feltétlenül őrzi meg minden régi fogás hatását.
- Csak az engedélyezett, egyéni kulcsok működnek. A szerver nem regisztrál automatikusan és nem terjeszt közös kulcsot. A meglévő parancsok azonos módon működnek, `--data-dir "$HOME/.fisch-community-host"` megadásával: `--add ALNEV`, `--revoke ALNEV --purge`, `--list`. A webappot a kulcsmódosítás után töltsd újra. Visszavonáshoz és teljes mintatörléshez ideiglenesen állítsd le a webappot, végezd el a műveletet, majd indítsd újra.
- A szolgáltató hozzáférési naplói külön léteznek; nem változtatjuk meg és nem elemezzük őket. A szerverhez rendszeres, privát mentés szükséges. A kulcsfájlt csak az üzemeltető láthatja.
- Nem töltünk fel korábbi, helyi játékadatokat utólag; az éles megosztás alapból ki van kapcsolva.
- Tesztelj először a saját kulcsoddal. A szavazási táblához több független résztvevő és megfelelő mintaszám szükséges. Nincs garantált rendelkezésre állás vagy hibamentes játékvezérlés.

## Új verzió a szerveren

Bash konzolban:

```bash
cd "$HOME/Fisch-AI"
git pull --ff-only
python3.12 -m unittest discover -s hosting -p 'test_*.py'
```

Ha a teszt sikeres, a Web fülön használd a Reload gombot. Az adattároló nincs a klónban, ezért a forrásfrissítés nem írja felül. A tanulási adatokról és kulcsokról privát mentést tarts.

Források: [PythonAnywhere ingyenes csomag](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/), [WSGI webapp](https://help.pythonanywhere.com/pages/WebAppBasics/), [HTTPS](https://help.pythonanywhere.com/pages/ForcingHTTPS/), [hozzáférési napló](https://eu.pythonanywhere.com/forums/topic/464/).

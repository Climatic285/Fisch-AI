# Windows x64 összeállítás

A csomag gyökeréből dolgozz. A buildgépre Python 3.12 x64, py.exe, PowerShell, az ISCC.exe parancsot elérhetővé tevő Inno Setup magyar nyelvi fájllal, valamint a csomagok beszerzéséhez hálózat kell. Használj üres munkamappát. A build-lock.txt és app/requirements.txt verziókat rögzít, nem wheel-kivonatokat.

```powershell
.\build.ps1
```

A szkript virtuális környezetet készít, futtatja a két tesztkészletet, PyInstallerrel csomagol és ellenőrzi a programot. Várt kimenet a dist\FischAI_Setup_v1.2.0.exe. A célgépen a CPU-változat önálló. A --self-test ellenőrzi a betölthetőséget, négy modell kivonatát, egy üres képet és a Tk indulását. Teljes kezelőfelület-próbát nem végez. Nincs kiadói tanúsítvány vagy aláírás.

Az opcionális gpu.ps1 külön Python 3.12-t és internetet kér, CUDA-művelet után engedélyezi a külső tanítót. Hibánál CPU marad. Az egyedi YOLO-tanító külön fejlesztői eszköz, az offline kiadás nem tartalmazza az Ultralytics csomagot. Az Ollama és a webes keresés az alapműködéshez nem kell.

## Ellenőrzés telepítés nélkül

```powershell
$env:PYTHONPATH = "$PWD\app"
.cpu\Scripts\python.exe -m unittest discover -s app -v
.cpu\Scripts\python.exe -m unittest discover -s tests -v
.cpu\Scripts\python.exe app\main.py --demo
.cpu\Scripts\python.exe app\main.py --video "proba.mp4" --output "meres.csv"
```

A videóhoz növekvő időbélyeg kell. A mellékelt mérések megismétléséhez FFmpeg és ffprobe mellett futtasd a tests/check_pts.py szkriptet a két videó elérési útjával. A forrásvideók nincsenek becsomagolva.

## Kiadás előtti Windows-próba

1. Elkülönített Windows-fiókban, hálózat nélkül próbáld ki a CPU-telepítést. Ellenőrizd az asztali ikont, helyreállításához a shortcut.ps1 szolgál.
2. A --demo módban 1366×768-as kijelzőn külön 100, 125 és 150%-os nagyítással ellenőrizd az összes lapot, görgetést, STOP-ot és Kilépést. A tálca és a második indítás ellenőrzését alaphelyzetben, vezérlés nélkül végezd.
3. Másolt próbaadatokon ellenőrizd a frissítést és eltávolítást. A telepítő a saját App\FischAI.exe célját menti FischAI.previous.exe néven, ellenőrzi a csomagot csere előtt és után, hiba esetén megkísérli a visszamásolást. A régi szkriptes telepítőre ez nem teljes visszagörgetés. A mentési mappa az eltávolító fájllistáján kívül marad. Teszteld hibás csomaggal is, és hasonlítsd össze a mentések bájtjait.

A fenti Windows-lépések ellenőrzési tervet alkotnak. Ezen a gépen nem futottak le.

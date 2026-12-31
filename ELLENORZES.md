# Ellenőrzési jegyzőkönyv • 1.2.0 Beta

A külön 50 pontos lista nem volt a kérésben. A témacsoportokon belüli sorszámok az itteni felosztást jelölik. M = helyben mért vagy fájlon ellenőrzött, S = sikeres helyettesített próba, N = teljes körűen még nem ellenőrzött. Az összetett soroknál a korlát a jobb szélen szerepel. Az app/ előtagot elhagytuk.

Az eredeti 130 teszt átment. A javítás előtti kilenc új próba 12 sikertelen állítást és egy hibát jelzett az alpróbákkal együtt. Részletek az evidence/base.txt és before.txt fájlokban. Nem minden módosítás készült előzetesen elbukó tesztből. A végső 130 + 21 teszt átment, a nevek az app.txt és tests.txt fájlokban vannak. A régi test_controller, test_learning és test_shake_recovery esetekhez igazolt eszköztárat adtunk, a test_navigation bemeneti másolata zárolást, a test_neural profilpróbája fogáscsoportokat kapott. A hiányzó készenlétet, letiltott bevitelt és szimulációt külön negatív próbák védik.

| Pont | Fájl | Próba | Eredmény |
|---|---|---|---|
|01|safety.py, dashboard.py|test_real_stop, test_release|S · hibás record és mentés, kétszeri STOP|
|02|safety.py|test_slow|M/S · 500 ms-os alvó szál mellett 22,76 ms a helyettesített felengedés jeléig, egy futás, F8+F9|
|03|dashboard.py|test_focus_gate|S · nyolc állapot, natív fókusz N|
|04|roblox_windows.py, safety.py|test_bad_cursor|S · (330,200), negatív origó, hibás pont és mozgatás tiltva|
|05|main.py|test_wait, test_after_cast|S · WAIT és villanás nem dob, minden menütípus felismerése N|
|06|main.py, safety.py|test_freeze, test_focus|S · 360 mp befagyás, fókuszvesztés|
|07|main.py|test_86_percent_even_with_success_message_stays_reel|S · nincs korai siker|
|08|main.py|test_old, test_stale_success_does_not_count_twice|S · 60 mp-es késés elutasítva|
|09|main.py|test_valid_success_after_end|S · igazolt lezárás|
|10|main.py|test_flash, test_shake_recovery|S · rövid jelvesztésből visszatér|
|11|vision.py|test_colored_reel|S · színes sáv, új időablak élőben N|
|12|dashboard.py, replay.py|test_replay|S · érvénytelen haladás a CSV-ben, Tk N|
|13|replay.py, tests/check_pts.py|két videó|M · 229 és 57 mintavett kép, 3 és 0 lezárás|
|14|learning.py|test_selected|S · csak a régebbi esemény változik|
|15|neural.py|test_selected|S · záróminta, számláló és visszavonás|
|16|learning.py|test_interruption_unrated|S · nincs jutalom|
|17|neural.py|test_estimates, test_rollback_after_repeated_actual_failures|S · becslés nem vált modellt|
|18|neural.py|test_reload|M/S · 320 visszaolvasott mesterséges minta, tanítás indítható|
|19|neural.py|test_cpu_training_persistence_profile_isolation|M/S · két profil külön|
|20|neural.py|test_simulation_cannot_unlock_real_control|S · szimulációból nincs rásegítés|
|21|learning.py, neural.py|test_bad_metric, profilbetöltés|M · hibás inside_ratio letiltva, minden régi formátum N|
|22|storage.py|test_restore|M · megszakított csere, bájtpontos visszaállítás|
|23|prompt_engine.py|test_parser|S · percek, negatív és többértelmű idő tiltva|
|24|prompt_engine.py|test_decimal, test_parser|S · 1,5 mp, két ugrás, STOP|
|25|local_client.py|test_local|S · hibás, túl nagy és hiányos válasz tiltva|
|26|research.py, local_client.py|test_local, test_research|S · késői válasz, átirányítás, hálózati hiba|
|27|dashboard.py|tervmódosítás és jóváhagyás kódellenőrzése|N · kézi Tk-próba kell|
|28|start_gate.py, dashboard.py|test_single_request, test_cancel_prevents_start|S · indítási kapu, egyidejű Windows-esemény N|
|29|dashboard.py|görgetés, tördelés|N · 1366×768 mindhárom DPI-je|
|30|dashboard.py|STOP, Kilépés, állapotsor|N · láthatóság|
|31|dashboard.py|első próba, lapnevek|N · teljes első indítás|
|32|dashboard.py|mintahiány és kapcsolók|N · képernyős ellenőrzés|
|33|dashboard.py|kényelmi beállítások|N · újraindítás|
|34|build.ps1, build-lock.txt|CPU-csomag összeállítása|N · Windows kell|
|35|gpu.ps1, gpu-probe.py, torch_worker.py|test_background_torch_failure_falls_back_to_numpy|S · CPU tartalék, CUDA N|
|36|preflight.py, models.json|test_models|M · négy modell és hiányzó jegyzék|
|37|offline.iss|csere előtti és utáni próba|N · tényleges frissítés és visszagörgetés|
|38|tray_bridge.py|test_tray_stop, test_research|S · ikon életciklusa, állapot a buborékszövegben, Windows N|
|39|dashboard.py|X és animáció|N · kézi próba|
|40|safety.py|Camera egyhelyes puffer kódellenőrzése|N · valódi MSS és egérszinkron|
|41|neural.py, storage.py|fájlpróba|M/N · NPZ írás háttérben, másolatkészítés és egyes mentések még blokkolhatják a felületet|
|42|dashboard.py|naplóforgatás, szűrés, diagnosztika|N · fájlméret és felület együtt|
|43|research.py|test_scoped_query_and_browser_url|S · kérdés és szűrés, valódi találatok N|
|44|research.py, dashboard.py|test_async_service_single_job_rate_and_auto_interval|S · időzítés, kézi törlés és megszakítás felülete N|
|45|dashboard.py, storage.py|test_restore|M · másolat, teljes profilimport N|
|46|shortcut.ps1, offline.iss|ikonjavítás és eltávolítás|N · mentések megtartása Windows alatt|
|47|version.py, offline.iss|verzió átadása|N · nincs aláírás vagy megadott kiadó|
|48|instance_guard.py|test_second_launch_signals_first_without_duplicate|S · natív Windows-zár N|
|49|safety.py, local_client.py, replay.py, storage.py|modulok és regresszió|M · 151 sikeres teszt|
|50|UTMUTATO.md, BUILD.md, VALTOZASNAPLO.md|átadási ellenőrzés|M · forrás és leírás, EXE nélkül|

## A mérés határai

Az első felvétel a 16-42-29, a második a MedalTV videó. A CSV minden 15. képkockát tartalmaz az eredeti PTS szerint, FFmpeg és a PIL/SciPy felismerési út használatával. A második videó utolsó vizsgált pillanatában a felismerés WAIT, a követés még REEL. Az utolsó képet nem ismételtük meg. A címkék a program döntései, nem kézzel hitelesített fogások. A visszajátszás automatikus dobás nélkül futott. A Windows OpenCV útja eltérhet.

A gyorsbillentyű mintavételezéses, a rendkívül rövid lenyomás kimaradhat. A mért idő nem garantált felső határ. Nem indult valódi játék, nem történt valódi billentyű- vagy egérvezérlés. A profil és a közös JSON mentése külön művelet, áramkimaradáskor nincs közös tranzakció. A különálló train_yolo.py opcionális eszköz változatlan, egyetlen videóból nem ad független végső teszthalmazt. Az offline CPU-build ezt nem használja.

# PlayLink Android 16 fix: „Wiedza to potęga” / „Knowledge is Power”

Poprawka dla aplikacji-kontrolerów **PlayStation PlayLink**, które na **Androidzie 16** zamykają się zaraz po uruchomieniu:

| Gra (PS4) | Aplikacja na telefon | Pakiet | Sprawdzona wersja |
|---|---|---|---|
| Wiedza to potęga / Knowledge is Power | Wiedza to potęga | `com.playstation.knowledge` | 1.5 |
| Wiedza to potęga: Dekady / Knowledge is Power: Decades | Wiedza to potęga: Dekady | `com.playstation.kipdecades` | 1.4 |

[English version below](#english)

> **Nieoficjalne.** Projekt nie jest związany z Sony Interactive Entertainment ani z Wish Studios. „PlayStation”, „PlayLink” i nazwy gier są znakami towarowymi ich właścicieli.
> **To repozytorium nie zawiera żadnych plików gier ani aplikacji Sony.** Jest tu tylko skrypt, który poprawia aplikację, którą **sam masz już zainstalowaną** na swoim telefonie ze Sklepu Play.

## Objaw

Aplikacja pokazuje na chwilę ekran startowy i znika, za każdym razem. W logu (`adb logcat -b crash`) widać:

```
java.lang.NoSuchMethodError: public default void android.content.ServiceConnection.onServiceConnected(
    android.content.ComponentName, android.os.IBinder, android.app.IBinderSession)
    at bitter.jnibridge.JNIBridge.invoke(Native Method)
```

## Przyczyna

Obie aplikacje są zbudowane na silniku **Unity 2017**. Przy starcie silnik łączy się z usługą Google Play „identyfikator reklamowy” (`com.google.android.gms.ads.identifier.service.START`) przez stary mostek Java (`bitter.jnibridge`). Android 16 dodał do interfejsu `ServiceConnection` nową metodę, której ten mostek nie umie obsłużyć, więc aplikacja się wywraca.

## Co robi poprawka

Skrypt zmienia w `libunity.so` nazwę tej usługi na nieistniejącą (o tej samej długości). Połączenie z usługą po prostu się nie udaje, więc wywracająca się funkcja nie jest w ogóle wywoływana. **Nic poza tym nie jest zmieniane.** Gra nie potrzebuje identyfikatora reklamowego do działania. Potem aplikacja jest podpisywana Twoim własnym, lokalnie wygenerowanym kluczem i instalowana z powrotem.

## Przetestowane

- Samsung Galaxy A34 5G, **Android 16**: obie gry działają, rozgrywka z PS4 OK
- Samsung Galaxy S25, **Android 16**: obie gry działają, rozgrywka z PS4 OK
- **Android 17: nie wiem, czy działa, nie testowałem.** Ten konkretny błąd poprawka usuwa, ale nowszy Android może zmienić coś innego, czego stary silnik też nie obsłuży. Jeśli sprawdzisz, napisz w Issues.
- Inna gra PlayLink, „To ty!” (`com.playstation.iwyk`), u nas działała bez poprawki.
- Na Androidzie 15 i starszym poprawka nie jest potrzebna.

## Czego potrzebujesz

- Komputer (Linux / Windows / macOS) z **Pythonem 3**
- **Android SDK platform-tools** (`adb`) i **build-tools** (`zipalign`, `apksigner`)
- **Java (JDK)**: `keytool` i do uruchomienia `apksigner`
- Wszystkie te narzędzia muszą być w `PATH`
- Telefon i komputer w tej samej sieci Wi-Fi, gra zainstalowana na telefonie ze Sklepu Play

## Krok po kroku

1. **Włącz opcje programisty:** Ustawienia → Informacje o telefonie → Informacje o oprogramowaniu → stuknij 7 razy w „Numer wersji” (Samsung) / „Numer kompilacji” (inne).
2. **Włącz debugowanie bezprzewodowe:** Ustawienia → Opcje programisty → Debugowanie bezprzewodowe → Włącz.
3. **Sparuj komputer:** stuknij „Sparuj urządzenie przy pomocy kodu parowania” i na komputerze wpisz:
   ```
   adb pair IP:PORT_Z_OKIENKA_PAROWANIA KOD
   adb connect IP:PORT_Z_EKRANU_DEBUGOWANIA
   ```
   (port parowania i port połączenia są **różne**).
4. **Uruchom poprawkę** dla każdej gry:
   ```
   python3 playlink_fix.py --adb com.playstation.knowledge
   python3 playlink_fix.py --adb com.playstation.kipdecades
   ```
   Skrypt pobiera aplikację z telefonu, poprawia ją, a dopiero gdy poprawiona wersja jest gotowa, odinstalowuje starą i instaluje nową. Oryginał zostaje w folderze `<pakiet>-work/`.
5. Na koniec możesz wyłączyć „Debugowanie bezprzewodowe” w telefonie.

Tryb bez telefonu (masz już plik APK ze swojego urządzenia):
```
python3 playlink_fix.py moja-kopia.apk        # tworzy moja-kopia-fixed.apk
```

## Uwagi i pułapki

- **Play Protect blokuje instalację** (`INSTALL_FAILED_VERIFICATION_FAILURE`): skrypt sam ponawia instalację jeden raz z tymczasowo wyłączoną weryfikacją instalacji przez ADB i zaraz potem przywraca ustawienie domyślne.
- **Samsung z Bezpiecznym folderem:** komendy `pm` bez `--user 0` zwracają błąd „user 150”. Skrypt używa `--user 0`.
- **Utrata danych aplikacji:** stara wersja jest odinstalowywana (inny podpis), więc ustawienia aplikacji na telefonie się kasują. W tych grach to tylko np. ostatni nick.
- **Brak aktualizacji ze Sklepu Play:** poprawiona aplikacja ma inny podpis, więc Sklep jej nie zaktualizuje. Aby wrócić do oryginału: odinstaluj ją i zainstaluj ponownie ze Sklepu Play.
- **Klawiatura nie wyskakuje przy wpisywaniu nicku:** u nas na jednym telefonie (moto e22) pomógł dopiero reset telefonu. To nie był problem poprawki.

## Legalność

Repozytorium zawiera wyłącznie własny kod (licencja MIT) i opis. Nie udostępnia żadnych plików Sony. Skrypt modyfikuje tylko kopię aplikacji, którą użytkownik ma już na swoim urządzeniu, wyłącznie po to, żeby działała na nowszym systemie. **Nie udostępniaj innym poprawionych plików APK**, bo zawierają one oprogramowanie Sony. Każdy powinien uruchomić skrypt na własnej kopii. Używasz na własną odpowiedzialność.

---

<a name="english"></a>
## English

Fix for the **PlayStation PlayLink** companion apps **Knowledge is Power** (`com.playstation.knowledge`, tested v1.5) and **Knowledge is Power: Decades** (`com.playstation.kipdecades`, tested v1.4), which crash immediately on launch on **Android 16** with:

```
java.lang.NoSuchMethodError: ... ServiceConnection.onServiceConnected(ComponentName, IBinder, IBinderSession)
    at bitter.jnibridge.JNIBridge.invoke(Native Method)
```

**Unofficial**, not affiliated with Sony Interactive Entertainment or Wish Studios. **This repository contains no Sony files.** It only contains a script that patches the copy already installed on your own phone.

**Cause:** the apps use Unity 2017. On start-up `libunity.so` binds to the Google Play services advertising-ID service through an old Java proxy (`bitter.jnibridge`). Android 16 added a new default method to `ServiceConnection` that the proxy cannot dispatch, so the app crashes.

**Fix:** the script renames that service action inside `libunity.so` to a non-existent one of the same length. The bind fails silently, the crashing callback never runs, and nothing else changes. The game does not need the advertising ID. The APK is then re-signed with your own locally generated key and reinstalled.

**Tested:** Samsung Galaxy A34 5G and Galaxy S25 on Android 16. Both games were played with a PS4 and worked. **Android 17: unknown, not tested.** If you try it, please report in Issues.

**Requirements:** Python 3, Android SDK platform-tools (`adb`) and build-tools (`zipalign`, `apksigner`), and a JDK (`keytool`), all on `PATH`.

**Usage:**
1. Enable Developer options, then Wireless debugging. Pair with `adb pair IP:PAIR_PORT CODE` and `adb connect IP:PORT`.
2. Run `python3 playlink_fix.py --adb com.playstation.knowledge` and `python3 playlink_fix.py --adb com.playstation.kipdecades`.
   The original APK is kept in `<package>-work/`. Offline mode: `python3 playlink_fix.py your-copy.apk`.

**Notes:** app data is reset (different signature). The Play Store will no longer update the app; to undo, uninstall it and reinstall from the Play Store. If Play Protect blocks the install, the script retries once with ADB install verification temporarily disabled, then restores the default.

**Legal:** this repository contains only original code (MIT) and documentation. **Do not share patched APKs**, because they contain Sony's software. Everyone should run the script on their own copy. Use at your own risk.

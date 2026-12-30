<div align="center">

<img src="assets/logo.png" width="96" alt="">

# Barracuda X Battery

**Monitor baterii, historia użytkowania i ustawienia słuchawek Razer Barracuda X (2022) w Windows przez odbiornik USB 2,4 GHz.**

[English](README.md) · **Polski** · [Türkçe](README.tr.md)

</div>

To polskojęzyczny fork projektu [nightdevx/barracuda-x-battery](https://github.com/nightdevx/barracuda-x-battery).
Polski jest domyślnym językiem aplikacji. W lewym dolnym rogu okna można wybrać także angielski lub turecki.
Wybór jest zapamiętywany; główne okno wczytuje się ponownie, a menu i podpowiedzi ikony w zasobniku odświeżają się
przy następnym odczycie baterii (zwykle w ciągu minuty).

## Funkcje

- Poziom baterii jest wyświetlany bezpośrednio na ikonie w zasobniku systemowym. Przy ładowaniu ikona zmienia
  wygląd, a po osiągnięciu 20% bez ładowania pojawia się powiadomienie.
- Wykresy poziomu baterii z ostatnich 24 godzin, 7 lub 30 dni oraz pełna historia.
- Cykle ładowania: czas pracy między podłączeniami ładowarki, zużycie baterii i szacowany czas pracy na pełnym naładowaniu.
- Dzienne statystyki, podsumowanie tygodnia, szacunkowa kondycja baterii oraz porównanie z wcześniejszymi tygodniami.
- Ustawienia słuchawek: presety korektora, 10-pasmowy własny EQ, tryb Nie przeszkadzać i automatyczne wyłączanie.
  Aplikacja odczytuje ustawienia po zapisie, aby sprawdzić, czy urządzenie je przyjęło.
- Uruchamianie w tle wraz z systemem Windows i przypinanie okna na wierzchu.

## Obsługiwany sprzęt

| Odbiornik (USB ID) | Model | Status |
|---|---|---|
| `1532:0550` (YS-Tech) | Barracuda X (2022) | Przetestowany przez autora oryginału |
| `1532:0552` (Macronix) | Barracuda X (2022) | Obsługa zaimplementowana, niepotwierdzona na sprzęcie |
| `1532:0536`, `1532:0574` | Barracuda X (2021), Barracuda X Chroma | Nieobsługiwane |

Aplikacja współpracuje z odbiornikiem 2,4 GHz. W trybie Bluetooth poziom baterii można sprawdzić bezpośrednio
w systemie Windows; odbiornik USB nie ma wtedy połączenia ze słuchawkami.

## Instalacja i uruchomienie

Aplikacja działa w Windows 10 i 11. Korzysta z Microsoft Edge WebView2.

- Gotowe wersje (jeżeli zostały opublikowane): [Releases](../../releases).
- Można również pobrać artefakt `barracuda-battery-installer` z zakończonego pomyślnie workflow [Actions](../../actions) lub samodzielnie zbudować aplikację.
- Instalator nie wymaga uprawnień administratora. Instaluje program w
  `%LOCALAPPDATA%\Programs\BarracudaBattery` i pozwala uruchamiać go w tle po zalogowaniu.
- Dane użytkownika są przechowywane oddzielnie w `%LOCALAPPDATA%\BarracudaBattery`.
  Aktualizacja aplikacji nie wymaga usuwania historii.

Nie publikujemy nowego instalatora tylko przez dodanie zmian do kodu. Instrukcja budowania poniżej umożliwia
przygotowanie własnego pliku `.exe`.

## Budowanie i rozwijanie

Wymagane: Git, Python 3.13 lub nowszy oraz (dla instalatora) Inno Setup 6.

```powershell
git clone https://github.com/Jonoox/barracuda-x-battery.git
cd barracuda-x-battery
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python app.pyw
```

Testy, które nie wymagają podłączonych słuchawek:

```powershell
python barracuda.py --selftest
python history.py --selftest
python -m unittest discover -s tests
```

Budowanie instalatora:

```powershell
.\build.ps1
```

Skrypt wykonuje testy protokołu, historii i lokalizacji, buduje aplikację w `build\app` za pomocą PyInstallera, a następnie
tworzy instalator `dist\BarracudaBattery-Setup-<wersja>.exe` za pomocą Inno Setup.
Wersję ustawia się w `installer/BarracudaBattery.iss`.

## Dane i diagnostyka

| Plik | Zawartość |
|---|---|
| `history.db` | Historia odczytów baterii (SQLite) |
| `prefs.json` | Preferencje okna i zapisany język (`pl`, `en` lub `tr`) |
| `tanilama.txt` | Raport diagnostyczny — zachowana nazwa z wersji oryginalnej |

W przypadku problemów wybierz **Urządzenie → Raport diagnostyczny**. Raport zawiera informacje o interfejsach HID
i surowych danych komunikacji. Przed załączeniem go do publicznego zgłoszenia sprawdź jego zawartość.

Po zamknięciu okna krzyżykiem aplikacja pozostaje w zasobniku. Kliknięcie ikony baterii lub opcji **Pokaż**
otwiera okno ponownie. **Odczytaj teraz** wykonuje odczyt i wyświetla powiadomienie z wynikiem.
Jeśli starsza wersja przestała otwierać okno, wybierz **Zakończ** (w tureckiej wersji **Çıkış**),
uruchom aplikację ponownie i zaktualizuj ją do wersji co najmniej 1.2.1.

Jeżeli widoczny jest komunikat o braku połączenia, sprawdź, czy odbiornik USB jest podłączony, słuchawki są włączone
i znajdują się w trybie 2,4 GHz. Tryb gry w aplikacji jest tylko do odczytu, ponieważ zmiana działa przez Bluetooth.

## Tłumaczenia

- `ui/locales.json` — wspólny słownik (angielski tekst stanowi klucz i język awaryjny, wartości zawierają polskie i tureckie tłumaczenia).
- `ui/index.html` — statyczne etykiety z atrybutem `data-i18n`.
- `ui/app.js` — komunikaty, wykresy i formatowanie jednostek.
- `localization.py` — wspólny słownik komunikatów Pythona.
- `installer/BarracudaBattery.iss` — lokalizacja instalatora.

Zmieniając tłumaczenia, zachowaj nazwy zmiennych w klamrach, np. `{count}`. Testy katalogu sprawdzają kompletność
kluczy i zgodność tych parametrów. Protokół komunikacji ze słuchawkami i obliczanie statystyk pozostały bez zmian.

## Licencja i autorzy

Projekt bazuje na kodzie autora [nightdevx](https://github.com/nightdevx) udostępnionym na licencji [MIT](LICENSE).
Informacje o wykorzystanych komponentach: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
Szczegóły protokołu i pełna lista źródeł są dostępne w [oryginalnej dokumentacji](README.md).

Razer i Barracuda to znaki towarowe Razer Inc. Projekt nie jest powiązany z firmą Razer ani przez nią wspierany.

# Maksymalizacja czasu życia sieci sensorowej

Aplikacja porównuje harmonogramy pracy czujników. Wynik to liczba pełnych rund, przez które sieć obserwuje wymaganą część obszaru lub punktów zainteresowania (POI). Opis algorytmów i warunków zaliczenia rundy znajduje się w [dokumentacji projektu](PROJEKT.md).

## Uruchomienie

Rozpakuj archiwum. Potrzebny jest Python 3.10 lub nowszy z Tkinterem. Program korzysta wyłącznie z biblioteki standardowej. W katalogu z plikiem `main.py` wykonaj jedno z poleceń.

| Polecenie | Działanie |
| --- | --- |
| `python main.py` | Uruchamia aplikację |
| `python compare.py` | Porównuje sześć metod przy promieniach 24 i 42 m oraz sprawdza poprawność planów |
| `python -m unittest -v` | Uruchamia testy |
| `python benchmark.py` | Wykonuje po trzy próby każdej metody i nadpisuje `results/proby.csv` oraz `results/statystyki.csv` |

W systemie Windows można użyć `py` zamiast `python`.

## Przykład z trzema punktami

1. Kliknij **Wczytaj TXT** i wskaż [examples/punkty.txt](examples/punkty.txt). Na mapie pojawi się sześć czujników i trzy punkty.
2. W trybie **Ręcznie** kliknij S1. P1 pozostanie pokryty przez S2. Po wyłączeniu także S2 punkt zmieni kolor na czerwony, a pokrycie spadnie do 66,67%. Kliknij **Reset**.
3. W zakładce **Algorytm** wybierz **Simulated Annealing** i kliknij **Następna runda**. Zobacz, które czujniki pracują. Przycisk **Start** odtwarza resztę planu. **Pauza** wstrzymuje odtwarzanie, a podczas obliczeń anuluje planowanie.
4. Sprawdź **Historię** i kliknij **Eksportuj CSV** przed zmianą metody. Porównaj z [przykładowym przebiegiem SA](results/punkty.csv). Powtórz próbę z **Genetic Algorithm**.
5. Otwórz **Eksperymenty** i kliknij **Uruchom serię**. Przy ustawieniach początkowych All Active działa 10 rund, a obie metaheurystyki osiągają 20. Każdy punkt widzą dwa czujniki z zapasem po 10 rund. Przy bezpłatnym śnie można je zmieniać i utrzymać pełne pokrycie przez 20 rund.

## Własna sieć

- **Sieć** ustala wymiary, liczbę czujników, promień pomiaru i ziarno losowania. **Generuj sieć** losuje nowe czujniki w różnych węzłach siatki, również na brzegu. Puste ziarno oznacza nowy losowy układ. POI pozostają na miejscu. **Zmień tylko promień** przypisuje wskazany promień wszystkim czujnikom bez zmiany współrzędnych.
- **Rozmieszczenie** pozwala wpisywać współrzędne w metrach, dodawać i usuwać wiersze czujników oraz POI i nadać czujnikom indywidualne parametry. Początek układu jest w lewym górnym rogu. X rośnie w prawo, Y w dół.
- **Symulacja** określa wymagane pokrycie, energię oraz koszty pracy i snu. Odstęp 10–60 000 ms zmienia tylko tempo odtwarzania. Zatwierdź przez **Zastosuj i resetuj**.
- **Algorytm** udostępnia parametry wybranej metody. Ziarno metody jest niezależne od ziarna sieci. Po edycji kliknij **Zastosuj i resetuj**. Zmiana metody przywraca początkowe baterie i kasuje historię. Położenie pozostaje bez zmian.
- **Zapisz TXT** zapisuje zatwierdzoną geometrię i warunki początkowe. **Wczytaj TXT** rozpoczyna nową symulację z wybraną obecnie metodą. Plik nie zawiera historii, ustawień algorytmu ani tempa odtwarzania.

## Format pliku TXT

Plik ma kodowanie UTF-8. Za wzór służy [punkty.txt](examples/punkty.txt). Liczby w wierszu oddzielaj spacjami. Dopuszczalny jest przecinek lub kropka dziesiętna.

| Sekcja | Zawartość |
| --- | --- |
| `[siec]` | `kolumny` i `wiersze` od 1 do 200, `krok` w metrach od 0,01 do 10 000, `energia`, `koszt_pracy`, `koszt_snu` oraz `prog` w procentach |
| `[czujniki]` | Jeden czujnik w wierszu, np. `S1 = 15 30 18`. Kolejne liczby to X, Y i promień pomiaru. Opcjonalna czwarta liczba zastępuje domyślną energię. Maksymalnie 2000 czujników |
| `[poi]` | Jeden punkt w wierszu, np. `P1 = 20 25`. Mapa numeruje punkty od 1 według kolejności wierszy. Maksymalnie 10 000 punktów. Pusta lub pominięta sekcja włącza pomiar powierzchni |

Identyfikator czujnika zaczyna się literą łacińską, może zawierać cyfry, podkreślenie i łącznik. Maksymalna długość to 32 znaki. Każdy czujnik musi mieć inny identyfikator i położenie.

## Mapa i pokrycie

Ciemnoniebieski czujnik pracuje, pomarańczowy śpi, szary ma za mało energii na kolejną rundę pracy. Czerwony pierścień wskazuje czujnik krytyczny, którego wyłączenie na starcie uniemożliwiłoby osiągnięcie progu. Najedź na czujnik, aby sprawdzić pozostałą energię. Zielone romby oznaczają pokryte POI, czerwone oznaczają punkty poza zasięgiem aktywnych czujników.

Promień pomiaru określa widoczność punktów. Przełączniki pod mapą wpływają wyłącznie na rysunek.

## Wyniki i porównania

**Eksportuj CSV** zapisuje po jednym wierszu na ukończoną rundę. Pokrycie i aktywne ID dotyczą początku rundy. Baterie poszczególnych czujników, np. `S1_bateria`, i suma pozostałej energii dotyczą końca rundy. Mapa przedstawia stan po rozliczeniu. Gdy sieć od początku nie spełnia progu, wiersz diagnostyczny ma puste pole rundy. Plik używa UTF-8 z BOM, średnika i przecinka dziesiętnego.

**Eksperymenty** wstrzymują odtwarzanie. Każda próba zaczyna się od początkowej energii, historia głównego okna pozostaje bez zmian. W zakładkach można porównać liczbę rund, czas obliczeń, odchylenie standardowe, pokrycie, aktywność i zużycie energii. Wykres czasu życia pokazuje średnią ciemnym znacznikiem i zakres od minimum do maksimum jasnym odcinkiem.

W **Więcej ustawień** wybierz wspólny limit rund i opcjonalnie **Nowe sieci**. Program zmienia wtedy położenie czujników, zachowując ich parametry i położenie POI. Każda metoda otrzymuje te same układy. Ziarno sieci rośnie o 1 po zmianie układu, ziarno metody rośnie o 1 przy każdym powtórzeniu na danej sieci. Zapisz tabelę prób, statystyki CSV lub wykresy SVG przed rozpoczęciem nowej serii albo zamknięciem okna.

Dołączone [porównanie](results/porownanie.svg) dotyczy domyślnego układu po uruchomieniu programu, z promieniem 42 m i progiem 90%. Warto zmienić sam promień na 24 m. Pięć czujników staje się wtedy krytycznych i wszystkie metody uzyskują 100 rund.

# Maksymalizacja czasu życia sieci sensorowej metodami heurystycznymi i metaheurystycznymi

## Zespół i proponowany podział prac

| Członek zespołu | Zakres odpowiedzialności | Weryfikacja |
| --- | --- | --- |
| Dawid Balikowski | Model sieci i symulacja (`core/`, `simulation/`). Generowanie rozmieszczenia czujników, obliczanie pokrycia obszaru i POI, rozliczanie energii oraz odczyt i zapis konfiguracji TXT. | Sprawdzenie pokrycia na granicy zasięgu, wyczerpania baterii i zgodności sieci po ponownym wczytaniu pliku. |
| Artur Czarnecki | Optymalizacja czasu życia sieci (`optimization/`, `compare.py`). Opracowanie funkcji celu i sposobu zapisu harmonogramu, implementacja metod zachłannych, przeszukiwania losowego, symulowanego wyżarzania i algorytmu genetycznego. | Odtworzenie harmonogramów w symulatorze, sprawdzenie powtarzalności wyników i porównanie z wariantem All Active. |
| Piotr Graczyk | Interfejs użytkownika i analiza wyników (`gui/`, `experiments/`, `benchmark.py`). Edycja parametrów i współrzędnych, wizualizacja pracy sieci, obsługa serii eksperymentów, wykresy oraz eksport CSV i SVG. | Sprawdzenie sterowania symulacją, zgodności eksportu z historią rund oraz poprawności statystyk i wykresów. |

**Zadania wspólne** obejmują ustalenie wymagań i zasad zaliczania rundy, uzgodnienie formatu danych między modułami, integrację aplikacji, testy całego przebiegu na przykładzie `examples/punkty.txt`, interpretację wyników oraz przygotowanie dokumentacji i prezentacji.

## Problem

W kolejnych rundach należy wybierać czujniki tak, aby możliwie długo utrzymać wymagane pokrycie. Poszczególne zbiory aktywnych czujników mogą się nakładać. Punktem odniesienia jest zadanie opisane przez A. Dhawana w [Maximum Lifetime Scheduling in Wireless Sensor Networks, rozdziały 3 i 5](https://www.intechopen.com/chapters/38791). Wariant z progiem 100% wymaga stałej obserwacji wszystkich celów. Niższy próg dopuszcza niepełne pokrycie.

Przyjęto nieruchome czujniki i punkty pomiarowe, dyskretne rundy o jednakowym czasie trwania i scentralizowane planowanie. W każdej rundzie aktywny czujnik zużywa energię na pomiar, a uśpiony ponosi koszt snu.

## Wymagania i weryfikacja

| Wymaganie | Sposób sprawdzenia |
| --- | --- |
| Użytkownik może wygenerować układ, wpisać współrzędne, ustawić baterie, promienie i POI oraz wczytać dane z pliku | Zapis i odczyt zachowują geometrię i warunki początkowe. Błędne dane wywołują komunikat. Testy w `test_scenario.py` i `test_base.py` |
| Można uruchomić symulację ręczną, heurystyki, symulowane wyżarzanie i algorytm genetyczny | Każdy automatyczny plan przechodzi niezależne odtworzenie w symulatorze. Testy w `test_algorithms.py` i `test_simulation.py` |
| Mapa pokazuje stany czujników, ich zasięgi i pokrycie punktów | Wyłączenie ostatniego obserwatora zmienia kolor punktu. Testy w `test_scenario.py` |
| Wyniki można zapisać i porównać | CSV zawiera aktywność, pokrycie i energię każdego czujnika. Wykresy serii można zapisać do SVG. Testy w `test_single_export.py`, `test_scenario.py`, `test_charts.py` i `test_experiments.py` |
| Próby są powtarzalne, a dłuższe obliczenia można przerwać | Te same dane i ziarna odtwarzają harmonogram. Planowanie i serie wykonują się w osobnym wątku, który sprawdza sygnał przerwania |

## Kryterium czasu życia

Dla zbioru punktów T i zbioru aktywnych czujników A pokrycie Q to 100 razy liczba punktów widzianych przez co najmniej jeden czujnik z A, podzielona przez liczebność T. Punkt na brzegu koła pomiarowego jest widoczny. Przy braku jawnych POI program przybliża powierzchnię, wybierając środki 100 × 100 równych komórek. Siatka generowania pozycji czujników jest od nich niezależna.

1. Do pracy kwalifikuje się każdy czujnik z zapasem energii na pełną rundę aktywną.
2. Jeśli Q jest mniejsze od progu, runda nie jest zaliczana i energia pozostaje bez zmian. Równość z progiem wystarcza.
3. Po poprawnej rundzie każdy pracujący czujnik ponosi koszt pracy, pozostałe sprawne czujniki ponoszą koszt snu. Czujnik z mniejszym zapasem niż koszt pracy przestaje zużywać energię.
4. Czas życia to liczba kolejnych poprawnych rund. Gdy nawet wszystkie dostępne czujniki nie zapewniają progu, dalsza praca jest niemożliwa. Wynik przy przerwaniu przez limit stanowi dolne oszacowanie.

Dla czujnika krytycznego iloraz całkowity jego energii początkowej i kosztu pracy ogranicza czas życia z góry. Dla kilku takich czujników obowiązuje najmniejsza granica. Brak czujników krytycznych nie przesądza o wyniku.

## Metody

| Metoda | Zasada |
| --- | --- |
| All Active | W każdej rundzie pracują wszystkie dostępne czujniki. To punkt odniesienia |
| Random Search | Losuje kolejności czujników i zachowuje najkrótszy znaleziony początek kolejności zapewniający próg |
| Greedy Coverage | Wybiera największy przyrost liczby pokrytych punktów |
| Energy-Aware Greedy | Maksymalizuje iloczyn przyrostu pokrycia i dostępnej energii czujnika |
| Simulated Annealing (SA) | Modyfikuje jeden element cyklu. Przy zmianie wyniku o Δ przyjmuje poprawę lub remis, a pogorszenie z prawdopodobieństwem exp(Δ/T). Po iteracji mnoży temperaturę T przez współczynnik chłodzenia |
| Genetic Algorithm (GA) | Ocenia populację cykli. Stosuje turniej trzech osobników, krzyżowanie jednopunktowe, niezależną mutację genów i zachowanie najlepszego osobnika |

SA i GA korzystają z tej samej puli poprawnych zestawów, zbudowanej zachłannie i losowo. Gen oznacza jeden zestaw. Cykl zawiera do 16 genów. Gdy bateria wyklucza wskazany zestaw, dekoder szuka kolejnego wykonalnego zestawu w cyklu. W razie braku takiego zestawu sprawdza wszystkie pozostałe dostępne czujniki. Oceną jest długość odtworzonego planu. Ograniczona pula i długość cyklu zawężają przestrzeń rozwiązań, więc nie ma gwarancji optimum.

Limit wynosi od 1 do 100 000 rund. Random Search oraz budowanie puli SA i GA korzystają z 1–1000 prób. SA dopuszcza 1–100 000 iteracji, temperaturę początkową większą od zera do 10⁹ i chłodzenie między 0 a 1 bez końców. GA dopuszcza populację 4–500, 1–10 000 pokoleń i prawdopodobieństwo mutacji od 0 do 1.

## Organizacja kodu

- `core` definiuje geometrię i maski widoczności. Bit punktu jest ustawiony, gdy czujnik widzi ten punkt. Suma bitowa masek eliminuje wielokrotne zliczanie punktu.
- `simulation/scenario.py` obsługuje format tekstowy. `simulation/simulator.py` przechowuje stany, rozlicza energię w arytmetyce dziesiętnej i zapisuje historię.
- `optimization/registry.py` wiąże nazwy metod z funkcjami `solve`. `base.py` skaluje energię do wspólnych jednostek całkowitych. W masce rundy bit i oznacza aktywność czujnika i. `schedule.py` dekoduje cykle, a `objective.py` ocenia plan zbiorów ID za pomocą symulatora.
- `gui` odpowiada za okna Tkinter, mapę i rysowanie wykresów. `experiments` odtwarza plany, oblicza statystyki i zapisuje CSV.

## Interpretacja porównania

Dla 15 czujników na obszarze 100 × 100 m, promienia 42 m, ziarna sieci 42 i progu 90% [wyniki trzech prób](results/statystyki.csv) dają średnio 100 rund dla All Active, 281 dla Energy-Aware Greedy, 268,33 dla SA i 264,67 dla GA. Najdłuższa pojedyncza próba GA trwała 289 rund. To porównanie jednego układu i konkretnych ustawień. Wnioski o typowej skuteczności wymagają wielu układów i powtórzeń.

N oznacza liczbę zakończonych prób. Odchylenie standardowe z próby pozostaje puste dla N = 1. Próby ucięte limitem wchodzą do średniej z liczbą zaobserwowanych rund. Średnie pokrycie i liczbę aktywnych wylicza się najpierw po rundach, potem po próbach z co najmniej jedną rundą. Zużyta energia to różnica między energią początkową i końcową. Czas obliczeń obejmuje tylko planowanie.

Instrukcja uruchomienia, przykładowy przebieg i opis eksportu są w [README.md](README.md).

# rf-copper-strategy

Nová stratégia pre RebelsFunding Copper. Výskum inštrumentov, návrh 2 variantov,
Monte Carlo simulácia a prototypový backtest.

Stav k 2026-12-12: výskum dokončený, forward test ešte neprebehol.
Nie je to finančná rada ani záruka zisku. Prop firm účty sú simulované
a evaluačný poplatok je v riziku.

## Hlavný záver

- Variant 1 Trend-Pullback v prototypovom backteste nefungoval, EURUSD aj zlato
  proxy skončili v mínuse. Na Variant 1 v tejto podobe nekupovať účet.
- Variant 2 Breakout vyšiel v prototype kladne na GBPUSD aj NAS100 proxy,
  v oboch poloviciach vzorky. Je to kandidát na forward test, nie dôkaz.
- Detaily, tabuľky a obmedzenia: `docs/vysledky-2026-12-12.md`.

## Dokumenty

- `docs/navrh-2-varianty.md` – výskum inštrumentov a 2 varianty stratégie
- `docs/pravidla-copper-3.2.md` – pravidlá Copper verzia 3.2 overené na oficiálnom webe
- `docs/backtest-plan.md` – oprava Monte Carlo, backtest a forward test plán
- `docs/vysledky-2026-12-12.md` – výsledky Monte Carlo a prototypového backtestu
- `docs/journal-sablona.csv` – šablóna journalu pre forward test

## Kód a výsledky

- `src/monte_carlo.py` – Monte Carlo simulátor jednej fázy, seed a parametre v kóde
- `src/backtest.py` – prototypový H1 backtest, dáta Yahoo Finance, proxy symboly
- `tests/test_monte_carlo.py` – 5 testov simulátora
- `results/` – reprodukovateľné JSON/CSV výstupy z 2026-12-12

Reprodukovateľnosť:

```bash
python3 tests/test_monte_carlo.py
python3 src/monte_carlo.py --sims 20000 --seed 20261212 \
  --json results/monte-carlo-2026-12-12.json \
  --csv results/monte-carlo-2026-12-12.csv
python3 src/backtest.py --json results/backtest-prototyp-2026-12-12.json
```

Surové dáta sa neukladajú do Gitu, lokálna cache je v `data/` a je v `.gitignore`.

## Poznámky k review

Repozitár je určený na nezávislé posúdenie metodiky. Kód sa nespúšťa proti
reálnym účtom. Obchodovanie pomocou EA je pravidlami programu zakázané.

Otázky pre recenzenta:

1. Je záver o Variante 1 a Variante 2 primeraný dôkazom?
2. Ktoré metodické chyby alebo skryté predpoklady najviac ovplyvňujú výsledok?
3. Ako by mal vyzerať férový forward test bez preučenia na historické dáta?
4. Sú náklady, proxy symboly a spracovanie SL/TP v jednej H1 sviečke dostatočne konzervatívne?
5. Aké ďalšie testy mimo vzorky by mali predchádzať rozhodnutiu o kúpe účtu?

# Backtest a Monte Carlo plán

Stav: návrh. Kód z pilota RF_Copper_strategy sa nespúšťa proti reálnym účtom ani dátam bez schválenia.

## Chyby pilota, ktoré treba opraviť

- mc_results.json (úspešnosť 64–77 %, risk 0,4–0,5 %, R:R 1,5, win rate 55 %) nesedí s dokumentom (98–99,9 %, risk 0,4 %, R:R 1:2, win rate 60 %).
- Dokumentové čísla nemajú v pilote reprodukovateľný výstup zo sweep skriptov.
- mc.py má mŕtvy kód, natvrdo Windows cestu D:/ a iný slippage model než sweep skripty.
- Simulácia nemodeluje denný stop, denný cieľ, celkový stop, čiastočný TP ani korelácie.
- Win rate nie je doložený backtestom.

## Monte Carlo, nová verzia

- Parametre zhodné s návrhom: Variant 1 risk 0,35 %, R:R 1:1,8, max. 2 obchody denne. Variant 2 risk 0,30 %, R:R 1:2, max. 2 obchody denne.
- Modelovať: denný stop -1,2 %, denný cieľ +1,8 %, celkový stop -4 %, cieľ fázy +5 %, denný drawdown 5 %, celkový drawdown 10 %, náklady 0,05R na stratu ako základ a citlivosť 0–0,15R.
- Citlivosť win rate: 40, 45, 50, 55 %. Žiadny jeden bodový odhad.
- Výstup uložiť do results/ ako JSON a CSV, s parametrami, seed a verziou kódu, aby bol výsledok reprodukovateľný.
- Bez tajomstiev, bez osobných údajov, bez ciest na Windows disk.

## Backtest

- Min. 100 obchodov na variant, historické dáta EURUSD, XAUUSD, GBPUSD, NAS100.
- Každý obchod ako samostatná myšlienka: dátum, session, inštrument, smer, vstup, SL, TP, ATR, výsledok v R, správy, poznámka.
- Zaznamenať win rate, priemerné R, profit factor, max. drawdown, najhorší deň, najlepší deň voči celkovému zisku fázy.
- Porovnať s Monte Carlo citlivosťou. Ak backtest win rate a R nedajú kladné očakávanie po nákladoch, variant sa nepoužije.
- Forward test na demo alebo free trial, manuálne, bez EA, journal rovnaký ako backtest.

## Rozhodnutie

Až po backteste a forward teste rozhodne Rasto, či kúpi Copper účet. Platbu robí Rasto sám.

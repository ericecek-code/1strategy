# Stratégia pre RebelsFunding Copper – London/NY Breakout

Dátum: 2026-12-12
Stav: návrh na výskum a backtest. Nie je to finančná rada ani záruka zisku.
Pravidlá: RebelsFunding verzia 3.2, aktualizované 11.11.2026, overené na oficiálnom webe 2026-12-12.

## Pravidlá, z ktorých návrh vychádza

- Copper: 4 fázy, cieľ 5 % v každej fáze, denný drawdown 5 %, celkový drawdown 10 % pevný z počiatočnej veľkosti vrátane floating, min. 4 reálne obchody na fázu, bez časového limitu.
- Split 80–90 %, refund bonus 200 % s prvou oprávnenou RCF odmenou, prvá odmena najskôr po 14 dňoch, min. 50 USD.
- RCF risk max. 1,5 % na obchod alebo skupinu súvisiacich obchodov, odporúčané okolo 0,5 %. Min. držanie 30 s v Eval, 60 s na RCF.
- News: v Eval povolené, na RCF zákaz nových obchodov 5 minút pred červenou správou. Posledných 5 minút pred zatvorením trhu žiadny nový obchod.
- EA/roboty, martingale a hedging medzi účtami sú zakázané. RCF účet nie je automatický, treba KYC a samostatnú zmluvu, účty sú simulované.
- Nejasné: pravidlo konzistentnosti 40 % najlepšieho dňa a neaktivita RCF 30 dní boli na marketingovej stránke Copper, ale v texte pravidiel 3.2 sa nenašli. Návrh je preto konzervatívny a denný zisk zastavuje na +1,8 %, kým sa to neoverí u RebelsFunding.

## Výskum inštrumentov

Kritériá: likvidita, spread + komisia, swap, páka v Eval aj na RCF, volatilita voči dennému limitu 5 %, session, korelácie a správy.

- Forex a kovy sú swap-free, indexy, energie a krypto majú swap s trojitým poplatkom v piatok. Komisia je 2 USD za round lot na forex, kovy, indexy a energie, 10 USD na krypto a akcie.
- Swap-free je 28 FX párov a 4 kovy. Exotiky, energie, indexy, akcie a krypto swap majú.
- GBPUSD: spread vyššie, volatilita vyššia, denný rozsah typicky 60–120 pipov. Dobrý na breakout, horší v bočnom trhu a v ázijskej session.
- NAS100 / US30: vysoká volatilita, najlepšie v NY session, ale indexy majú swap, preto len intraday a zatvoriť pred rolloverom.
- Nevhodné na Copper Eval: exotické páry, krypto, akcie a energie. Vyššie náklady, nízka páka, víkendové a správne gapy, swap.
- Korelované inštrumenty otvorené súčasne sú jedna stávka a počítajú sa ako jeden reálny obchod.

Záver výskumu: GBPUSD + NAS100 je rýchla, ale rizikovejšia voľba len intraday.

## GBPUSD + NAS100 London/NY Breakout

Kandidát na forward test. Vyššie riziko.

- Inštrumenty: GBPUSD ráno v Londýne, NAS100 v NY session. Nikdy nie obe súčasne.
- Setup: ázijský range alebo predchádzajúci deň high/low, breakout a retest v smere H4 trendu. Žiadny vstup do prvého prudkého pohybu bez retestu.
- Čas: GBPUSD 07:00–11:00 UTC, NAS100 14:30–17:00 UTC. NAS100 vždy zatvoriť intraday, nedržať cez noc kvôli swapu a gapu.
- Risk: 0,30 % na obchod. Stop Loss 1,2 × ATR(14) M30 alebo pod retest, Take Profit 2,0 × risk.
- Limity dňa: max. 2 obchody denne, max. 1 na inštrument, denný stop -1,2 %, denný cieľ +1,8 % a koniec dňa. Celkový stop -4 %.
- Trvanie: cieľ 10–14 obchodných dní na fázu, približne 20–28 obchodov.
- Teoretická matematika, nie backtest: pri R:R 1:2 a strate 1,05R je očakávanie pri win rate 40 % asi +0,17R, pri 45 % asi +0,32R, pri 50 % asi +0,48R. Breakout máva nižší win rate a viac falošných prerazení, preto je citlivejší na spread, slippage a správy.
- Výhody: rýchlejší postup k cieľu, využíva volatilitu GBPUSD a NAS100.
- Nevýhody: falošné breakouty, správne riziko, NAS100 swap a gapy, horšie sedí na konzistentnosť, vyžaduje presné načasovanie.

## Čo treba urobiť pred akýmkoľvek nákupom alebo obchodovaním

1. Overiť u RebelsFunding pravidlo konzistentnosti 40 % a neaktivitu RCF 30 dní. Ak konzistentnosť platí, denný cieľ +1,8 % je nutný.
2. Opraviť Monte Carlo kód z pilota: zosúladiť parametre s dokumentom, odstrániť mŕtvy kód a Windows cestu, modelovať denný stop, denný cieľ, celkový stop, náklady a citlivosť na win rate 40–55 %. Uložiť výstup, aby boli čísla reprodukovateľné.
3. Backtest stratégie na historických dátach, min. 100 obchodov, s nákladmi, spreadom a správnym filtrom. Zaznamenať win rate, priemerné R, max. drawdown a najhorší deň.
4. Forward test na demo alebo free trial, manuálne, bez EA. Journal každého obchodu ako samostatnej myšlienky.
5. Až potom rozhodnúť o nákupe Copper účtu. Platbu robí vlastník účtu sám.

## Riziko

Prop firm účty sú simulované, evaluačný poplatok je v riziku. Minulá výkonnosť a Monte Carlo simulácia nezaručujú budúce výsledky. Win rate v tomto návrhu je predpoklad na testovanie, nie nameraná hodnota.

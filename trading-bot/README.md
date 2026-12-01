# Trading-bot (aktier via Alpaca)

En Python-bot som handlar amerikanska aktier automatiskt via mäklaren [Alpaca](https://alpaca.markets).
Den kan köra med låtsaspengar (paper) eller riktiga pengar (live) – samma kod, olika nycklar.

> ⚠️ **Varning:** Automatisk handel med riktiga pengar kan ge förluster. Ingen strategi
> vinner alltid, och en strategi som gått bra historiskt kan gå dåligt framåt. Satsa bara
> pengar du har råd att förlora. Detta är inte finansiell rådgivning.

## Strategi

Trendföljning på dagsdata:

| Signal | Regel |
|---|---|
| **KÖP** | 20-dagars medelvärde > 50-dagars medelvärde **och** RSI(14) < 70 **och** vi äger inte aktien |
| **SÄLJ** | 20-dagars medelvärde < 50-dagars medelvärde |
| **Stop-loss** | Läggs automatiskt hos Alpaca vid varje köp, 5 % under köppriset |

## Säkerhetsspärrar

- Max **10 %** av kontot per aktie, max **5** innehav samtidigt
- Stop-loss på varje köp (ligger kvar hos Alpaca även om boten kraschar)
- Slutar köpa för dagen om kontot tappat **3 %** sedan igår (säljer fortfarande)
- Köper aldrig dubbelt om en köporder redan väntar
- Live-läge kräver att du skriver `JA` vid start
- Allt loggas till `logs/bot.log`

Alla gränser ändras i `.env`.

## Kom igång

**1. Skapa konto hos Alpaca** på <https://app.alpaca.markets>. Paper-konto är gratis direkt.
För live-konto krävs ID-verifiering och insättning (kontrollera att Alpaca tar emot kunder från ditt land).

**2. Installera** (Python 3.10+):

```bash
cd trading-bot
pip install -r requirements.txt
cp .env.example .env
```

**3. Fyll i `.env`** med dina API-nycklar. Paper och live har *olika* nycklar.

**4. Testa i den här ordningen:**

```bash
python -m bot.main status            # kolla att nycklarna fungerar
python -m bot.main backtest          # hur hade strategin gått de senaste 3 åren?
python -m bot.main run --dry-run     # vad skulle boten göra just nu? (inga ordrar)
python -m bot.main run               # EN handelsrunda på riktigt
python -m bot.main run --loop        # kör automatiskt varje handelsdag
```

**5. Byt till riktiga pengar** när du är nöjd: sätt `TRADING_MODE=live` och dina live-nycklar i `.env`.
Börja gärna med ett litet belopp.

## Köra dygnet runt

`--loop` måste köras på en dator som är igång. Billigaste sättet är en liten molnserver
(t.ex. en VPS för ~50 kr/mån). Där kan du köra:

```bash
nohup python -m bot.main run --loop --yes > /dev/null 2>&1 &
```

Boten kör en gång per handelsdag medan New York-börsen är öppen (15:30–22:00 svensk tid).

## Filer

```
bot/strategy.py   signalerna (SMA + RSI)
bot/risk.py       positionsstorlek, stop-loss, dagsförlust
bot/trader.py     en handelsrunda
bot/broker.py     kopplingen till Alpaca
bot/backtest.py   historisk simulering
bot/main.py       kommandoraden
tests/            automatiska tester:  python -m pytest
```

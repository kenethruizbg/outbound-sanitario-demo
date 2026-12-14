# Outbound program for a healthcare segment, run with Claude Code

A small, end-to-end outbound program: pick the accounts worth contacting, write the first touch, refuse to send anything that makes up facts, and leave an attribution sheet to fill in as replies come back.

**Segment (fictitious):** 60 multi-site dental groups in Spain. The pitch is a voice agent that answers patient calls (bookings, changes, reminders). Every company name, number and signal is invented by `datos/cuentas.py`. In a real program this table comes from the CRM and enrichment.

## How it works

| Step | Who | What |
|---|---|---|
| 1. Score | Code | Reply probability = base rate × multiplier for the account's signal (new location, open front-desk jobs, reviews complaining about phones, new Head of Ops), times contract size (locations × price). Sort by **expected value**. |
| 2. Write | Claude (structured output) | One email per account, under 70 words, opening with the account's own signal, one yes/no question. |
| 3. Check | Code | Every number in the email must exist in the account record. Under 90 words. Exactly one question. If a check fails, the email goes back to the model with the reason, once. If it fails again, it is blocked, not sent. |
| 4. Attribute | Code | `resultados/atribucion.csv`: account, signal, probability, expected value, subject, the fact used, status, plus empty *replied / meeting / opportunity* columns. |

All assumptions (price per location, base reply rate, signal multipliers) live at the top of `agente/programa.py`. They are hypotheses for the demo, not anyone's real numbers.

## Results (14/12/2026, claude-opus-5-5, effort low)

| | |
|---|---|
| Accounts scored | 60 |
| Contacted (top 15 by expected value) | 15, holding **58 %** of the segment's expected pipeline |
| Emails passing every check on the first try | 15/15 |
| Blocked | 0 |
| Average length | 63 words |
| Expected replies / expected pipeline | 1.5 / €112k a year |
| Time for 15 emails | 12 s |

**What the first runs taught me.**
- **Run 1:** 1 email was blocked, but my checker was wrong. The "3" in "in the last 3 months" was in the record, only inside the text of the signal. I fixed the check, not the email.
- **Run 2:** only 2 of 15 passed on the first try. Thirteen emails asked for "15 minutes", and 15 is not in any account record. That isn't a made-up fact; it's the program's own ask. I made the call length a declared parameter, and first-try passes went to 15/15. Retries had been doubling the tokens.

**Known limits.**
- The number check doesn't see numbers written as words ("three months").
- It also can't catch a wrong inference without a number. An earlier draft assumed the person reading was the newly hired Head of Ops. I added a rule to the prompt, but a second reviewer pass would be the real fix.

## Run it

```bash
ant auth login                  # or set ANTHROPIC_API_KEY
uv run python -m datos.cuentas  # 60 fictitious accounts
uv run pytest -q                # scoring and checks, no network
uv run python -m evals.ejecutar # scores, writes 15 emails, writes the attribution sheet
```

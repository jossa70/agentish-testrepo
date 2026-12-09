# agentish-testrepo

Testrepo för [Agentish](https://github.com/jossa70/agentish). Uppsatt med
`scripts/setup-github-testrepo.sh` enligt `docs/github-setup.md`.

CI-jobbet `build` tar ungefär 60 sekunder, kör testerna och blir rött om filen `fail-ci` finns.

## todo

En liten att göra-lista på kommandoraden, utan beroenden utöver Python 3.11+.

```bash
python -m todo add "Handla mjölk"
python -m todo list            # öppna uppgifter
python -m todo list --all      # även klara
python -m todo list --overdue  # bara försenade
python -m todo list --due-before 2026-07-01  # förfallodatum före datumet
python -m todo add "Handla" --due 2026-12-24   # med förfallodatum
python -m todo due 1 2026-12-31                # ändra förfallodatum
python -m todo due 1 --clear                   # ta bort förfallodatum
python -m todo done 1
python -m todo undone 1        # öppna en klar uppgift igen
python -m todo remove 1
```

`list` visar förfallodatum som `(förfaller ÅÅÅÅ-MM-DD)` och lägger till `, FÖRSENAD` för öppna
uppgifter vars datum har passerat. Öppna uppgifter sorteras på förfallodatum (utan datum sist,
därefter id); med `--all` kommer klara uppgifter sist i id-ordning.

`--overdue` visar bara försenade uppgifter. `--due-before ÅÅÅÅ-MM-DD` visar bara uppgifter med
förfallodatum strikt före datumet (uppgifter utan datum tas inte med; ogiltigt datum ger felkod 1).
Filtren läggs ovanpå urvalet (`--all` styr fortfarande klara uppgifter), kan kombineras (OCH) och
behåller sorteringen. Matchar inget visas `Inga uppgifter`.

Uppgifterna sparas i `todo.json` (ändra med `--file` eller `TODO_FILE`).

```bash
python -m unittest discover -s tests -t .
```

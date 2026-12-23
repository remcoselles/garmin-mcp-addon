# Changelog

## 2.0.0

- Garmin MCP bijgewerkt naar Taxuspt/garmin_mcp van 22 december 2026 (commit 479a332).
- Nieuw: `set_activity_exercise_sets`, sets terugschrijven naar een krachtactiviteit.
- Nieuw: `push_workout_to_device`, een workout naar het horloge sturen.
- De eerste aanroep na een half uur stilte faalt niet meer ("Session not found").
- Inloggen gaat via een pagina in Home Assistant, ook met verificatie in twee stappen. Je wachtwoord
  staat niet meer in de instellingen.

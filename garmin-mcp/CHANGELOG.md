# Changelog

## 2.0.1

- All texts are now in English.

## 2.0.0

- Updated Garmin MCP to Taxuspt/garmin_mcp of 22 December 2026 (commit 479a332).
- New: `set_activity_exercise_sets`, write sets back to a strength activity.
- New: `push_workout_to_device`, send a workout to the watch.
- The first call after half an hour of silence no longer fails ("Session not found").
- Sign in through a page in Home Assistant, including two-step verification. Your password is no
  longer kept in the settings.

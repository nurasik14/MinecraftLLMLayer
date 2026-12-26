# Skill format (draft v1)

A skill is a JSON recipe of key presses, not code. The runner executes it, so a
skill can only do what a keyboard and mouse can do. Hand-written and learned
skills use the same format and live in the same library.

One file per skill: `skills/<name>.json` (hand-written), `skills/learned/<name>.json`.

## Example

```json
{
  "name": "jump_up_block",
  "description": "Step onto the block directly in front of me.",
  "source": "hand",
  "params": {},
  "steps": [
    {"press": ["key.forward"], "for": 0.2},
    {"press": ["key.forward", "key.jump"], "for": 0.4},
    {"wait": 0.3}
  ],
  "expect": [
    {"check": "y_change", "op": ">=", "value": 0.9}
  ],
  "timeout": 3,
  "stats": {"runs": 0, "passes": 0, "last_failure": null}
}
```

With a parameter:

```json
{
  "name": "walk_forward",
  "description": "Walk straight ahead for some seconds.",
  "source": "hand",
  "params": {"seconds": {"type": "number", "min": 0.1, "max": 10, "default": 1}},
  "steps": [
    {"press": ["key.forward"], "for": "$seconds"}
  ],
  "expect": [
    {"check": "moved", "op": ">=", "value": 0.5}
  ],
  "timeout": 12,
  "stats": {"runs": 0, "passes": 0, "last_failure": null}
}
```

## Fields

| field | meaning |
|---|---|
| name | unique, snake_case; also the file name |
| description | one sentence, written for the model: when to use it |
| source | `hand` or `learned` |
| params | named inputs; each has type, min, max, default. Used in steps as `"$name"` |
| steps | run in order, see below |
| expect | checks on before/after Snapshots; all must pass for the run to count as a success |
| timeout | hard cap in seconds for the whole skill; runner releases all keys on timeout |
| stats | updated by the runner, never by the model |

## Step kinds (the only four)

| step | meaning |
|---|---|
| `{"press": [keys...], "for": s}` | hold these key bindings together for s seconds, then release |
| `{"turn": {"yaw": d, "pitch": d}, "over": s}` | turn by d degrees (relative), spread over s seconds, not a snap |
| `{"wait": s}` | do nothing for s seconds |
| `{"skill": "name", "args": {...}}` | run another skill (composition) |

Keys are key binding names from options.txt (`key.forward`, `key.hotbar.3`, mod keys...).

## Checks (expect)

Every check reads only Snapshot fields, so verification follows the same
no-cheat rule as perception. The runner takes a Snapshot before and after.

| check | compares |
|---|---|
| moved | horizontal distance between before and after positions |
| y_change | after.y - before.y |
| health_change | after.health - before.health |
| food_change | after.food - before.food |
| hotbar_count | change in count of an item in the hotbar, needs `"item"` |
| burning | after.burning (value true/false) |

ops: `>=`, `<=`, `==`.

## Validation (runner refuses the skill if any fails)

- every key is in the allowed list. Never allowed: `key.chat`, `key.command`
  (opens the command line: `/give` would be a cheat), `key.screenshot`,
  `key.fullscreen`. Chat goes through the chat action, which costs typing time.
- at most 20 steps; nested `skill` depth at most 3; no skill may call itself
  directly or indirectly
- sum of step durations must fit inside `timeout`; timeout at most 30 s
- every `"$param"` used in steps is declared in params, and values stay in min..max

## Decisions

1. No abort conditions inside skills. A skill runs to the end or to its timeout,
   unless the brain interrupts it from outside:
   - each skill run is its own asyncio task; interrupt = `task.cancel()`
   - the runner's `finally` releases every key the skill was holding
   - an interrupted run is recorded as `interrupted`, not as a failure:
     it does not count toward stats or rework
   - no reflexes: the brain (the model) decides when to interrupt, on its normal
     think cycle. Accepted cost: a few seconds of delay (e.g. still walking while burning)
2. No `until` steps. Presses have fixed durations. For things like mining, the
   model presses, looks at the next Snapshot, and presses again if needed.
   Later, frames will let it see the progress itself.
3. Failing learned skills get reworked:
   - the runner records the failure: which check failed, with before/after values
   - the model gets the skill + that record and writes a new version
   - the old version stays in use until the new one passes its checks
   - at most 3 reworks in a row; after that the skill is disabled, not deleted

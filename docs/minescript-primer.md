# Minescript 4.0 primer (for the bot_controls project)

Written for: Minescript 4.0 on NeoForge 1.21.1, ~/.minecraft, Python 3.14.
Everything here was checked against the 4.0 docs and the library file on this laptop.
Things marked UNTESTED are not checked yet; test them yourself.

Sources (read these when this primer is not enough):
- Official 4.0 docs: https://github.com/maxuser0/minescript/blob/main/docs/v4.0/README.md
- The library itself, with a docstring on every function:
  ~/.minecraft/minescript/system/lib/minescript.py
  Tip: `grep -n "^def " minescript.py` lists every function; open one and read its docstring.
- In game: `\help NAME` prints the docs for a command or script.

Note: minescript.net/docs was down (HTTP 500) when this was written, and Google mostly finds
docs for 5.x. Use the v4.0 link above so the examples match your version.


## 1. What Minescript is

A client-side mod that lets Python scripts read the game and control your own player.
It does not add a new player or a bot: your script drives YOUR character, as if you pressed keys.


## 2. How a script runs

- Scripts live in `~/.minecraft/minescript/`. A file `hello.py` is run from chat with `\hello`.
- Arguments: `\hello 3 fast` -> `sys.argv == ["hello.py", "3", "fast"]` (UNTESTED on your setup;
  docs section "Script input").
- Each `\name` starts a NEW, separate Python process (`/usr/bin/python3`, set in
  `minescript/config.txt`). Your script is normal CPython: `asyncio`, `time`, threads all work.
- The script talks to the game through Minescript. That is why `import minescript` only works when
  the game starts the script. `python3 hello.py` in a terminal gives `ModuleNotFoundError`.
- A running script is a "job". It keeps running until its code ends or you kill it.


## 3. Built-in chat commands

All start with a BACKSLASH `\`. A forward slash `/` goes to vanilla Minecraft instead
("Unknown or incomplete command").

| Command | What it does |
|---|---|
| `\ls` | list built-in commands and your scripts |
| `\help NAME` | docs for a command or script |
| `\eval "CODE"` | run one Python line; minescript functions need no `minescript.` prefix |
| `\jobs` | list running scripts with their job IDs |
| `\suspend [ID]` / `\z` | pause a job (all jobs if no ID) |
| `\resume [ID]` | resume |
| `\killjob ID` | kill a job; `\killjob -1` kills all |


## 4. Output: where text goes

| Code | Where it appears |
|---|---|
| `print("x")` | your chat, white, only you see it |
| `print("x", file=sys.stderr)` | your chat, yellow (errors and tracebacks also show here) |
| `minescript.echo("x")` | your chat, only you |
| `minescript.chat("x")` | real chat message, every player sees it |
| `minescript.log("x")` | only `~/.minecraft/logs/latest.log`, not in game |

`log` is the one for debugging timing: chat floods fast at 25 Hz, the log file does not.


## 5. How a call works: blocking, and how long

Every `minescript.xxx(...)` call sends a request to the game and WAITS for the answer
("synchronous"). While it waits, your Python code, including your asyncio event loop, is frozen,
exactly like `time.sleep`, just shorter.

Measured on this laptop, 2026-12-24, `player_press_forward(True)`:
- 15 separate runs: median 3.7 ms, max 10.6 ms
- 20 calls in one script: median 5.8 ms, max 8.0 ms

So: one call is about 4 to 8 ms. Fine a few times per 40 ms tick, too slow to call for every key
on every tick. That is why the motor only calls the game on edges (DOWN/UP).


## 6. Game time vs your time

- Minecraft runs its logic at 20 ticks per second: one game tick = 50 ms.
- Your motor loop runs at 25 Hz: one tick = 40 ms.
- The two clocks are not synchronized. A key state you set is seen at the next game tick.
- Rendered frames (FPS) are a third, separate clock.


## 7. The functions this project needs

Line numbers refer to `~/.minecraft/minescript/system/lib/minescript.py`.

### Moving (motor output)

```python
minescript.player_press_forward(True)    # key goes DOWN and STAYS down
minescript.player_press_forward(False)   # key goes UP
```

These set a STATE, like holding a key with your finger. Nothing releases it for you.
Same shape: `player_press_backward` (364), `_left` (377), `_right` (390), `_jump` (403),
`_sprint` (416), `_sneak` (429), `_use` (455, right click), `_attack` (468, left click).
Forward is line 351.

Consequence: if a script dies while a key is down, the key may stay down
(UNTESTED: try `\killjob` mid-walk and see).

### Looking (motor output)

```python
yaw, pitch = minescript.player_orientation()     # 507, degrees
minescript.player_set_orientation(yaw, pitch)    # 520, jumps instantly to that angle
minescript.player_look_at(x, y, z)               # 1733, aim at a point
```

### Sensing (perception input)

```python
x, y, z = minescript.player_position()           # 201, floats
me = minescript.player()                          # 633, EntityData: position, yaw, pitch,
                                                  #      velocity, health, ...
minescript.getblock(x, y, z)                      # 812, e.g. "minecraft:stone"
minescript.player_get_targeted_block(20)          # 557, block in the crosshair, or None
minescript.entities(max_distance=16, sort="nearest", limit=5)   # 700, mobs around you
minescript.players(max_distance=16)               # 656
```

`EntityData` fields (582): name, type, uuid, id, position, yaw, pitch, velocity, health, local.

For Mochi, decide on purpose which of these count as "sensors". A real robot cannot read
block names through walls; `getblock` can.

### Events (things happening to you)

`EventQueue` (1357) gives you chat messages, key presses, damage, and more as events.
Example from its docstring:

```python
with minescript.EventQueue() as event_queue:
    event_queue.register_chat_listener()
    while True:
        event = event_queue.get()       # blocks until an event arrives
        if event.type == minescript.EventType.CHAT:
            ...
```

Note: `event_queue.get()` blocks like a call does. Inside asyncio this needs care; that comes
later (the brain's event-think loop).


## 8. Pitfalls met so far

- `/ls` instead of `\ls`: vanilla error, Minescript never sees it.
- Running a script from the terminal: no `minescript` module. Run it from chat.
- 5.x docs mention `.as_async()`; it is not in your 4.0. Use the v4.0 docs.
- A "press" shorter than a game tick still moved you in your test (20 press/release pairs).
  Why exactly is still an open question for you to test (see notes in chat).

<h1 align="center">MinecraftLLMLayer</h1>

<p align="center">
  <a href="https://github.com/nurasik14/MinecraftLLMLayer/stargazers"><img src="https://img.shields.io/github/stars/nurasik14/MinecraftLLMLayer?style=for-the-badge&logo=github&color=5B8731&labelColor=373737" alt="Stars"></a>
  <a href="https://github.com/nurasik14/MinecraftLLMLayer/commits/main"><img src="https://img.shields.io/github/last-commit/nurasik14/MinecraftLLMLayer?style=for-the-badge&color=5B8731&labelColor=373737" alt="Last commit"></a>
  <br>
  <a href="https://www.python.org"><img src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=373737" alt="Python 3.14"></a>
  <a href="#tested-setup"><img src="https://img.shields.io/badge/tested%20on-Fedora%2044-51A2DA?style=for-the-badge&logo=fedora&logoColor=white&labelColor=373737" alt="Tested on Fedora 44"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/deps-stdlib%20only-5B8731?style=for-the-badge&labelColor=373737" alt="Standard library only"></a>
</p>

<p align="center"><a href="#how-it-works">How it works</a> · <a href="#quick-start">Quick start</a> · <a href="#roadmap">Roadmap</a></p>

The body layer for an LLM-driven agent: a slow "brain" sends short movement commands, and a fast motor loop
carries them out on its own. Minecraft is the first test body, because it lets me try the control logic before
building a real robot. The same split will later drive the motors of Mochi, an AI pet running on a Raspberry Pi.

**Status:** the motor layer works and is tested with print statements. It is not wired into Minecraft yet
(see [Roadmap](#roadmap)).

## Features

- **25 Hz motor loop** built on `asyncio`. It never blocks, so the brain can keep thinking while the body moves.
- **Command board.** The brain only writes `press(key, seconds)`. The motor loop is the only code that touches
  the keys, so two commands can never fight over one key.
- **Self-expiring commands (dead-man switch).** Every command has a duration and counts down on real measured
  time (`time.monotonic`), not on tick count. If the brain goes quiet, every key is released by itself.
- **Edge detection.** The motor acts only when a key changes state (`DOWN` / `UP`), not on every tick. This
  mirrors how game key presses and motor drivers should be commanded.
- **Combos and an opposites rule.** `forward` + `left` can run together (a diagonal walk). Opposite keys are
  netted: `forward 3` then `backward 1` leaves `forward 2`. Equal durations cancel to a stop.
- **`stop`** clears every command at once, and the motor reports the releases as `UP` events.

## How it works

```mermaid
flowchart LR
    B["Brain<br/>(LLM later, main() now)"] -->|"press(key, secs)"| T["Command board<br/>Body.timers"]
    T -->|"read every 40 ms"| M["Motor loop<br/>25 Hz"]
    M -->|"DOWN / UP edges"| O["Output<br/>print now, Minecraft later"]
```

1. The brain calls `Body.press("forward", 3)`. This only writes a timer to the board and returns at once.
2. Every tick (40 ms) the motor loop subtracts the real time since the last tick from each active timer and
   clears the ones that reach zero.
3. It compares the set of active keys with the previous tick: `now - before` are `DOWN` edges,
   `before - now` are `UP` edges.
4. It sleeps with `await asyncio.sleep`, which hands control back to the brain until the next tick.

The design follows a common robotics split: slow layers choose goals, fast layers execute them, and commands
expire unless they are renewed.

## Quick start

No dependencies beyond the Python standard library.

```bash
git clone https://github.com/nurasik14/MinecraftLLMLayer.git
cd MinecraftLLMLayer
python3 main.py
```

The demo in `main()` presses `forward 1` and `backward 5` at the same moment (netted to `backward 4`), then sends
`stop` two seconds later. Real output:

```
started motor at 18:05:12
{'backward'} DOWN 18:05:14
{'backward'} UP 18:05:16
finished motor at 18:05:21
```

`backward` is released at the `stop`, not after its 4 seconds.

## Usage

```python
body = Body()
motor = asyncio.create_task(motor_loop(body))   # start the body once

body.press("forward", 3)    # walk forward for 3 s
body.press("left", 1)       # strafe left at the same time for 1 s
body.press("backward", 1)   # nets against forward: 3 s - 1 s = forward for 2 s
body.press("stop")          # release everything now
```

Valid keys are `forward`, `backward`, `left`, `right` and `stop`. Any other key raises `KeyError`.

## Tested setup

| | |
|---|---|
| OS | Fedora Linux 44 |
| Python | 3.14.8 |
| Dependencies | none (standard library: `asyncio`, `time`) |

Nothing here is platform-specific. Older Python 3 versions with `asyncio.run` should work, but only 3.14 was
tested.

Things to know:

| Behaviour | Why |
|---|---|
| Timestamps in the log have whole-second resolution | they use `time.strftime('%X')`; durations under a second can show `DOWN` and `UP` with the same time |
| A key can stay pressed up to one tick (~40 ms) longer than asked | expiry is checked once per tick |
| A blocking call in the brain (e.g. `time.sleep`) freezes the motor too | everything shares one event loop; use `await` for every wait |

## Roadmap

- [x] 25 Hz motor loop, command board, self-expiring commands, edge detection
- [ ] `test_body.py` with the press and timing scenarios as asserts
- [ ] Minecraft body: replace the prints with [Minescript](https://github.com/maxuser0/minescript) key presses
- [ ] Turning to an angle (closed-loop control on the player's yaw)
- [ ] A brain loop: an LLM that looks at the world and sends bounded commands

## Project structure

```
main.py    # Body (command board), motor_loop, and a demo main()
```

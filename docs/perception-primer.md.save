# Perception primer (read before building)

Written 2026-12-25 for Minescript 4.0. Function line numbers refer to
~/.minecraft/minescript/system/lib/minescript.py.

## 1. What perception is in this project

The motor loop is the output side: brain -> commands -> body.
Perception is the input side: world -> readings -> brain.

    world --(sensors)--> snapshot --> brain --> commands --> motor --> world

A snapshot is one reading of "what the body knows right now", stamped with
the time it was taken. The brain never talks to Minescript directly. It only
sees snapshots. Same reason as on_down/on_up: later the snapshot comes from a
Pi camera and an IMU instead of Minescript, and the brain must not notice.

## 2. The honesty rule (the most important section)

Minecraft can tell you things no real robot could ever know: exact
coordinates, every mob within 100 blocks through walls, the block type 30
blocks away. If the brain learns to rely on those, the Minecraft test lies to
you about how Mochi will behave.

For every field you add, ask: what real sensor would give me this on a Pi?

    Minecraft reading            Real-robot equivalent           Honest?
    ---------------------------  ------------------------------  -------------
    player_position()            wheel odometry / IMU (drifts)   partly
    player_orientation() yaw     IMU / compass                   yes
    player_health()              battery level, fault flags      yes (analogy)
    targeted block + distance    distance sensor (ToF/ultrasonic) yes
    blocks right around the feet bumper / cliff sensor           yes
    entities() within N blocks   camera + person detector        only if small
                                                                 radius and in
                                                                 front of you
    screenshot()                 the camera itself               yes, but heavy
    entities() through walls,    nothing                         no: cheat
    world_info(), day_ticks

You decide where the line goes. Allowing a cheat is fine if you write down
that it is one, so you know what to replace later.

## 3. The building blocks

    player_position()             201  [x, y, z] floats
    player_orientation()          507  (yaw, pitch) degrees
    player_health()               623  float, 20 = full
    player_get_targeted_block(d)  557  TargetedBlock: position, distance, side,
                                       type; None if nothing within d
    player_get_targeted_entity(d) 598  EntityData or None
    entities(max_distance=..,     700  list of EntityData: name, type,
             sort=.., limit=..)        position, yaw, velocity, health ...
    getblock(x, y, z)             812  block type string, one block
    getblocklist([[x,y,z], ...])  826  many blocks in ONE call
    screenshot(filename)          142  saves a PNG like F2
    register_chat_message_listener 905 (events, not polling)

Cost: each call is a round trip to the game, measured at 2-8 ms (median
about 6). That number drives the design in section 5.

Note on "async": the docstrings mention async variants, but in this version
`.as_async()` returns Minescript's own FutureValue, which blocks on .wait().
It is NOT an asyncio awaitable. A plain call inside an asyncio task blocks the
whole event loop, motor included, for those few ms. (Read
minescript_runtime.py, class FutureValue, to check this yourself.)

## 4. Polling vs events

Two ways to get information:

- Polling: ask every N ms ("where am I?"). Simple, and costs time even
  when nothing changed.
- Events: get told when something happens (chat message, key press,
  taking damage). Cheap when idle, but only exists for some things.

Robots mostly poll sensors at a fixed rate and turn changes into events for
the slow brain ("health dropped", "something appeared in front"). Your motor
loop already does exactly this with keys: polled state, edge events.

## 5. Rates and timing: questions to decide

These are your design decisions. Write the answers down before coding.

1. Rate. The motor ticks at 25 Hz. Does perception need 25 Hz? What is the
   cost: (calls per snapshot) x 6 ms x (snapshots per second)? What fraction
   of each 40 ms tick does that eat?
2. Blocking. Since calls block the event loop, where does perception run?
   Options to read about: run it in the same loop and keep it small, or
   asyncio.to_thread(), or batch reads with getblocklist. What does each cost?
3. Freshness. The brain may look at a snapshot taken 300 ms ago. How does the
   brain know how old it is? (Hint: the stamp from section 1.)
4. Sharing. Motor reads a "command board" (Body.timers). Perception needs a
   board too: who writes it, who reads it, is it the latest value only or a
   history?
5. Size. An LLM brain reads the snapshot as text. A 50-entity list is
   expensive to read and mostly noise. What is the smallest snapshot that
   still lets the brain decide well?

## 6. Reflexes: perception the brain never sees

Some readings should never wait for the slow brain. If the block ahead at
foot level is air with nothing below it (a cliff) or lava, the body should
stop now, at 25 Hz, and tell the brain afterwards. That is the fast layer in
Brooks's paper (AIM-864) and tier -1 in the Mochi plan.

Question: which layer owns the reflex, the motor loop or a separate task?
What happens if the reflex says stop and the brain says forward at the same
time? Who wins, and where is that rule written?

## 7. Reading

- asyncio.to_thread: https://docs.python.org/3/library/asyncio-task.html#running-in-threads
- dataclasses (a clean shape for a snapshot): https://docs.python.org/3/library/dataclasses.html
- time.monotonic vs time.time: https://docs.python.org/3/library/time.html#time.monotonic
- Brooks 1986, sections on layers and suppression:
  https://people.csail.mit.edu/brooks/papers/AIM-864.pdf
- Probabilistic Robotics (Thrun et al.), chapter 1 only, on why real sensors
  are noisy and why "exact position" is a luxury.

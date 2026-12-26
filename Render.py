"""Snapshot -> prompt text for the brain.

Pure function: no minescript, no clock reads. `now` is passed in so tests can
control time. Rules:
  1. numbers carry their scale (14/20, not 14)
  2. relative time ("12 s ago"), never raw monotonic values
  3. abnormal things only (air when underwater, BURNING when burning)
  4. chat newer than last_seen_seq is marked NEW; Mochi's own lines show as "you"
"""
from Perception import Snapshot

_COMPASS = ["south", "south-west", "west", "north-west",
            "north", "north-east", "east", "south-east"]

FOOD_SPRINT_LIMIT = 6      # at or below this food level a player cannot sprint
MAX_AIR = 300


def facing(yaw: float) -> str:
    """Minecraft yaw: 0 = south, 90 = west, 180/-180 = north, -90 = east."""
    return _COMPASS[round((yaw % 360) / 45) % 8]


def looking(pitch: float) -> str:
    """Minecraft pitch: negative = up, positive = down."""
    if pitch <= -30:
        return "up"
    if pitch >= 30:
        return "down"
    return "ahead"


def item_name(item) -> str:
    """Accepts None, a str id, an ItemStack-like object, or a dict."""
    if item is None:
        return "empty"
    if isinstance(item, str):
        name, count = item, 1
    elif isinstance(item, dict):
        name, count = item.get("item"), item.get("count", 1)
    else:
        name, count = getattr(item, "item", None), getattr(item, "count", 1)
    if not name or name == "minecraft:air":
        return "empty"
    name = name.removeprefix("minecraft:")
    return f"{name} x{count}" if count and count > 1 else name


def _self_block(hud) -> list[str]:
    lines = ["[self]"]

    health = f"health: {round(hud.health, 1):g}/20"
    if hud.absorption:
        health += f" (+{round(hud.absorption, 1):g} absorption)"
    lines.append(health)

    if hud.food is not None:
        food = f"food: {hud.food}/20"
        if hud.food <= FOOD_SPRINT_LIMIT:
            food += " (too hungry to sprint)"
        lines.append(food)

    if hud.air is not None and hud.air < MAX_AIR:
        lines.append(f"air: {hud.air}/{MAX_AIR} (underwater)")

    if hud.burning:
        lines.append("BURNING")

    x, y, z = hud.position
    lines.append(f"position: {x:.1f}, {y:.1f}, {z:.1f}")
    lines.append(f"facing: {facing(hud.yaw)} (yaw {hud.yaw:.0f}), "
                 f"looking {looking(hud.pitch)} (pitch {hud.pitch:.0f})")

    hands = f"holding: {item_name(hud.main_hand)} | off hand: {item_name(hud.off_hand)}"
    if hud.hotbar_slot is not None:
        hands += f" | hotbar slot {hud.hotbar_slot + 1}"   # 1-9, matches key.hotbar.N
    lines.append(hands)

    if hud.xp_level is not None:
        xp = f"xp: level {hud.xp_level}"
        if hud.xp_progress is not None:
            xp += f" ({hud.xp_progress * 100:.0f}% to next)"
        lines.append(xp)

    if hud.hotbar:
        cells = []
        for i, it in enumerate(hud.hotbar):
            mark = "*" if hud.hotbar_slot == i else ""
            cells.append(f"{mark}{i + 1}:{item_name(it)}")
        lines.append("hotbar: " + "  ".join(cells) + "   (* = selected)")

    if hud.mods:
        lines.append("mods: " + ", ".join(f"{k}={v:g}" if isinstance(v, (int, float)) else f"{k}={v}"
                                          for k, v in hud.mods))
    return lines


def _chat_block(chat, last_seen_seq: int, now: float) -> list[str]:
    lines = ["[chat]"]
    if not chat:
        lines.append("(no messages)")
        return lines
    for m in chat:
        age = max(0, round(now - m.t))
        who = "you" if m.is_self else (m.sender or "[system]")
        new = "NEW " if m.seq > last_seen_seq else ""
        lines.append(f"{new}({age} s ago) {who}: {m.text}")
    return lines


def render(snapshot: Snapshot, last_seen_seq: int, now: float,
           memory: str | None = None) -> str:
    """Text the model reads each think. `memory` is the brain's working memory
    (e.g. a recalled player profile); it is not part of perception."""
    lines = _self_block(snapshot.hud)
    lines.append("")
    lines += _chat_block(snapshot.chat, last_seen_seq, now)
    if memory:
        lines += ["", "[memory]", memory]
    return "\n".join(lines)

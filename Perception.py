"""Perception types and HUD parsing for the Minecraft body.

Honesty rule: only values a human player can see on screen go in here.
Hidden values in the NBT (e.g. food saturation, exhaustion) are left out on purpose.

This file does not import minescript; the caller passes raw data in.
"""
import re
from collections import deque
from dataclasses import dataclass, field

Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class HotbarItem:
    item: str                  # "minecraft:bread"
    count: int

@dataclass(frozen=True)
class HUD:
    position: Vec3
    yaw: float
    pitch: float
    health: float
    absorption: float | None   # golden hearts
    food: int | None           # hunger bar, 0-20
    air: int | None            # bubbles, 300 = full
    burning: bool | None       # Entity.isOnFire(), flames on screen (JavaSenses)
    xp_level: int | None
    xp_progress: float | None  # xp bar fill, 0-1
    hotbar_slot: int | None    # 0-8
    main_hand: str | None      # item id, None if empty
    off_hand: str | None
    mods: tuple[tuple[str, object], ...] = ()   # mod HUD values, e.g. (("mana", 100.0),)
    hotbar: tuple[HotbarItem | None, ...] = ()  # 9 slots, index = slot 0-8, None = empty


def hotbar_from_inventory(inventory) -> tuple[HotbarItem | None, ...]:
    """player_inventory() -> the 9 hotbar slots only.

    Honest: the hotbar is always drawn on screen. Slots 9+ (the bag) are left out;
    a player only sees those after opening the inventory (an action, not perception).
    Takes anything with .item/.count/.slot (Minescript ItemStack), so tests can fake it.
    """
    slots: list[HotbarItem | None] = [None] * 9
    for stack in inventory or ():
        slot = getattr(stack, "slot", None)
        if slot is not None and 0 <= slot <= 8 and stack.item and stack.item != "minecraft:air":
            slots[slot] = HotbarItem(stack.item, stack.count)
    return tuple(slots)


@dataclass(frozen=True)
class ChatMessage:
    seq: int                   # 1, 2, 3...: "what's new since I last looked"
    t: float                   # time.monotonic() when drained
    sender: str | None         # "Nurasik12"; None for system lines
    text: str
    is_self: bool              # Mochi said it


@dataclass(frozen=True)
class Snapshot:
    t: float
    hud: HUD
    chat: tuple[ChatMessage, ...]   # a copy of the recent window, not the deque


@dataclass
class PerceptionState:
    latest: Snapshot | None = None
    chat: deque[ChatMessage] = field(default_factory=lambda: deque(maxlen=20))
    next_seq: int = 1


# player(nbt=True).nbt is a string in SNBT (Minecraft's text format), not JSON:
# unquoted keys, type suffixes like 300s / 0.0f / 0b. We only pull out single numbers.

_NUM = r'(-?[\d.]+)[bsLfd]?(?=[,}])'


def _find_number(snbt: str, key: str, cast):
    """First top-level-looking `key:<number>`. Requires '{' or ',' before the key,
    so "Health" does not match inside "SavedHealth"."""
    m = re.search(r'(?:^|[{,])' + re.escape(key) + ':' + _NUM, snbt)
    return cast(m.group(1)) if m else None


def _find_block(snbt: str, key: str) -> str | None:
    """Text of the {...} compound right after `key:` (key may be quoted). Brace-matched."""
    m = re.search(r'(?:"' + re.escape(key) + r'"|' + re.escape(key) + r'):\{', snbt)
    if not m:
        return None
    start = m.end() - 1
    depth = 0
    for i in range(start, len(snbt)):
        c = snbt[i]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return snbt[start:i + 1]
    return None


# ---------------------------------------------------------------- vanilla HUD

_VANILLA_KEYS = {
    "foodLevel": int,
    "Air": int,
    "XpLevel": int,
    "XpP": float,
    "SelectedItemSlot": int,
    "AbsorptionAmount": float,
}


def vanilla_nbt_fields(snbt: str) -> dict:
    return {k: _find_number(snbt, k, cast) for k, cast in _VANILLA_KEYS.items()}


# ---------------------------------------------------------------- mod HUD adapters
# One small function per mod, returning only what that mod DRAWS on screen.
# Add a mod here only after checking in game that the value is visible.
# Unknown mods are ignored: their NBT is mostly hidden internals.

def _ars_nouveau(snbt: str) -> dict:
    # Mana bar. VERIFY in game when exactly the bar is drawn (always, or only
    # while holding a spell book / when mana is not full).
    block = _find_block(snbt, "ars_nouveau:mana_cap")
    if block is None:
        return {}
    return {
        "mana": _find_number(block, "current", float),
        "mana_max": _find_number(block, "max", int),
    }


MOD_ADAPTERS = {
    "ars_nouveau": _ars_nouveau,
    # "lotmcraft": not added. Its NBT has sanity, depravity, entropy... check which
    # of these the mod actually shows on screen before adding any.
}


def mod_nbt_fields(snbt: str) -> tuple[tuple[str, object], ...]:
    out = {}
    for adapter in MOD_ADAPTERS.values():
        out.update(adapter(snbt))
    return tuple(sorted(out.items()))


# ---------------------------------------------------------------- self-test

if __name__ == "__main__":
    sample = ('{AbsorptionAmount:0.0f,Air:300s,Fire:-20s,Health:20.0f,SelectedItemSlot:0,'
              'XpLevel:0,XpP:0.0f,foodLevel:20,foodSaturationLevel:5.0f,'
              '"neoforge:attachments":{"ars_nouveau:mana_cap":{book_tier:0,current:100.0d,'
              'glyph:0,max:100,reserved:0.0f},"lotmcraft:entity_controlling_component":'
              '{IsControlling:0b,SavedHealth:20.0d}}}')
    print(vanilla_nbt_fields(sample))
    print(mod_nbt_fields(sample))

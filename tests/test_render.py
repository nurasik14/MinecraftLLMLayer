"""Run from the repo root:  python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Perception import HUD, ChatMessage, Snapshot, HotbarItem, hotbar_from_inventory   # noqa: E402
from Render import facing, item_name, render        # noqa: E402


def hud(**over):
    base = dict(position=(120.53, 64.0, -33.21), yaw=-135.0, pitch=10.0, health=14.0,
                absorption=0.0, food=18, air=300, burning=False, xp_level=3,
                xp_progress=0.4, hotbar_slot=0, main_hand="minecraft:stone_sword",
                off_hand=None, mods=())
    base.update(over)
    return HUD(**base)


def msg(seq, t, sender, text, is_self=False):
    return ChatMessage(seq=seq, t=t, sender=sender, text=text, is_self=is_self)


class FacingTest(unittest.TestCase):
    def test_cardinals(self):
        self.assertEqual(facing(0), "south")
        self.assertEqual(facing(90), "west")
        self.assertEqual(facing(180), "north")
        self.assertEqual(facing(-180), "north")
        self.assertEqual(facing(-90), "east")
        self.assertEqual(facing(-135), "north-east")


class ItemNameTest(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(item_name(None), "empty")
        self.assertEqual(item_name("minecraft:air"), "empty")
        self.assertEqual(item_name({"item": "minecraft:dirt", "count": 12}), "dirt x12")

        class Stack:
            item, count = "minecraft:bread", 1
        self.assertEqual(item_name(Stack()), "bread")


class RenderTest(unittest.TestCase):
    def test_scales_and_normal_values_hidden(self):
        text = render(Snapshot(t=100, hud=hud(), chat=()), last_seen_seq=0, now=100)
        self.assertIn("health: 14/20", text)
        self.assertIn("food: 18/20", text)
        self.assertIn("hotbar slot 1", text)
        self.assertNotIn("air:", text)          # full air is normal
        self.assertNotIn("BURNING", text)
        self.assertNotIn("absorption", text)
        self.assertIn("(no messages)", text)

    def test_abnormal_values_shown(self):
        h = hud(burning=True, air=120, food=5, absorption=4.0)
        text = render(Snapshot(t=100, hud=h, chat=()), last_seen_seq=0, now=100)
        self.assertIn("BURNING", text)
        self.assertIn("air: 120/300", text)
        self.assertIn("too hungry to sprint", text)
        self.assertIn("+4 absorption", text)

    def test_fractional_health_rounded(self):
        text = render(Snapshot(t=100, hud=hud(health=14.3333), chat=()), 0, 100)
        self.assertIn("health: 14.3/20", text)

    def test_hotbar_block(self):
        bar = (HotbarItem("minecraft:stone_sword", 1), None, HotbarItem("minecraft:bread", 5)) + (None,) * 6
        text = render(Snapshot(t=100, hud=hud(hotbar=bar), chat=()), 0, 100)
        self.assertIn("hotbar: *1:stone_sword  2:empty  3:bread x5", text)

    def test_no_hotbar_line_when_unknown(self):
        text = render(Snapshot(t=100, hud=hud(), chat=()), 0, 100)
        self.assertNotIn("hotbar:", text)

    def test_unknown_values_skipped(self):
        h = hud(food=None, air=None, burning=None, xp_level=None)
        text = render(Snapshot(t=100, hud=h, chat=()), last_seen_seq=0, now=100)
        self.assertNotIn("food", text)
        self.assertNotIn("xp", text)

    def test_chat_new_marking_and_age(self):
        chat = (msg(7, 60, "Nurasik12", "come here"),
                msg(8, 90, "Nurasik12", "on my way", is_self=True),
                msg(9, 98, "Nurasik12", "are you there?"))
        text = render(Snapshot(t=100, hud=hud(), chat=chat), last_seen_seq=8, now=100)
        self.assertIn("(40 s ago) Nurasik12: come here", text)
        self.assertIn("(10 s ago) you: on my way", text)
        self.assertIn("NEW (2 s ago) Nurasik12: are you there?", text)
        self.assertNotIn("NEW (40 s ago)", text)

    def test_memory_block_optional(self):
        snap = Snapshot(t=100, hud=hud(), chat=())
        self.assertNotIn("[memory]", render(snap, 0, 100))
        self.assertIn("[memory]\nYou remember Alex: helped build the farm",
                      render(snap, 0, 100, memory="You remember Alex: helped build the farm"))


class HotbarFromInventoryTest(unittest.TestCase):
    def test_only_slots_0_to_8(self):
        class S:
            def __init__(self, item, count, slot):
                self.item, self.count, self.slot = item, count, slot
        inv = [S("minecraft:bread", 5, 2), S("minecraft:dirt", 64, 9),       # 9 = bag
               S("minecraft:diamond", 3, 35), S("minecraft:stick", 1, 8)]
        bar = hotbar_from_inventory(inv)
        self.assertEqual(len(bar), 9)
        self.assertEqual(bar[2], HotbarItem("minecraft:bread", 5))
        self.assertEqual(bar[8], HotbarItem("minecraft:stick", 1))
        self.assertIsNone(bar[0])
        self.assertNotIn(HotbarItem("minecraft:dirt", 64), bar)
        self.assertEqual(hotbar_from_inventory(None), (None,) * 9)


if __name__ == "__main__":
    unittest.main()

"""Honest reads through Minescript's Java reflection.

Reflection can reach anything the client knows, including entities and blocks
behind walls. Rule for this file: every sensor returns only what is drawn on
the player's screen, and says why in its docstring.

All methods block (Minescript round-trips): call them from a worker thread.
"""
from minescript import (java_access_field, java_call_method, java_class, java_member,
                        java_null, java_release, java_to_string)


class BurnSensor:
    """Entity.isOnFire() on the client's own player.

    On the client this reads the synced "on fire" flag, the same flag that draws
    the flames on screen, so it is what a player sees. The NBT 'Fire' value is
    not: the afterburn countdown lives on the server.

    Cost: lookups happen once here. Each read() is 4 round-trips
    (player field, isOnFire call, toString, release).
    """

    def __init__(self):
        minecraft = java_class("net.minecraft.client.Minecraft")
        get_instance = java_member(minecraft, "getInstance")
        self._mc = java_call_method(java_null, get_instance)          # static call
        self._player_field = java_member(minecraft, "player")
        self._is_on_fire = java_member(java_class("net.minecraft.world.entity.Entity"),
                                       "isOnFire")

    def read(self) -> bool | None:
        # Re-read the field every time: the player object is replaced on respawn
        # and dimension change, so a cached handle would go stale.
        player = java_access_field(self._mc, self._player_field)
        if player is None:                                            # no world loaded
            return None
        result = java_call_method(player, self._is_on_fire)
        try:
            return java_to_string(result) == "true"
        finally:
            java_release(player, result)                              # or handles leak

import minescript as m
import lib_nbt as nbt
import json
import math
import os
import time

# ===== CONFIGURATION =====
SMOOTH_STEPS = 4       # steps per smooth turn
STEP_DELAY = 0.01      # smooth turn speed
TRACKING_DELAY = 0.05
# =========================

def smooth_look_coords(tx, ty, tz, steps=SMOOTH_STEPS, step_delay=STEP_DELAY):
    """Smoothly look at a set of coordinates"""
    player = m.player()
    current_yaw, current_pitch = m.player_orientation()
    px, py, pz = player.position
    eye_y = py + 1.62

    dx = tx - px
    dy = ty - eye_y
    dz = tz - pz

    target_yaw = math.degrees(math.atan2(-dx, dz))
    dist_horizontal = math.sqrt(dx*dx + dz*dz)
    target_pitch = -math.degrees(math.atan2(dy, dist_horizontal))

    yaw_diff = (target_yaw - current_yaw + 180) % 360 - 180
    pitch_diff = target_pitch - current_pitch

    pitch_diff = max(-90 - current_pitch, min(90 - current_pitch, pitch_diff))

    for i in range(1, steps + 1):
        progress = i / steps
        new_yaw = current_yaw + yaw_diff * progress
        new_pitch = current_pitch + pitch_diff * progress
        m.player_set_orientation(new_yaw, new_pitch)
        time.sleep(step_delay)

TARGET_POS = (-32, 71, -76)
RADIUS = 5  # blocks

def distance(a, b):
    return math.sqrt(
        (a[0] - b[0]) ** 2 +
        (a[1] - b[1]) ** 2 +
        (a[2] - b[2]) ** 2
    )

def get_armorstands():
    dump_path = "D:/dump.txt"

    with open(dump_path, "w", encoding="utf-8") as f:

        # Find armor stands
        all_stands = [
            e for e in m.entities(nbt=True)
            if e.type == "entity.minecraft.armor_stand"
        ]

        # Filter by distance
        nearby = []
        for a in all_stands:
            pos = (a.position[0], a.position[1], a.position[2])
            if distance(pos, TARGET_POS) <= RADIUS:
                nearby.append(a)

        # Parse NBT
        for a in nearby:
            try:
                nbt_data = nbt.parse_snbt(a.nbt)
                a.nbt_data = nbt_data
            except Exception as e:
                m.echo(f"Failed NBT parse at {a.position}: {e}")
                a.nbt_data = None

        # Dump + interact
        for a in nearby:

            # ===== LOOK AT ARMOR STAND =====
            ax, ay, az = a.position
            smooth_look_coords(ax, ay + 1.2, az)  # look slightly above base

            # ===== RIGHT CLICK =====
            m.interact_entity(a)

            # ===== LOGGING =====
            m.echo(f"Clicked ArmorStand at {a.position}")
            f.write(f"ArmorStand at {a.position}:\n")

            if a.nbt_data:
                pretty = json.dumps(a.nbt_data, indent=2)
                print(pretty)
                f.write(pretty + "\n")
            else:
                m.echo("  No NBT")
                f.write("  No NBT\n")

            m.echo("-----")
            f.write("-----\n\n")

    m.echo("Saved armor stand dump to D:/dump.txt")

get_armorstands()

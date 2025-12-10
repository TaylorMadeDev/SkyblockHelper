import minescript as m
import math
import time

# ===== CONFIGURATION =====
SMOOTH_STEPS = 4       # Steps per update (lower = more responsive)
STEP_DELAY = 0.01      # Delay between steps (affects smoothness)
TRACKING_DELAY = 0.05  # Delay between tracking updates
# =========================

def smooth_look_coords(tx, ty, tz, steps=SMOOTH_STEPS, step_delay=STEP_DELAY):
    """Smoothly look at a set of coordinates"""
    # Get player eye position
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

def track_first_zombie():
    """Continuously track the first zombie found"""
    m.echo("Tracking first zombie...")
    while True:
        try:
            # Refresh entities every loop
            zombies = [e for e in m.entities() if e.type == "entity.minecraft.zombie"]
            if not zombies:
                m.echo("No zombies found!")
                time.sleep(0.5)
                continue

            # Just pick the first zombie in the list
            zombie = zombies[0]
            zx, zy, zz = zombie.position
            zy += 1.6  # look at face/eyes

            smooth_look_coords(zx, zy, zz)
            time.sleep(TRACKING_DELAY)

        except Exception as e:
            m.echo(f"Stopped tracking: {e}")
            break


# === Example usage ===
track_first_zombie()

import minescript as m
import math
import time
from lib_nbt import parse_snbt
import lamp_utils as lamps

# ===== CONFIGURATION =====
SMOOTH_STEPS = 6
STEP_DELAY = 0.01
TRACKING_DELAY = 0.05
ARROW_SPEED = 1          # Blocks per tick (~fully charged bow)
ARROW_GRAVITY = 0.001    # Gravity per tick²
LEAD_MULTIPLIER = 0.9    # >1.0 = aim further ahead
SCAN_INTERVAL = 0.6      # seconds between full zombie scans
# =========================

POIS = [
    (-113, 73, 22),
    (-98, 72, 30),
    (-116, 72, 14),
]


def press_key(key, duration=0.05):
    """Press and release a key for a short duration."""
    m.press_key_bind(key, True)
    time.sleep(duration)
    m.press_key_bind(key, False)


def smooth_look_coords(tx, ty, tz, steps=SMOOTH_STEPS, step_delay=STEP_DELAY, press_interact=False):
    """Smoothly look at a set of coordinates, then optionally press interact."""
    player = m.player()
    current_yaw, current_pitch = m.player_orientation()
    px, py, pz = player.position
    eye_y = py + 1.62

    dx = tx - px
    dy = ty - eye_y
    dz = tz - pz

    target_yaw = math.degrees(math.atan2(-dx, dz))
    dist_horizontal = math.sqrt(dx * dx + dz * dz)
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

    if press_interact:
        press_key("key.use")


def predict_lamp_position(x, y, z):
    """Aim at the center of the lamp block with arrow drop compensation"""
    cx = x + 0.5
    cy = y + 0.5
    cz = z + 0.5

    px, py, pz = m.player().position
    eye_y = py + 1.62
    dx = cx - px
    dy = cy - eye_y
    dz = cz - pz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)

    t_est = (dist / ARROW_SPEED) * LEAD_MULTIPLIER
    cy += 0.5 * ARROW_GRAVITY * (t_est ** 2)
    return cx, cy, cz


def predict_position(entity, is_baby=False):
    """Original prediction formula you had: with a different gravity setting inside."""
    ARROW_GRAVITY = 0.01  # local override

    ex, ey, ez = entity.position
    vx, vy, vz = getattr(entity, "velocity", (0, 0, 0))

    # Aim at head
    ey += 1.6

    px, py, pz = m.player().position
    eye_y = py + 1.62
    dx = ex - px
    dy = ey - eye_y
    dz = ez - pz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)

    # Estimate travel time
    t_est = (dist / ARROW_SPEED) * LEAD_MULTIPLIER

    # Predict movement
    ex += vx * t_est
    ey += vy * t_est
    ez += vz * t_est

    # Arrow drop compensation
    ey += 0.5 * ARROW_GRAVITY * (t_est ** 2)

    return ex, ey, ez


def find_priority_zombie_cached(all_zombies):
    adults, babies = [], []

    for z in all_zombies:
        try:
            nbt = parse_snbt(z.nbt)
            chest_item = nbt["equipment"]["chest"]["id"]
            if chest_item in ("minecraft:air", "minecraft:chainmail_chestplate"):
                continue
            is_baby = (nbt.get("IsBaby", 0) == 1)
            if is_baby:
                babies.append((z, chest_item, True))
            else:
                adults.append((z, chest_item, False))
        except:
            continue

    if adults:
        diamond_adults = [a for a in adults if a[1] == "minecraft:diamond_chestplate"]
        if diamond_adults:
            return max(diamond_adults, key=lambda x: x[0].position[1])
        return max(adults, key=lambda x: x[0].position[1])

    if babies:
        diamond_babies = [b for b in babies if b[1] == "minecraft:diamond_chestplate"]
        if diamond_babies:
            return max(diamond_babies, key=lambda x: x[0].position[1])
        return max(babies, key=lambda x: x[0].position[1])

    return None, None, False


def scan_zombies_near_pois():
    zombies = []
    for pos in POIS:
        try:
            found = m.entities(nbt=True, type="entity.minecraft.zombie", position=pos, max_distance=10)
            if found:
                zombies.extend(found)
        except:
            pass
    return zombies


def track_lamps_or_zombies():
    m.echo("Tracking lamps or zombies (optimized + old prediction)...")
    last_scan = 0.0
    cached_zombies = []

    while True:
        try:
            # Lamps first
            lit_lamps = lamps.get_lamps_on()
            if lit_lamps:
                lx, ly, lz = predict_lamp_position(*lit_lamps[0])
                smooth_look_coords(lx, ly, lz, press_interact=True)
                time.sleep(TRACKING_DELAY)
                continue

            # Scan zombies periodically
            now = time.time()
            if now - last_scan >= SCAN_INTERVAL:
                cached_zombies = scan_zombies_near_pois()
                last_scan = now

            if cached_zombies:
                zombie, chest_item, is_baby = find_priority_zombie_cached(cached_zombies)
                if zombie:
                    if is_baby:
                        m.echo(f"Tracking BABY zombie with {chest_item}")
                    else:
                        m.echo(f"Tracking zombie with {chest_item}")
                    tx, ty, tz = predict_position(zombie, is_baby=is_baby)
                    smooth_look_coords(tx, ty, tz, press_interact=True)

            time.sleep(TRACKING_DELAY)

        except Exception as e:
            m.echo(f"Stopped tracking: {e}")
            break


# === Run ===
track_lamps_or_zombies()

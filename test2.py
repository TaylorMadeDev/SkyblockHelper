import minescript as m
import math
import time
import random

# ===== CONFIGURATION =====
SCAN_DELAY = 0.1        # delay after mining before next scan
SMOOTH_STEPS = 6
STEP_DELAY = 0.01
MINE_TIME = 0.5         # how long to hold attack per block
# =========================

# Region to scan (inclusive bounds)
X1, Y1, Z1 = -105, 72, -5
X2, Y2, Z2 = -111, 72, -10

# --- GRID SETUP ---
WIDTH = abs(X2 - X1) + 1
HEIGHT = abs(Z2 - Z1) + 1
grid = [[None for _ in range(HEIGHT)] for _ in range(WIDTH)]  # None=unknown, int=clue, -1=bomb

last_dug = None  # store coords waiting for clue


# === LOOKING ===
def smooth_look_coords(tx, ty, tz, steps=SMOOTH_STEPS, step_delay=STEP_DELAY):
    """Smoothly rotate view to look at coordinates."""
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


# === MINING ===
def mine_block():
    m.press_key_bind("key.attack", True)
    time.sleep(MINE_TIME)
    m.press_key_bind("key.attack", False)


def dig_cell(x, z):
    """Dig at given region-relative cell (grid coords)."""
    global last_dug
    wx = min(X1, X2) + x
    wz = min(Z1, Z2) + z
    wy = Y1
    m.echo(f"Digging cell ({x},{z}) world=({wx},{wy},{wz})")
    smooth_look_coords(wx + 0.5, wy + 0.5, wz + 0.5)
    mine_block()
    last_dug = (x, z)


# === CHAT CLUE PARSING ===
def parse_mine_clue(msg: str):
    if "MINES!" not in msg:
        return None
    if "no bomb" in msg:
        return 0
    digits = [int(s) for s in msg.split() if s.isdigit()]
    return digits[0] if digits else None


def update_grid_with_clue(x, z, clue):
    grid[x][z] = clue
    m.echo(f"Grid updated: ({x},{z}) = {clue}")


# === SOLVER ===
def neighbors(x, z):
    for dx in [-1, 0, 1]:
        for dz in [-1, 0, 1]:
            if dx == 0 and dz == 0:
                continue
            nx, nz = x + dx, z + dz
            if 0 <= nx < WIDTH and 0 <= nz < HEIGHT:
                yield nx, nz


def solve_step():
    """Simple logic: if clue==0 → all neighbors safe; 
       if (#unknown neighbors == clue) → all bombs."""
    safe_moves = []
    bomb_marks = []

    for x in range(WIDTH):
        for z in range(HEIGHT):
            val = grid[x][z]
            if val is None or val < 0:
                continue

            neighs = list(neighbors(x, z))
            unknowns = [(nx, nz) for (nx, nz) in neighs if grid[nx][nz] is None]
            bombs = sum(1 for (nx, nz) in neighs if grid[nx][nz] == -1)

            # Case: all bombs found, remaining are safe
            if bombs == val and unknowns:
                safe_moves.extend(unknowns)

            # Case: all unknowns are bombs
            if bombs + len(unknowns) == val:
                bomb_marks.extend(unknowns)

    # Apply bomb markings
    for (x, z) in bomb_marks:
        grid[x][z] = -1
        m.echo(f"Marked ({x},{z}) as BOMB")

    if safe_moves:
        return safe_moves[0]  # choose one safe move
    return None


def pick_random_unknown():
    choices = [(x, z) for x in range(WIDTH) for z in range(HEIGHT) if grid[x][z] is None]
    return random.choice(choices) if choices else None


# === MAIN LOOP ===
def run_solver():
    global last_dug
    m.echo("Starting Minesweeper solver...")

    with m.EventQueue() as event_queue:
        event_queue.register_chat_listener()

        # start with random dig
        first = pick_random_unknown()
        if first:
            dig_cell(*first)

        while True:
            event = event_queue.get()

            if event.type == m.EventType.CHAT:
                clue = parse_mine_clue(event.msg)
                if clue is not None and last_dug is not None:
                    x, z = last_dug
                    update_grid_with_clue(x, z, clue)
                    last_dug = None

                    # run solver
                    move = solve_step()
                    if not move:
                        move = pick_random_unknown()
                    if move:
                        dig_cell(*move)
                    else:
                        m.echo("Solver complete — no moves left.")
                        break


# === Run ===
run_solver()

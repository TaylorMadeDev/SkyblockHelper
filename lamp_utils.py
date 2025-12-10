import minescript as m

# List of positions
LAMP_POSITIONS = [
    (-118, 76, 9),
    (-119, 77, 12),
    (-119, 75, 15),
    (-118, 76, 19),
    (-117, 76, 22),
    (-115, 77, 25),
    (-112, 76, 28),
    (-109, 75, 30),
    (-106, 77, 31),
    (-102, 75, 32),
    (-99, 77, 32),
    (-96, 76, 31),
]

def get_lamps_on():
    """
    Returns a list of positions of lit redstone lamps
    """
    lit_lamps = []
    for (x, y, z) in LAMP_POSITIONS:
        block = m.getblock(x, y, z)
        if block.startswith("minecraft:redstone_lamp") and "lit=true" in block:
            lit_lamps.append((x, y, z))
    return lit_lamps

def echo_lamps_on():
    """
    Echo all lit redstone lamps in chat
    """
    m.echo("Checking for lit redstone lamps...")
    lit_lamps = get_lamps_on()
    if not lit_lamps:
        m.echo("No lamps are lit!")
    else:
        for (x, y, z) in lit_lamps:
            m.echo(f"Redstone lamp ON at ({x}, {y}, {z})")

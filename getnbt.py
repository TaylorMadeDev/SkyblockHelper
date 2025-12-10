import minescript as m
import json
import lib_nbt as nbt

all_zombies = [e for e in m.entities(nbt=True) if e.type == "entity.minecraft.zombie"]

# parse NBT for each zombie
for z in all_zombies:
    try:
        nbt_data = nbt.parse_snbt(z.nbt)
        z.nbt_data = nbt_data  # attach parsed NBT to entity object
    except Exception as e:
        m.echo(f"Failed to parse NBT for zombie at {z.position}: {e}")
        z.nbt_data = None


# just echo all zombies and their NBT data

for z in all_zombies:
    m.echo(f"Zombie at {z.position}:")
    if z.nbt_data:
        m.echo(json.dumps(z.nbt_data, indent=2))
    else:
        m.echo("  No NBT data")
    m.echo("-----")
    m.echo("")  # blank line between zombies

from system.lib import minescript
from minescript_plus import Inventory, Screen, Gui, Key, Client, Player, Server, World, Trading, Hud, WorldRender, Util, Keybind, Event
import os, time
import json
from datetime import datetime
import lib_nbt as lib_nbt

# Minecraft Color codes
class Color:
    BLACK = "§0"
    DARK_BLUE = "§1"
    DARK_GREEN = "§2"
    DARK_CYAN = "§3"
    DARK_RED = "§4"
    PURPLE = "§5"
    GOLD = "§6"
    GRAY = "§7"
    DARK_GRAY = "§8"
    BLUE = "§9"
    GREEN = "§a"
    CYAN = "§b"
    RED = "§c"
    MAGENTA = "§d"
    YELLOW = "§e"
    WHITE = "§f"

def print_colored(text, color=Color.WHITE):
    """Print colored text using Minecraft color codes"""
    minescript.echo(f"{color}{text}")

def container_slot_to_inventory_slot(container_slot, container_size):
    """
    Convert container slot to player inventory slot.
    
    Args:
        container_slot: Slot number in the container GUI
        container_size: Number of slots in the container
    
    Returns:
        Player inventory slot number, or None if it's a container slot
    """
    if container_slot < container_size:
        return None  # This is a container slot
    
    adjusted_slot = container_slot - container_size
    
    if adjusted_slot <= 26:
        # Main inventory: container_size to (container_size+26) -> inv 9-35
        return adjusted_slot + 9
    elif adjusted_slot <= 35:
        # Hotbar: (container_size+27) to (container_size+35) -> inv 0-8
        return adjusted_slot - 27
    
    return None

def has_claimable_items(nbt_str):
    """
    Check if an order has items ready to claim.
    
    Args:
        nbt_str: The NBT string of the item
    
    Returns:
        True if "Click to claim!" is found in the NBT, False otherwise
    """
    return "Click to claim!" in nbt_str


def find_order(order, order_type="BUY"):
    """
    Find an order in the bazaar container.
    Only checks the order display slots (rows 2-4).
    Searches for partial item name matches (case-insensitive).
    
    Args:
        order: Item name to search for (can be partial, e.g., "Turbo-Cacti" or "cacti")
        order_type: Type of order - "BUY" or "SELL" (default "BUY")
    
    Returns:
        Container slot number where the item is, or None if not found
    """
    minescript.chat("/bz")
    time.sleep(1)
    Inventory.click_slot(50)
    time.sleep(0.5)
    items = minescript.container_get_items()
    
    # Bazaar order slots: 10-16, 19-25, 28-34
    order_slots = list(range(10, 17)) + list(range(19, 26)) + list(range(28, 35))
    
    print(f"[find_order] Searching for {order_type} order of '{order}' in order slots")
    
    for item in items:
        # Only check items in the order slots
        if item.slot not in order_slots:
            continue
            
        if item.nbt is None:
            continue
        
        nbt_str = str(item.nbt)
        
        # Check for both item name and order type (BUY/SELL)
        # Use case-insensitive partial match for item name
        if order.lower() in nbt_str.lower() and order_type.upper() in nbt_str.upper():
            print_colored(f"[find_order] Found {order_type} order for '{order}' at slot {item.slot}", Color.GREEN)
            return item.slot
    
    print_colored(f"[find_order] {order_type} order for '{order}' not found in bazaar", Color.YELLOW)
    return None


def find_claimable_order(item_name, order_type="BUY"):
    """
    Find a claimable order in the bazaar container.
    Checks for "Click to claim!" in the order description.
    If the specific item is found but not claimable, searches for any claimable Turbo- items.
    
    Args:
        item_name: Item name to search for (e.g., "Turbo-Cacti")
        order_type: Type of order - "BUY" or "SELL" (default "BUY")
    
    Returns:
        Tuple of (slot_number, item_name) if found, or (None, None) if no claimable orders
    """
    items = minescript.container_get_items()
    
    # Bazaar order slots: 10-16, 19-25, 28-34
    order_slots = list(range(10, 17)) + list(range(19, 26)) + list(range(28, 35))
    
    print_colored(f"[find_claimable_order] Searching for claimable {order_type} order of '{item_name}'", Color.CYAN)
    
    # First pass: look for the specific item with claimable status
    target_found_but_not_claimable = False
    for item in items:
        if item.slot not in order_slots or item.nbt is None:
            continue
        
        nbt_str = str(item.nbt)
        
        # Check if this matches our target item and order type
        if item_name.lower() in nbt_str.lower() and order_type.upper() in nbt_str.upper():
            if has_claimable_items(nbt_str):
                print_colored(f"[find_claimable_order] Found claimable {item_name} at slot {item.slot}", Color.GREEN)
                return (item.slot, item_name)
            else:
                target_found_but_not_claimable = True
                print_colored(f"[find_claimable_order] Found {item_name} but nothing to claim", Color.YELLOW)
    
    # If we found the target but it's not claimable, search for ANY claimable Turbo- item
    if target_found_but_not_claimable:
        print_colored(f"[find_claimable_order] Searching for alternative claimable Turbo- items...", Color.CYAN)
        for item in items:
            if item.slot not in order_slots or item.nbt is None:
                continue
            
            nbt_str = str(item.nbt)
            
            # Check for any Turbo- item with claimable status
            if "turbo-" in nbt_str.lower() and order_type.upper() in nbt_str.upper():
                if has_claimable_items(nbt_str):
                    # Try to extract the item name from NBT
                    try:
                        nbt = lib_nbt.parse_snbt(item.nbt)
                        display_name = nbt.get('components', {}).get('minecraft:custom_name', '')
                        # Extract item name (simplified - you may need to parse better)
                        alternative_name = "Turbo-item"  # Fallback
                        if "Turbo-" in display_name:
                            alternative_name = display_name.split("Turbo-")[1].split()[0]
                            alternative_name = f"Turbo-{alternative_name}"
                        print_colored(f"[find_claimable_order] Found alternative claimable item '{alternative_name}' at slot {item.slot}", Color.GREEN)
                        return (item.slot, alternative_name)
                    except:
                        print_colored(f"[find_claimable_order] Found claimable Turbo- item at slot {item.slot}", Color.GREEN)
                        return (item.slot, "Turbo-item")
    
    print_colored(f"[find_claimable_order] No claimable orders found", Color.RED)
    return (None, None)

def bazaar():
    minescript.echo("§4[Bazaar] §aOpening Bazaar and searching for order...")
    manage_order_slot = 50
    minescript.chat("/bz")
    time.sleep(1)
    Inventory.click_slot(manage_order_slot)
    time.sleep(1)
    
    # Find a BUY order for Turbo-Wheat
    slot = find_order("Turbo-Cacti", order_type="BUY")
    # Or find a SELL order: slot = find_order("Turbo-Cacti", order_type="SELL")
    
    if slot is not None:
        print_colored(f"[bazaar] Found at container slot {slot}, clicking it", Color.GREEN)
        Inventory.click_slot(slot)
    else:
        print_colored("[bazaar] Item not found", Color.RED)
    
    time.sleep(1)

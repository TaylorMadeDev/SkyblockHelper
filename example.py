from system.lib import minescript
from minescript_plus import Inventory, Screen, Gui, Key, Client, Player, Server, World, Trading, Hud, WorldRender, Util, Keybind, Event
import os, time
import json
from datetime import datetime
import lib_nbt as lib_nbt
from bazaar import find_order, Color, print_colored

debug = False

def dump(obj):
    # make dump.txt with the object we give it
    with open("minescript/dump.txt", "w") as f:
        f.write(str(obj))

def get_inventory():
    inventory = minescript.player_inventory()
    return inventory

def inventory_slot_to_gui_slot(inv_slot, container_slots=54):
    """
    Convert inventory slot number to GUI slot number for open containers.
    
    Player inventory layout:
    - Hotbar: 0-8
    - Main inventory: 9-35
    - Armor: 36-39 (boots, leggings, chestplate, helmet)
    - Offhand: 40
    
    When a container is open, player inventory slots are offset:
    - Container slots: 0 to (container_slots - 1)
    - Main inventory (inv 9-35) -> GUI (container_slots) to (container_slots + 26)
    - Hotbar (inv 0-8) -> GUI (container_slots + 27) to (container_slots + 35)
    
    Common container sizes:
    - Single chest/Ender chest/Shulker: 27 slots
    - Double chest: 54 slots
    - Hopper: 5 slots
    - Dropper/Dispenser: 9 slots
    
    Args:
        inv_slot: Player inventory slot (0-40)
        container_slots: Number of slots in the container (default 54 for double chest)
    
    Returns:
        GUI slot number
    """
    if inv_slot < 0 or inv_slot > 40:
        return inv_slot  # Out of range, return as-is
    
    if inv_slot < 9:
        # Hotbar: inv 0-8 -> GUI (container_slots + 27) to (container_slots + 35)
        return container_slots + 27 + inv_slot
    elif inv_slot <= 35:
        # Main inventory: inv 9-35 -> GUI container_slots to (container_slots + 26)
        return container_slots + (inv_slot - 9)
    elif inv_slot <= 39:
        # Armor slots (36-39) - these usually don't change
        return inv_slot
    elif inv_slot == 40:
        # Offhand - usually doesn't change
        return 40
    
    return inv_slot

def gui_slot_to_inventory_slot(gui_slot, container_slots=54):
    """
    Convert GUI slot number back to inventory slot number.
    
    Args:
        gui_slot: The slot number in the GUI
        container_slots: Number of slots in the container (default 54 for double chest)
    
    Returns:
        Player inventory slot number, or None if it's a container slot
    """
    if gui_slot < container_slots:
        return None  # This is a container slot, not player inventory
    
    adjusted_slot = gui_slot - container_slots
    
    if adjusted_slot <= 26:
        # Main inventory: GUI (container_slots to container_slots+26) -> inv 9-35
        return adjusted_slot + 9
    elif adjusted_slot <= 35:
        # Hotbar: GUI (container_slots+27 to container_slots+35) -> inv 0-8
        return adjusted_slot - 27
    
    return None

def find_book(name, level, return_gui_slots=False, container_slots=54):
    """
    Find all books with a specific enchantment and level in the player's inventory.
    
    Args:
        name: Enchantment name to search for
        level: Enchantment level to match
        return_gui_slots: If True, return GUI slot numbers instead of inventory slots
        container_slots: Number of slots in the container
                        - 27 for single chest/ender chest/shulker
                        - 54 for double chest (default, used for Hypixel anvil)
                        - 5 for hopper
                        - 9 for dropper/dispenser
    
    Returns:
        List of slot numbers (inventory slots or GUI slots based on return_gui_slots)
    """
    try:
        inventory = get_inventory()
    except Exception as e:
        return []
    
    locations = []
    
    for item in inventory:
        try:
            if item.nbt is None:
                continue
            nbt = lib_nbt.parse_snbt(item.nbt)
            enchantments = nbt.get('components', {}).get('minecraft:custom_data', {}).get('enchantments', {})
            
            for ench_name, ench_level in enchantments.items():
                print(f"Checking enchantment: {ench_name} with level {ench_level}")
                if ench_name == name and ench_level == level:
                    if return_gui_slots:
                        # Convert inventory slot to GUI slot
                        gui_slot = inventory_slot_to_gui_slot(item.slot, container_slots)
                        locations.append(gui_slot)
                    else:
                        locations.append(item.slot)
                    break
        except Exception as e:
            continue
    return locations

def book_bot(enchantment_name, start_level=1, max_level=5, auto_scan=True, auto_refill=True, bazaar_item_name=None):
    """
    Auto book combining bot for Hypixel anvil.
    Finds books with specified enchantment and combines them repeatedly until max level.
    Can automatically refill from bazaar when books run out.
    
    Args:
        enchantment_name: Name of the enchantment to combine (e.g., "turbo_warts")
        start_level: Starting level to combine (default 1, ignored if auto_scan=True)
        max_level: Maximum level to upgrade to (default 5)
        auto_scan: If True, automatically scan and start from lowest level found (default True)
        auto_refill: If True, automatically buy more books from bazaar when running low (default True)
        bazaar_item_name: Name of item to search for in bazaar (default uses enchantment_name)
    """
    if bazaar_item_name is None:
        bazaar_item_name = enchantment_name
    
    print_colored(f"[BookBot] Starting bot for {enchantment_name}", Color.GREEN)
    
    # Check if inventory is full
    inventory = get_inventory()

    
    print_colored(f"[BookBot] Inventory check: {len(inventory)}/40 slots used", Color.CYAN)
    
    # Auto-scan for lowest level if enabled
    if auto_scan:
        print_colored("[BookBot] Auto-scanning for lowest level books...", Color.CYAN)
        found_level = None
        for level in range(1, max_level + 1):
            book_slots = find_book(enchantment_name, level, return_gui_slots=False)
            print(book_slots)
            if len(book_slots) >= 2:
                found_level = level
                print_colored(f"[BookBot] Found {len(book_slots)} books at level {level}", Color.GREEN)
                break
            elif len(book_slots) == 1:
                print_colored(f"[BookBot] Found 1 book at level {level} (not enough to combine)", Color.YELLOW)
        
        if found_level is None:
            print_colored("[BookBot] No combinable books found in inventory. Exiting.", Color.RED)
            return False
        
        start_level = found_level
        print_colored(f"[BookBot] Starting from level {start_level}", Color.CYAN)
    
    print_colored(f"[BookBot] Will upgrade from level {start_level} to level {max_level}", Color.CYAN)
    
    # Open anvil GUI once
    print_colored("[BookBot] Opening anvil...", Color.CYAN)
    minescript.chat("/anvil")
    time.sleep(3)  # Wait for GUI to open
    
    current_level = start_level
    
    while current_level < max_level:
        next_level = current_level + 1
        print_colored(f"\n[BookBot] ===== Upgrading Level {current_level} -> Level {next_level} =====", Color.GOLD)
        
        # Find books at current level
        book_slots = find_book(enchantment_name, current_level, return_gui_slots=False)
        
        if len(book_slots) < 2:
            print_colored(f"[BookBot] Not enough level {current_level} books found. Need at least 2, found {len(book_slots)}", Color.YELLOW)
            
            print_colored(f"[BookBot] Moving to level {next_level}...", Color.YELLOW)
            current_level += 1
            continue
        
        # Calculate number of loops needed
        num_loops = len(book_slots) // 2
        print_colored(f"[BookBot] Found {len(book_slots)} level {current_level} books. Will perform {num_loops} combining operations", Color.CYAN)
        
        # Perform combining loops for current level
        for loop_num in range(num_loops):
            print_colored(f"[BookBot] Loop {loop_num + 1}/{num_loops} (Level {current_level} -> {next_level})", Color.BLUE)
            
            # Get current book slots (inventory may have changed)
            current_book_slots = find_book(enchantment_name, current_level, return_gui_slots=False)
            
            if len(current_book_slots) < 2:
                print_colored(f"[BookBot] Not enough level {current_level} books remaining. Moving to next level.", Color.YELLOW)
                break
            
            # Convert first 2 book slots to GUI slots (anvil uses 54 container slots)
            gui_slot_1 = inventory_slot_to_gui_slot(current_book_slots[0], container_slots=54)
            gui_slot_2 = inventory_slot_to_gui_slot(current_book_slots[1], container_slots=54)
            
            print_colored(f"[BookBot] Combining books from GUI slots {gui_slot_1} and {gui_slot_2}", Color.CYAN)
            
            # Shift-click first book
            Inventory.shift_click_slot(gui_slot_1)
            time.sleep(0.2)
            
            # Shift-click second book
            Inventory.shift_click_slot(gui_slot_2)
            time.sleep(0.2)
            
            # Click the output slot (slot 22)
            print_colored(f"[BookBot] Clicking output slot 22 to get level {next_level} book", Color.CYAN)
            Inventory.click_slot(22)
            time.sleep(0.3)
            
            # Shift-click slot 13 to put the combined book back in inventory
            print_colored("[BookBot] Shift-clicking slot 13 to return book to inventory", Color.CYAN)
            Inventory.shift_click_slot(13)
            time.sleep(0.5)
        
        # Move to next level
        print_colored(f"[BookBot] Completed all level {current_level} -> {next_level} combines", Color.GREEN)
        current_level += 1
    
    print_colored(f"\n[BookBot] ===== All upgrades complete! Reached max level {max_level} =====", Color.GREEN)
    return True


def count_books(enchantment_name):
    """
    Count how many books of a specific enchantment level 1 we have.
    
    Args:
        enchantment_name: Name of the enchantment to count
    
    Returns:
        Number of level 1 books found
    """
    book_slots = find_book(enchantment_name, 1, return_gui_slots=False)
    return len(book_slots)


def check_cactus_in_bazaar():
    """Check if Turbo-Cacti is available in the bazaar and buy if found"""
    print_colored("[CactusCheck] Searching for Turbo-Cacti in bazaar...", Color.CYAN)
    
    # Search for Turbo-Cacti in bazaar
    cactus_slot = find_order("Turbo-Cacti", order_type="BUY")
    
    if cactus_slot is not None:
        print_colored(f"[CactusCheck] Found Turbo-Cacti in bazaar at slot {cactus_slot}!", Color.GREEN)
        print_colored("[CactusCheck] Right-clicking to buy...", Color.CYAN)
        # Right-click to buy
        Inventory.click_slot(cactus_slot)
        time.sleep(2)
        return True
    else:
        print_colored("[CactusCheck] No Turbo-Cacti found in bazaar", Color.YELLOW)
        return False


def auto_book_farm(enchantment_name, max_level=5, max_iterations=10, min_books=2):
    """
    Automatically farm books by repeatedly:
    1. Checking if we have enough books to start combining
    2. If not enough, buying from bazaar
    3. Running book_bot to combine books
    4. Checking bazaar for more books and repeating
    
    Args:
        enchantment_name: Name of enchantment to farm (e.g., "turbo_cactus")
        max_level: Maximum level to upgrade to (default 5)
        max_iterations: Maximum number of buy cycles (safety limit, default 10)
        min_books: Minimum number of books needed to start combining (default 2)
    """
    print_colored(f"\n[AutoFarm] Starting auto farm for {enchantment_name}...", Color.GOLD)
    
    # First, check how many books we have
    book_count = count_books(enchantment_name)
    print_colored(f"[AutoFarm] Found {book_count} level 1 books in inventory", Color.CYAN)
    
    # If we don't have enough books, buy from bazaar first
    if book_count < min_books:
        print_colored(f"[AutoFarm] Not enough books ({book_count}/{min_books} needed). Checking bazaar...", Color.YELLOW)
        minescript.chat("/bz")
        time.sleep(2)
        
        bought = check_cactus_in_bazaar()
        if not bought:
            print_colored(f"[AutoFarm] No books available in bazaar and not enough in inventory. Stopping.", Color.RED)
            Screen.close_screen()
            return
        
        Screen.close_screen()
        time.sleep(1)
        
        # Recount books after purchase
        book_count = count_books(enchantment_name)
        print_colored(f"[AutoFarm] After purchase: {book_count} level 1 books in inventory", Color.CYAN)
    
    # Now start the farming loop
    iteration = 0
    while iteration < max_iterations:
        iteration += 1
        print_colored(f"\n[AutoFarm] ===== Iteration {iteration} =====", Color.GOLD)
        
        # Run book bot
        print_colored(f"[AutoFarm] Running book_bot...", Color.CYAN)
        book_bot_success = book_bot(enchantment_name, max_level=max_level)
        
        if not book_bot_success:
            print_colored(f"[AutoFarm] book_bot failed, stopping farm", Color.RED)
            break
        
        time.sleep(1)
        
        # Check bazaar and buy if available
        print_colored(f"[AutoFarm] Checking bazaar for more books...", Color.CYAN)
        minescript.chat("/bz")
        time.sleep(2)
        
        has_books = check_cactus_in_bazaar()
        
        if not has_books:
            print_colored(f"[AutoFarm] No more books in bazaar. Farm complete!", Color.GREEN)
            Screen.close_screen()
            time.sleep(1)
            break
        
        # Close bazaar and wait before next iteration
        print_colored("[AutoFarm] Closing bazaar, waiting before next cycle...", Color.CYAN)
        Screen.close_screen()
        time.sleep(2)
    
    print_colored(f"\n[AutoFarm] ===== Farm complete after {iteration} iteration(s) =====", Color.GREEN)


# Auto farm turbo_cactus books
auto_book_farm("turbo_cactus", max_level=5)


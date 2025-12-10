import threading
import time
from typing import Dict, Optional

from bazaar import find_order, find_claimable_order, Color, print_colored
from minescript_plus import Inventory, Screen
from system.lib import minescript
import lib_nbt as lib_nbt

_stop_event = threading.Event()
_bot_thread: Optional[threading.Thread] = None
_current_config: Dict = {}

# Default container size for Hypixel anvil GUI
CONTAINER_SLOTS = 54


def _log(message: str, color: str = Color.CYAN) -> None:
    print_colored(f"[BookBot] {message}", color)


def is_running() -> bool:
    return _bot_thread is not None and _bot_thread.is_alive()


def start_bot(config: Dict) -> bool:
    """Start the bot using a background thread."""
    global _bot_thread, _current_config

    if is_running():
        _log("Bot is already running. Stop it first.", Color.YELLOW)
        return False

    _stop_event.clear()
    _current_config = config
    _bot_thread = threading.Thread(target=_run_bot, args=(config,), daemon=True)
    _bot_thread.start()
    _log("Bot started from GUI", Color.GREEN)
    return True


def stop_bot() -> None:
    """Signal the running bot to stop."""
    if not is_running():
        _log("Bot is not running.", Color.YELLOW)
        return

    _log("Stopping bot...", Color.YELLOW)
    _stop_event.set()


def _run_bot(config: Dict) -> None:
    """Wrapper that executes the auto farm flow and cleans up state."""
    global _bot_thread
    try:
        preset_name = config.get("preset", "Cactus")
        enchantment = config.get("enchant") or config.get("enchantment")
        bazaar_item = config.get("bazaar_item") or config.get("bazaar") or enchantment
        max_level = int(config.get("max_level", 5))
        auto_scan = bool(config.get("auto_scan", True))
        auto_refill = bool(config.get("auto_refill", True))

        if not enchantment:
            _log(f"Missing enchantment for preset {preset_name}", Color.RED)
            return

        auto_book_farm(
            enchantment_name=enchantment,
            bazaar_item_name=bazaar_item,
            max_level=max_level,
            auto_scan=auto_scan,
            auto_refill=auto_refill,
            max_iterations=config.get("max_iterations", 10),
            min_books=config.get("min_books", 2),
        )
    except Exception as exc:
        _log(f"Bot crashed: {exc}", Color.RED)
    finally:
        _bot_thread = None
        _stop_event.clear()
        _log("Bot stopped", Color.YELLOW)


def _sleep(seconds: float, step: float = 0.1) -> bool:
    """Sleep in small steps; return True if stop was requested."""
    end = time.time() + seconds
    while time.time() < end:
        if _stop_event.is_set():
            return True
        time.sleep(min(step, end - time.time()))
    return False


def get_inventory():
    try:
        return minescript.player_inventory()
    except Exception:
        return []


def inventory_slot_to_gui_slot(inv_slot: int, container_slots: int = CONTAINER_SLOTS) -> int:
    if inv_slot < 0 or inv_slot > 40:
        return inv_slot
    if inv_slot < 9:
        return container_slots + 27 + inv_slot
    if inv_slot <= 35:
        return container_slots + (inv_slot - 9)
    return inv_slot


def gui_slot_to_inventory_slot(gui_slot: int, container_slots: int = CONTAINER_SLOTS) -> Optional[int]:
    if gui_slot < container_slots:
        return None
    adjusted_slot = gui_slot - container_slots
    if adjusted_slot <= 26:
        return adjusted_slot + 9
    if adjusted_slot <= 35:
        return adjusted_slot - 27
    return None


def find_book(name: str, level: int, return_gui_slots: bool = False, container_slots: int = CONTAINER_SLOTS):
    try:
        inventory = get_inventory()
    except Exception:
        return []

    locations = []
    for item in inventory:
        if _stop_event.is_set():
            break
        try:
            if item.nbt is None:
                continue
            nbt = lib_nbt.parse_snbt(item.nbt)
            enchantments = nbt.get("components", {}).get("minecraft:custom_data", {}).get("enchantments", {})
            for ench_name, ench_level in enchantments.items():
                if ench_name == name and ench_level == level:
                    if return_gui_slots:
                        gui_slot = inventory_slot_to_gui_slot(item.slot, container_slots)
                        locations.append(gui_slot)
                    else:
                        locations.append(item.slot)
                    break
        except Exception:
            continue
    return locations


def book_bot(
    enchantment_name: str,
    start_level: int = 1,
    max_level: int = 5,
    auto_scan: bool = True,
    auto_refill: bool = True,
    bazaar_item_name: Optional[str] = None,
):
    if _stop_event.is_set():
        return False

    if bazaar_item_name is None:
        bazaar_item_name = enchantment_name

    _log(f"Starting bot for {enchantment_name}", Color.GREEN)

    inventory = get_inventory()
    _log(f"Inventory check: {len(inventory)}/40 slots used", Color.CYAN)

    if auto_scan:
        _log("Auto-scanning for lowest level books...", Color.CYAN)
        found_level = None
        for level in range(1, max_level + 1):
            if _stop_event.is_set():
                return False
            book_slots = find_book(enchantment_name, level, return_gui_slots=False)
            if len(book_slots) >= 2:
                found_level = level
                _log(f"Found {len(book_slots)} books at level {level}", Color.GREEN)
                break
            elif len(book_slots) == 1:
                _log(f"Found 1 book at level {level} (not enough)", Color.YELLOW)

        if found_level is None:
            _log("No combinable books found in inventory.", Color.RED)
            return False

        start_level = found_level
        _log(f"Starting from level {start_level}", Color.CYAN)

    _log(f"Will upgrade from level {start_level} to level {max_level}", Color.CYAN)

    minescript.chat("/anvil")
    if _sleep(0.5):
        return False

    current_level = start_level
    while current_level < max_level and not _stop_event.is_set():
        next_level = current_level + 1
        _log(f"Level {current_level} -> {next_level}", Color.GOLD)

        book_slots = find_book(enchantment_name, current_level, return_gui_slots=False)
        if len(book_slots) < 2:
            _log(f"Need 2 books at level {current_level}, found {len(book_slots)}", Color.YELLOW)
            current_level += 1
            continue

        num_loops = len(book_slots) // 2
        _log(f"Found {len(book_slots)} level {current_level} books. Runs: {num_loops}", Color.CYAN)

        for loop_num in range(num_loops):
            if _stop_event.is_set():
                return False

            _log(f"Combine {loop_num + 1}/{num_loops}", Color.BLUE)
            current_book_slots = find_book(enchantment_name, current_level, return_gui_slots=False)
            if len(current_book_slots) < 2:
                _log(f"Not enough level {current_level} books remaining", Color.YELLOW)
                break

            gui_slot_1 = inventory_slot_to_gui_slot(current_book_slots[0], container_slots=CONTAINER_SLOTS)
            gui_slot_2 = inventory_slot_to_gui_slot(current_book_slots[1], container_slots=CONTAINER_SLOTS)

            Inventory.shift_click_slot(gui_slot_1)
            if _sleep(0.2):
                return False
            Inventory.shift_click_slot(gui_slot_2)
            if _sleep(0.2):
                return False

            _log("Clicking output slot 22", Color.CYAN)
            Inventory.click_slot(22)
            if _sleep(0.3):
                return False

            _log("Returning combined book (slot 13)", Color.CYAN)
            Inventory.shift_click_slot(13)
            if _sleep(0.5):
                return False

        _log(f"Completed level {current_level} -> {next_level}", Color.GREEN)
        current_level += 1

    _log(f"All upgrades complete. Reached level {max_level}", Color.GREEN)
    return True


def count_books(enchantment_name: str) -> int:
    return len(find_book(enchantment_name, 1, return_gui_slots=False))


def check_bazaar_for_item(item_name: str) -> bool:
    """
    Check bazaar for claimable items and purchase if found.
    Returns True if a claimable order was found and clicked, False otherwise.
    """
    _log(f"Searching for claimable {item_name} in bazaar...", Color.CYAN)
    
    # Open manage orders screen (should already be open from /bz)
    Inventory.click_slot(50)
    if _sleep(0.5):
        return False
    
    # Find a claimable order
    slot, found_item = find_claimable_order(item_name, order_type="BUY")
    
    if slot is not None:
        _log(f"Found claimable order at slot {slot}", Color.GREEN)
        Inventory.click_slot(slot)
        _sleep(1)
        return True
    
    _log(f"No claimable orders found", Color.YELLOW)
    return False


def auto_book_farm(
    enchantment_name: str,
    bazaar_item_name: str,
    max_level: int = 5,
    auto_scan: bool = True,
    auto_refill: bool = True,
    max_iterations: int = 10,
    min_books: int = 2,
):
    _log(f"Auto farm for {enchantment_name}", Color.GOLD)

    book_count = count_books(enchantment_name)
    _log(f"Found {book_count} level 1 books", Color.CYAN)

    if auto_refill and book_count < min_books:
        _log(f"Not enough books ({book_count}/{min_books}). Checking bazaar...", Color.YELLOW)
        minescript.chat("/bz")
        if _sleep(.5):
            return
        bought = check_bazaar_for_item(bazaar_item_name)
        Screen.close_screen()
        if _sleep(.5):
            return

        if not bought:
            _log("No books available in bazaar. Stopping.", Color.RED)
            return
        book_count = count_books(enchantment_name)
        _log(f"After purchase: {book_count} books", Color.CYAN)

    iteration = 0
    while iteration < max_iterations and not _stop_event.is_set():
        iteration += 1
        _log(f"Iteration {iteration}", Color.GOLD)

        success = book_bot(
            enchantment_name,
            max_level=max_level,
            auto_scan=auto_scan,
            auto_refill=auto_refill,
            bazaar_item_name=bazaar_item_name,
        )

        if not success or _stop_event.is_set():
            return

        if not auto_refill:
            _log("Auto-refill disabled; stopping after first run.", Color.YELLOW)
            return

        _log("Checking bazaar for more books...", Color.CYAN)
        minescript.chat("/bz")
        if _sleep(.5):
            return
        has_books = check_bazaar_for_item(bazaar_item_name)
        Screen.close_screen()
        if _sleep(.5):
            return

        if not has_books:
            _log("No more books in bazaar. Farm complete!", Color.GREEN)
            return

        _log("Waiting before next cycle...", Color.CYAN)
        if _sleep(.5):
            return

    _log(f"Farm complete after {iteration} iteration(s)", Color.GREEN)


__all__ = [
    "start_bot",
    "stop_bot",
    "is_running",
    "book_bot",
    "auto_book_farm",
]

from system.lib import minescript
from minescript_plus import Inventory, Screen, Gui, Key, Client, Player, Server, World, Trading, Hud, WorldRender, Util, Keybind, Event
import time
import lib_nbt as lib_nbt
import requests

# API_KEY = "0d137c17-f5c8-4ed7-8269-b753c74449dc"
# url = f"https://api.hypixel.net/v2/skyblock/bazaar?key={API_KEY}"

# resp = requests.get(url).json()
# cookie_data = resp["products"].get("BOOSTER_COOKIE")

# if cookie_data:
#     quick = cookie_data.get("quick_status", {})
#     buy_price = quick.get("buyPrice")
#     sell_price = quick.get("sellPrice")
#     print("Booster Cookie prices — Buy:", buy_price, "Sell:", sell_price)
# else:
#     print("BOOSTER_COOKIE data not found.")
    
def wait_for_screen(name: str, timeout: float = 8.0, poll: float = 0.1) -> bool:
    """Return True if `name` is contained in the current screen name within timeout."""
    end = time.time() + timeout
    while time.time() < end:
        scr = minescript.screen_name() or ""
        if name.lower() in scr.lower():
            return True
        time.sleep(poll)
    return False

def buy_order(item, quantity):
    item_name = item
    item_slots = list(range(11, 15)) + list(range(20, 24)) + list(range(29, 33)) + list(range(38, 42))

    minescript.chat("/bz")
    if not wait_for_screen("Bazaar"):
        print("Failed to open Bazaar in time.")
        return
    Inventory.click_slot(45)  # Click the search bar
    Set_Sign_Text(item)

    if not wait_for_screen("Bazaar"):
        print("Failed to open Bazaar in time after search.")
        return
    
    items = minescript.container_get_items()
    for item in items:
        if item.slot not in item_slots:
            continue
        
        if item.nbt is None:
            continue

        print(item)
        nbt_data = lib_nbt.parse_snbt(str(item.nbt))
        display_name = nbt_data.get('components', {}).get('minecraft:custom_name', '')
        # Get the text from the first entry in 'extra'
        if 'extra' in display_name and len(display_name['extra']) > 0:
            text = display_name['extra'][0].get('text', '')
            print("Item text:", text)
            # Exact match (case-insensitive)
            if text.lower() == item_name.lower():
                print(f"Found exact match for '{item_name}' at slot {item.slot}")
                Inventory.click_slot(item.slot)
                break  # Exit loop once found

    if not wait_for_screen(item_name):
        print("Failed to open Buy Orders screen in time.")
        return
    print("Placing buy order for", quantity, item_name)

    time.sleep(0.5)
    Inventory.click_slot(15)  # Click the buy button

    if not wait_for_screen("How many do you want?"):
        print("Failed to open Set Buy Order screen in time.")
        return
    Inventory.click_slot(16)  # Click the quantity input
    Set_Sign_Text(str(quantity))
    if not wait_for_screen("How much do you want to pay?"):
        print("Failed to open Set Buy Order screen in time after quantity input.")
        return
    Inventory.click_slot(12)  # Top order +0.1
    if not wait_for_screen("Confirm Buy Order"):
        print("Failed to open Confirm Buy Order screen in time.")
        return
    Inventory.click_slot(13)  # Confirm buy order


            



    # print(items)
        
        


    

def Set_Sign_Text(item):
    """Set the text of a sign currently being edited."""
    World.set_sign_text(
             [f"{item}",
              "",
              "",
              ""],

              int(minescript.player_position()[0]),
              int(minescript.player_position()[1] - 6.0),
              int(minescript.player_position()[2]),
          ) 

buy_order("Rotten Flesh", 10)

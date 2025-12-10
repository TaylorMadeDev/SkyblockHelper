from system.lib import minescript
from minescript_plus import Inventory, Screen, Gui, Key, Client, Player, Server, World, Trading, Hud, WorldRender, Util, Keybind, Event
import os, time
import json
from datetime import datetime
import lib_nbt as lib_nbt
from bazaar import find_order, Color, print_colored
import tkinter as tk



Hud.add_text("Bruh", 10, 10, (255,255,255))

time.sleep(2)

#create a window
root = tk.Tk()
root.title("Test Window")
root.geometry("300x200")
#add a label
label = tk.Label(root, text="This is a test window")
label.pack(pady=20)
#run the window loop
root.mainloop()

import tkinter as tk
from tkinter import ttk
import threading
from pynput import keyboard
import os
import json

# Import custom components
from gui_components.colors import Colors
from gui_components.custom_widgets import CustomScrollbar, AnimatedButton, ModuleCard
from gui_components.module_windows import MODULE_WINDOWS, BookBotWindow, BazaarWindow
from modules import bookbot

class SpaceThemeUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("SkyBlock Helper")
        self.root.geometry("950x900")
        
        # Remove window border and title bar
        self.root.overrideredirect(True)
        
        # Configure window
        self.root.configure(bg=Colors.BG)
        self.root.attributes('-topmost', True)
        
        # Track visibility state
        self.is_visible = True
        
        # Colors
        self.colors = Colors
        
        # Config file path
        self.config_file = os.path.join(os.path.dirname(__file__), "bookbot_config.json")
        
        # Bot active state
        self.bot_active = False
        self.bookbot_card = None
        
        # Start keyboard listener for tilde key
        self.setup_hotkey()
        
        # Create main layout
        self.create_layout()
        
        # Fade in animation
        self.root.attributes('-alpha', 0.0)
        self.fade_in()
        
    def setup_hotkey(self):
        """Setup global hotkey listener for tilde key"""
        def on_press(key):
            try:
                if hasattr(key, 'char') and key.char == '`':
                    self.toggle_visibility()
            except AttributeError:
                pass
        
        listener = keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()
    
    def toggle_visibility(self):
        """Toggle window visibility with fade animation"""
        if self.is_visible:
            self.fade_out_toggle()
        else:
            self.root.deiconify()
            self.fade_in()
            self.is_visible = True
    
    def fade_in(self, alpha=0.0):
        """Fade in animation"""
        if alpha < 1.0:
            alpha = min(1.0, alpha + 0.15)
            self.root.attributes('-alpha', alpha)
            self.root.after(20, lambda: self.fade_in(alpha))
    
    def fade_out_toggle(self, alpha=1.0):
        """Fade out animation for toggle"""
        if alpha > 0:
            alpha = max(0.0, alpha - 0.15)
            self.root.attributes('-alpha', alpha)
            self.root.after(20, lambda: self.fade_out_toggle(alpha))
        else:
            self.root.withdraw()
            self.is_visible = False
            self.root.attributes('-alpha', 1.0)
    
    def start_move(self, event):
        """Start dragging window"""
        self.x = event.x
        self.y = event.y
    
    def do_move(self, event):
        """Handle window dragging"""
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{x}+{y}")
    
    def create_layout(self):
        """Create the main layout"""
        # Main container with border
        main_frame = tk.Frame(
            self.root,
            bg=self.colors.BG,
            highlightthickness=2,
            highlightbackground=self.colors.BORDER
        )
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left sidebar
        self.create_sidebar(main_frame)
        
        # Right content area
        content_frame = tk.Frame(main_frame, bg=self.colors.BG)
        content_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Top navbar
        self.create_navbar(content_frame)
        
        # Modules grid
        self.create_modules_grid(content_frame)
        
    def create_sidebar(self, parent):
        """Create left sidebar with settings button"""
        sidebar = tk.Frame(parent, bg=self.colors.SIDEBAR, width=70)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)
        
        # Logo/Title at top
        logo_frame = tk.Frame(sidebar, bg=self.colors.SIDEBAR)
        logo_frame.pack(pady=20)
        
        logo_label = tk.Label(
            logo_frame,
            text="✨",
            font=("Segoe UI", 24),
            bg=self.colors.SIDEBAR,
            fg=self.colors.ACCENT,
            cursor="hand2"
        )
        logo_label.pack()
        
        # Pulse animation for logo
        def pulse_logo(scale=1.0, increasing=True):
            if increasing:
                scale += 0.05
                if scale >= 1.2:
                    increasing = False
            else:
                scale -= 0.05
                if scale <= 1.0:
                    increasing = True
            
            size = int(24 * scale)
            logo_label.config(font=("Segoe UI", size))
            self.root.after(50, lambda: pulse_logo(scale, increasing))
        
        pulse_logo()
        
        # Spacer
        tk.Frame(sidebar, bg=self.colors.SIDEBAR).pack(expand=True)
        
        # Settings button at bottom
        settings_btn = tk.Button(
            sidebar,
            text="⚙️",
            font=("Segoe UI", 20),
            bg=self.colors.SIDEBAR,
            fg=self.colors.TEXT_SECONDARY,
            activebackground=self.colors.BG_SECONDARY,
            activeforeground=self.colors.ACCENT,
            relief=tk.FLAT,
            borderwidth=0,
            cursor="hand2",
            command=self.open_settings,
            width=3,
            height=2
        )
        settings_btn.pack(pady=20)
        
        # Rotate animation on hover
        def on_enter(e):
            settings_btn.config(fg=self.colors.ACCENT)
        
        def on_leave(e):
            settings_btn.config(fg=self.colors.TEXT_SECONDARY)
        
        settings_btn.bind("<Enter>", on_enter)
        settings_btn.bind("<Leave>", on_leave)
    
    def create_navbar(self, parent):
        """Create top navbar - draggable title bar"""
        navbar = tk.Frame(parent, bg=self.colors.BG, height=80, cursor="fleur")
        navbar.pack(fill=tk.X, padx=20, pady=(20, 10))
        navbar.pack_propagate(False)
        
        # Make navbar draggable
        navbar.bind('<Button-1>', self.start_move)
        navbar.bind('<B1-Motion>', self.do_move)
        
        # Title on left
        title_frame = tk.Frame(navbar, bg=self.colors.BG, cursor="fleur")
        title_frame.pack(side=tk.LEFT)
        title_frame.bind('<Button-1>', self.start_move)
        title_frame.bind('<B1-Motion>', self.do_move)
        
        title_label = tk.Label(
            title_frame,
            text="BookBot",
            font=("Segoe UI", 20, "bold"),
            bg=self.colors.BG,
            fg=self.colors.TEXT,
            cursor="fleur"
        )
        title_label.pack(anchor=tk.W)
        title_label.bind('<Button-1>', self.start_move)
        title_label.bind('<B1-Motion>', self.do_move)
        
        subtitle_label = tk.Label(
            title_frame,
            text="Press ` to toggle visibility",
            font=("Segoe UI", 9),
            bg=self.colors.BG,
            fg=self.colors.TEXT_SECONDARY,
            cursor="fleur"
        )
        subtitle_label.pack(anchor=tk.W)
        subtitle_label.bind('<Button-1>', self.start_move)
        subtitle_label.bind('<B1-Motion>', self.do_move)
    

    
    def create_modules_grid(self, parent):
        """Create grid of module cards with custom scrollbar"""
        # Container for canvas and scrollbar
        container = tk.Frame(parent, bg=self.colors.BG)
        container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Custom scrollbar
        scrollbar = CustomScrollbar(container, self.colors)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        
        # Canvas for scrolling
        canvas = tk.Canvas(
            container,
            bg=self.colors.BG,
            highlightthickness=0
        )
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Modules frame
        self.modules_frame = tk.Frame(canvas, bg=self.colors.BG)
        
        canvas_window = canvas.create_window((0, 0), window=self.modules_frame, anchor="nw")
        
        # Configure scrolling
        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            # Center the frame if it's narrower than canvas
            canvas_width = event.width
            frame_width = self.modules_frame.winfo_reqwidth()
            if frame_width < canvas_width:
                canvas.coords(canvas_window, (canvas_width - frame_width) // 2, 0)
        
        self.modules_frame.bind("<Configure>", on_configure)
        canvas.bind("<Configure>", on_configure)
        
        # Mouse wheel scrolling
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        # Link scrollbar to canvas
        canvas.configure(yscrollcommand=scrollbar.set_thumb)
        scrollbar.bind("<Button-1>", lambda e: self.scroll_start(e, canvas, scrollbar))
        scrollbar.bind("<B1-Motion>", lambda e: self.scroll_move(e, canvas, scrollbar))
        
        # Define only BookBot module
        icon_dir = os.path.join(os.path.dirname(__file__), "gui_assets", "icons")
        
        self.modules = [
            {
                "id": "book_combiner",
                "name": "BookBot",
                "icon": "📚",
                "icon_path": os.path.join(icon_dir, "book_icon.png"),
                "desc": "Auto-combine enchanted books with presets",
                "command": lambda: self.open_module('book_combiner')
            },
        ]
        
        # Create single centered module card
        self.module_cards = []
        for module in self.modules:
            card = ModuleCard(
                self.modules_frame,
                module,
                self.colors,
                left_click=lambda m=module: self.start_bot_directly(m['id']),
                right_click=lambda m=module: self.open_module(m['id'])
            )
            card.pack(pady=50)
            self.module_cards.append(card)
            
            # Store reference to bookbot card
            if module['id'] == 'book_combiner':
                self.bookbot_card = card
    
    def scroll_start(self, event, canvas, scrollbar):
        """Start scrollbar dragging"""
        self.scroll_y = event.y
    
    def scroll_move(self, event, canvas, scrollbar):
        """Handle scrollbar dragging"""
        delta = event.y - self.scroll_y
        canvas_height = scrollbar.winfo_height()
        scroll_region = canvas.bbox("all")
        
        if scroll_region:
            content_height = scroll_region[3] - scroll_region[1]
            if content_height > canvas.winfo_height():
                move_fraction = delta / canvas_height
                canvas.yview_moveto(canvas.yview()[0] + move_fraction)
                self.scroll_y = event.y
    

    
    def start_bot_directly(self, module_id):
        """Start or stop the bot using the saved config (left-click)"""
        if module_id != 'book_combiner':
            return

        config = self.load_config()
        resolved_config = BookBotWindow.resolve_config(config)

        if bookbot.is_running():
            bookbot.stop_bot()
            self.bot_active = False
            print("[GUI] Bot deactivated")
        else:
            started = bookbot.start_bot(resolved_config)
            self.bot_active = started
            print("[GUI] Bot activated" if started else "[GUI] Bot failed to start")

        if self.bookbot_card:
            self.bookbot_card.set_active(self.bot_active)
    
    def open_module(self, module_id):
        """Open module configuration window (right-click)"""
        if module_id in MODULE_WINDOWS:
            window_class = MODULE_WINDOWS[module_id]
            config = self.load_config()
            window = window_class(self.root, self.colors, config, self.save_config)
        else:
            print(f"Opening {module_id} module (not yet implemented)")
    
    def load_config(self):
        """Load configuration from JSON file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        # Default config
        return {
            "preset": "Cactus",
            "max_level": 5,
            "auto_scan": True,
            "auto_refill": True
        }
    
    def save_config(self, config):
        """Save configuration to JSON file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def open_settings(self):
        """Open settings window"""
        print("Opening Settings...")
    
    def run(self):
        """Start the GUI"""
        self.root.mainloop()


if __name__ == "__main__":
    app = SpaceThemeUI()
    app.run()

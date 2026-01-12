from PIL import Image, ImageTk, ImageDraw, ImageFont
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import time
import os
import datetime
import json
from pathlib import Path
import random
from io import BytesIO

# Try to import stable diffusion, but provide fallback
try:
    from stable_diffusion_cpp import StableDiffusion
    SD_AVAILABLE = True
except ImportError:
    SD_AVAILABLE = False
    print("Warning: stable_diffusion_cpp not available. Running in demo mode.")

# Configuration
APP_VERSION = "1.0.2"
DEFAULT_MODEL = "stable-diffusion-v1-5-pruned-emaonly-Q4_0.gguf"
IMAGE_DIR = "generated_images"
CONFIG_FILE = "config.json"

# Constants
THEME_COLORS = {
    'bg_dark': '#0f0f0f',
    'bg_medium': '#1e1e1e',
    'bg_light': '#2b2b2b',
    'primary': '#4a6fa5',
    'primary_hover': '#5a8ac5',
    'text': '#ffffff',
    'text_secondary': '#cccccc',
    'success': '#4a8a5a',
    'warning': '#8a7a4a',
    'error': '#8a4a5a'
}


class RoundedButton(tk.Canvas):
    """Modern rounded button with hover effects"""
    def __init__(self, parent, text, command, width=120, height=40, 
                 bg_color=THEME_COLORS['primary'], 
                 hover_color=THEME_COLORS['primary_hover'], 
                 text_color="white"):
        super().__init__(parent, width=width, height=height, 
                        highlightthickness=0, bg=parent.cget("bg"))
        
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        
        # Create rounded rectangle
        self.rect = self._create_rounded_rect(0, 0, width, height, 10, fill=bg_color)
        
        # Add text
        self.text_id = self.create_text(width//2, height//2, text=text, 
                                       fill=text_color, font=('Arial', 10, 'bold'))
        
        # Bind events
        self.bind("<Enter>", self._on_hover)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
    
    def _create_rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        """Create a rounded rectangle"""
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def _on_hover(self, event):
        self.itemconfig(self.rect, fill=self.hover_color)
    
    def _on_leave(self, event):
        self.itemconfig(self.rect, fill=self.bg_color)
    
    def _on_click(self, event):
        self.command()


class ModernInput(tk.Frame):
    """Modern text input field"""
    def __init__(self, parent, placeholder="", width=30, height=35, **kwargs):
        super().__init__(parent, bg=THEME_COLORS['bg_medium'])
        
        self.placeholder = placeholder
        self.has_focus = False
        
        # Inner frame
        inner_frame = tk.Frame(self, bg=THEME_COLORS['bg_light'], height=height)
        inner_frame.pack(fill='x', padx=1, pady=1)
        inner_frame.pack_propagate(False)
        
        # Entry widget
        self.entry = tk.Entry(inner_frame, bg=THEME_COLORS['bg_light'], 
                             fg=THEME_COLORS['text_secondary'], 
                             insertbackground=THEME_COLORS['text_secondary'], 
                             bd=0, **kwargs)
        self.entry.pack(fill='both', expand=True, padx=10)
        
        # Placeholder
        self.placeholder_label = tk.Label(inner_frame, text=placeholder, 
                                         bg=THEME_COLORS['bg_light'], 
                                         fg='#666666')
        self.placeholder_label.place(relx=0.02, rely=0.5, anchor='w')
        
        # Bind events
        self.entry.bind('<FocusIn>', self._on_focus_in)
        self.entry.bind('<FocusOut>', self._on_focus_out)
        self.entry.bind('<KeyRelease>', self._on_key_release)
        
        # Track text variable if provided
        if 'textvariable' in kwargs:
            self.text_var = kwargs['textvariable']
            self.text_var.trace('w', self._on_text_change)
    
    def _on_focus_in(self, event):
        self.has_focus = True
        self.configure(bg=THEME_COLORS['primary'])
        self.placeholder_label.place_forget()
    
    def _on_focus_out(self, event):
        self.has_focus = False
        self.configure(bg=THEME_COLORS['bg_medium'])
        if not self.entry.get():
            self.placeholder_label.place(relx=0.02, rely=0.5, anchor='w')
    
    def _on_key_release(self, event):
        if self.entry.get():
            self.placeholder_label.place_forget()
    
    def _on_text_change(self, *args):
        if self.text_var.get():
            self.placeholder_label.place_forget()
        elif not self.has_focus:
            self.placeholder_label.place(relx=0.02, rely=0.5, anchor='w')
    
    def get(self):
        return self.entry.get()
    
    def insert(self, index, text):
        self.entry.insert(index, text)
        self.placeholder_label.place_forget()


class ImageGeneratorApp:
    """Main application class for image generation"""
    def __init__(self, root):
        self.root = root
        self.root.title(f"Image Generator v{APP_VERSION}")
        self.root.geometry("1300x750")
        self.root.configure(bg=THEME_COLORS['bg_dark'])
        
        # Set icon if available
        self._set_window_icon()
        
        # Initialize variables
        self.sd_model = None
        self.is_generating = False
        self.current_image = None
        self.photo_reference = None  # Keep reference to prevent garbage collection
        self.notification_window = None
        
        # Create required directories
        self._create_directories()
        
        # Load configuration
        self.config = self._load_config()
        
        # Setup styles and UI
        self._setup_styles()
        self._setup_ui()
        
        # Load model if available
        if SD_AVAILABLE:
            self._load_model()
        else:
            self._show_demo_mode_warning()
        
        # Load gallery
        self._load_gallery()
        
        # Center window
        self._center_window()
    
    def _set_window_icon(self):
        """Set window icon if available"""
        icon_paths = ['icon.ico', 'icon.png']
        for path in icon_paths:
            if os.path.exists(path):
                try:
                    self.root.iconbitmap(default=path)
                    break
                except:
                    try:
                        img = tk.PhotoImage(file=path)
                        self.root.iconphoto(True, img)
                        break
                    except:
                        pass
    
    def _create_directories(self):
        """Create required directories"""
        os.makedirs(IMAGE_DIR, exist_ok=True)
        os.makedirs("models", exist_ok=True)
    
    def _center_window(self):
        """Center window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _load_config(self):
        """Load configuration from file"""
        default_config = {
            "width": 512,
            "height": 512,
            "steps": 20,
            "cfg_scale": 7.5,
            "seed": -1,
            "batch_size": 1,
            "n_threads": 8,
            "model_path": self._find_model(),
            "auto_save": True,
            "show_notifications": True,
            "theme": "dark"
        }
        
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    default_config.update(loaded_config)
            except Exception as e:
                print(f"Error loading config: {e}")
        
        return default_config
    
    def _save_config(self):
        """Save configuration to file"""
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def _find_model(self):
        """Find model file in common locations"""
        search_paths = [
            os.path.join("models", DEFAULT_MODEL),
            os.path.join(".", DEFAULT_MODEL),
            os.path.join("model", DEFAULT_MODEL),
            DEFAULT_MODEL
        ]
        
        for path in search_paths:
            if os.path.exists(path):
                return os.path.abspath(path)
        return ""
    
    def _setup_styles(self):
        """Setup ttk styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure notebook style
        style.configure('TNotebook', background=THEME_COLORS['bg_dark'], borderwidth=0)
        style.configure('TNotebook.Tab', 
                       background=THEME_COLORS['bg_medium'],
                       foreground=THEME_COLORS['text_secondary'],
                       padding=[20, 10],
                       font=('Arial', 10, 'bold'))
        style.map('TNotebook.Tab', 
                 background=[('selected', THEME_COLORS['primary'])],
                 foreground=[('selected', THEME_COLORS['text'])])
        
        # Configure other styles
        style.configure('TFrame', background=THEME_COLORS['bg_dark'])
        style.configure('TLabel', background=THEME_COLORS['bg_dark'], 
                       foreground=THEME_COLORS['text'])
    
    def _setup_ui(self):
        """Setup main UI"""
        # Header
        self._create_header()
        
        # Create tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        
        # Create tab frames
        self.tab_generate = ttk.Frame(self.notebook)
        self.tab_gallery = ttk.Frame(self.notebook)
        self.tab_settings = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_generate, text='Generate')
        self.notebook.add(self.tab_gallery, text='Gallery')
        self.notebook.add(self.tab_settings, text='Settings')
        
        # Setup each tab
        self._setup_generation_tab()
        self._setup_gallery_tab()
        self._setup_settings_tab()
        
        # Status bar
        self._create_status_bar()
    
    def _create_header(self):
        """Create application header"""
        header_frame = tk.Frame(self.root, bg=THEME_COLORS['bg_dark'], height=80)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        # Title
        title_label = tk.Label(header_frame, 
                              text="AI Image Generator", 
                              font=('Arial', 20, 'bold'),
                              bg=THEME_COLORS['bg_dark'], 
                              fg=THEME_COLORS['text'])
        title_label.pack(side=tk.LEFT, padx=30, pady=20)
        
        # Version
        version_label = tk.Label(header_frame, 
                                text=f"v{APP_VERSION}", 
                                font=('Arial', 10),
                                bg=THEME_COLORS['bg_dark'], 
                                fg=THEME_COLORS['text_secondary'])
        version_label.pack(side=tk.RIGHT, padx=30, pady=20)
    
    def _create_status_bar(self):
        """Create status bar"""
        status_bar = tk.Frame(self.root, bg=THEME_COLORS['bg_light'], height=30)
        status_bar.pack(side=tk.BOTTOM, fill='x')
        
        self.status_label = tk.Label(status_bar, text="System ready", 
                                    bg=THEME_COLORS['bg_light'], 
                                    fg=THEME_COLORS['text_secondary'],
                                    font=('Arial', 9))
        self.status_label.pack(side=tk.LEFT, padx=20)
        
        self.model_status_label = tk.Label(status_bar, 
                                          text=f"Mode: {'Demo' if not SD_AVAILABLE else 'Ready'}", 
                                          bg=THEME_COLORS['bg_light'], 
                                          fg=THEME_COLORS['text_secondary'],
                                          font=('Arial', 9))
        self.model_status_label.pack(side=tk.RIGHT, padx=20)
    
    def _setup_generation_tab(self):
        """Setup generation tab"""
        # Main container with two columns
        main_container = tk.Frame(self.tab_generate, bg=THEME_COLORS['bg_dark'])
        main_container.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Left panel - Parameters
        left_panel = tk.Frame(main_container, bg=THEME_COLORS['bg_dark'])
        left_panel.pack(side=tk.LEFT, fill='both', expand=True, padx=(0, 15))
        
        self._create_parameters_panel(left_panel)
        
        # Right panel - Results
        right_panel = tk.Frame(main_container, bg=THEME_COLORS['bg_dark'])
        right_panel.pack(side=tk.RIGHT, fill='both', expand=True, padx=(15, 0))
        
        self._create_results_panel(right_panel)
    
    def _create_parameters_panel(self, parent):
        """Create parameters panel"""
        # Parameters frame
        params_frame = self._create_label_frame(parent, "Generation Parameters")
        params_frame.pack(fill='both', expand=True)
        
        # Inner frame
        inner_frame = tk.Frame(params_frame, bg=THEME_COLORS['bg_light'])
        inner_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Prompt
        tk.Label(inner_frame, text="Prompt:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.prompt_text = self._create_scrollable_text(inner_frame, height=6)
        self.prompt_text.pack(fill='x', pady=(0, 15))
        self.prompt_text.text.insert('1.0', "a cute robot, cinematic lighting, highly detailed")
        
        # Negative prompt
        tk.Label(inner_frame, text="Negative Prompt:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.negative_prompt_text = self._create_scrollable_text(inner_frame, height=3)
        self.negative_prompt_text.pack(fill='x', pady=(0, 15))
        
        # Image dimensions
        self._create_dimension_controls(inner_frame)
        
        # Generation controls
        self._create_generation_controls(inner_frame)
        
        # Seed control
        self._create_seed_control(inner_frame)
        
        # Generate button
        self.generate_btn = RoundedButton(inner_frame, 
                                         text="Generate Image" if SD_AVAILABLE else "Demo Generate",
                                         command=self.generate_image, 
                                         width=300, height=50)
        self.generate_btn.pack(fill='x', pady=(20, 0))
    
    def _create_results_panel(self, parent):
        """Create results panel"""
        # Results frame
        result_frame = self._create_label_frame(parent, "Results")
        result_frame.pack(fill='both', expand=True)
        
        # Inner frame
        inner_frame = tk.Frame(result_frame, bg=THEME_COLORS['bg_light'])
        inner_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Canvas for image display
        self.image_canvas = tk.Canvas(inner_frame, 
                                      bg=THEME_COLORS['bg_dark'], 
                                      highlightthickness=0)
        self.image_canvas.pack(fill='both', expand=True)
        
        # Image info
        self.image_info_frame = tk.Frame(inner_frame, 
                                        bg=THEME_COLORS['bg_light'])
        self.image_info_frame.pack(fill='x', pady=(15, 0))
        
        self.image_info_label = tk.Label(self.image_info_frame, 
                                        text="Generated image will appear here",
                                        bg=THEME_COLORS['bg_light'], 
                                        fg=THEME_COLORS['text_secondary'],
                                        font=('Arial', 9),
                                        justify='left')
        self.image_info_label.pack(anchor='w')
        
        # Action buttons
        self._create_image_action_buttons(inner_frame)
    
    def _create_dimension_controls(self, parent):
        """Create width/height controls"""
        size_frame = tk.Frame(parent, bg=THEME_COLORS['bg_light'])
        size_frame.pack(fill='x', pady=(0, 15))
        
        # Width control
        tk.Label(size_frame, text="Width:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.width_var = tk.IntVar(value=self.config['width'])
        self.width_spin = tk.Spinbox(size_frame, from_=256, to=1024, 
                                    textvariable=self.width_var, 
                                    bg=THEME_COLORS['bg_light'],
                                    fg=THEME_COLORS['text'],
                                    buttonbackground=THEME_COLORS['bg_light'],
                                    width=10)
        self.width_spin.pack(side=tk.LEFT, padx=(0, 30))
        
        # Height control
        tk.Label(size_frame, text="Height:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.height_var = tk.IntVar(value=self.config['height'])
        self.height_spin = tk.Spinbox(size_frame, from_=256, to=1024, 
                                     textvariable=self.height_var, 
                                     bg=THEME_COLORS['bg_light'],
                                     fg=THEME_COLORS['text'],
                                     buttonbackground=THEME_COLORS['bg_light'],
                                     width=10)
        self.height_spin.pack(side=tk.LEFT)
    
    def _create_generation_controls(self, parent):
        """Create steps and CFG controls"""
        controls_frame = tk.Frame(parent, bg=THEME_COLORS['bg_light'])
        controls_frame.pack(fill='x', pady=(0, 15))
        
        # Steps control
        steps_frame = tk.Frame(controls_frame, bg=THEME_COLORS['bg_light'])
        steps_frame.pack(side=tk.LEFT, fill='x', expand=True)
        
        tk.Label(steps_frame, text="Steps:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.steps_var = tk.IntVar(value=self.config['steps'])
        steps_scale = tk.Scale(steps_frame, from_=1, to=50, 
                              variable=self.steps_var, 
                              orient=tk.HORIZONTAL, 
                              bg=THEME_COLORS['bg_light'], 
                              fg=THEME_COLORS['text'],
                              highlightthickness=0,
                              troughcolor=THEME_COLORS['primary'],
                              sliderrelief='flat',
                              length=200)
        steps_scale.pack(fill='x', pady=(0, 5))
        
        # CFG Scale control
        cfg_frame = tk.Frame(controls_frame, bg=THEME_COLORS['bg_light'])
        cfg_frame.pack(side=tk.RIGHT, fill='x', expand=True)
        
        tk.Label(cfg_frame, text="CFG Scale:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.cfg_var = tk.DoubleVar(value=self.config['cfg_scale'])
        cfg_scale = tk.Scale(cfg_frame, from_=1, to=20, 
                            variable=self.cfg_var, 
                            orient=tk.HORIZONTAL, 
                            resolution=0.5,
                            bg=THEME_COLORS['bg_light'], 
                            fg=THEME_COLORS['text'],
                            highlightthickness=0,
                            troughcolor=THEME_COLORS['primary'],
                            sliderrelief='flat',
                            length=200)
        cfg_scale.pack(fill='x', pady=(0, 5))
    
    def _create_seed_control(self, parent):
        """Create seed control"""
        seed_frame = tk.Frame(parent, bg=THEME_COLORS['bg_light'])
        seed_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(seed_frame, text="Seed:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.seed_var = tk.StringVar(value="-1")
        seed_entry = ModernInput(seed_frame, placeholder="Auto", 
                                textvariable=self.seed_var, width=15)
        seed_entry.pack(side=tk.LEFT, padx=(0, 10))
        
        random_seed_btn = RoundedButton(seed_frame, text="Random", 
                                       command=self._random_seed, 
                                       width=100, height=35)
        random_seed_btn.pack(side=tk.LEFT)
    
    def _create_image_action_buttons(self, parent):
        """Create image action buttons"""
        btn_frame = tk.Frame(parent, bg=THEME_COLORS['bg_light'])
        btn_frame.pack(fill='x', pady=(15, 0))
        
        self.save_btn = RoundedButton(btn_frame, text="Save", 
                                     command=self.save_image, 
                                     width=120, height=35)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.clear_btn = RoundedButton(btn_frame, text="Clear", 
                                      command=self.clear_image, 
                                      width=120, height=35,
                                      bg_color=THEME_COLORS['bg_medium'],
                                      hover_color=THEME_COLORS['bg_dark'])
        self.clear_btn.pack(side=tk.LEFT)
    
    def _setup_gallery_tab(self):
        """Setup gallery tab"""
        main_frame = tk.Frame(self.tab_gallery, bg=THEME_COLORS['bg_dark'])
        main_frame.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Control panel
        control_frame = tk.Frame(main_frame, bg=THEME_COLORS['bg_dark'])
        control_frame.pack(fill='x', pady=(0, 20))
        
        # Statistics
        stats_frame = tk.Frame(control_frame, bg=THEME_COLORS['bg_light'])
        stats_frame.pack(side=tk.LEFT, fill='x', expand=True, padx=(0, 10))
        
        self.gallery_stats_label = tk.Label(stats_frame, 
                                           text="Loading gallery...", 
                                           bg=THEME_COLORS['bg_light'], 
                                           fg=THEME_COLORS['text'],
                                           font=('Arial', 10))
        self.gallery_stats_label.pack(pady=15)
        
        # Buttons
        buttons_frame = tk.Frame(control_frame, bg=THEME_COLORS['bg_dark'])
        buttons_frame.pack(side=tk.RIGHT)
        
        refresh_btn = RoundedButton(buttons_frame, text="Refresh", 
                                   command=self._load_gallery, 
                                   width=100, height=35)
        refresh_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        open_folder_btn = RoundedButton(buttons_frame, text="Open Folder", 
                                       command=self._open_image_folder, 
                                       width=120, height=35)
        open_folder_btn.pack(side=tk.LEFT)
        
        # Gallery container with scroll
        self._create_gallery_container(main_frame)
    
    def _create_gallery_container(self, parent):
        """Create scrollable gallery container"""
        gallery_container = tk.Frame(parent, bg=THEME_COLORS['bg_dark'])
        gallery_container.pack(fill='both', expand=True)
        
        # Canvas with scrollbar
        self.gallery_canvas = tk.Canvas(gallery_container, 
                                       bg=THEME_COLORS['bg_dark'], 
                                       highlightthickness=0)
        gallery_scrollbar = ttk.Scrollbar(gallery_container, 
                                         orient="vertical", 
                                         command=self.gallery_canvas.yview)
        
        self.gallery_content = tk.Frame(self.gallery_canvas, bg=THEME_COLORS['bg_dark'])
        
        self.gallery_canvas.create_window((0, 0), window=self.gallery_content, anchor="nw")
        self.gallery_canvas.configure(yscrollcommand=gallery_scrollbar.set)
        
        # Update scroll region when content changes
        self.gallery_content.bind(
            "<Configure>",
            lambda e: self.gallery_canvas.configure(scrollregion=self.gallery_canvas.bbox("all"))
        )
        
        self.gallery_canvas.pack(side="left", fill="both", expand=True)
        gallery_scrollbar.pack(side="right", fill="y")
    
    def _setup_settings_tab(self):
        """Setup settings tab"""
        # Scrollable container
        container = tk.Frame(self.tab_settings, bg=THEME_COLORS['bg_dark'])
        container.pack(fill='both', expand=True)
        
        canvas = tk.Canvas(container, bg=THEME_COLORS['bg_dark'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=THEME_COLORS['bg_dark'])
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.pack(side="left", fill="both", expand=True, padx=30, pady=30)
        scrollbar.pack(side="right", fill="y")
        
        # Add settings sections
        self._create_app_info_section(scrollable_frame)
        self._create_model_settings_section(scrollable_frame)
        self._create_app_settings_section(scrollable_frame)
        self._create_settings_buttons(scrollable_frame)
    
    def _create_app_info_section(self, parent):
        """Create application info section"""
        info_frame = self._create_label_frame(parent, "Application Info")
        info_frame.pack(fill='x', pady=(0, 20))
        
        inner_frame = tk.Frame(info_frame, bg=THEME_COLORS['bg_light'])
        inner_frame.pack(fill='x', padx=20, pady=20)
        
        tk.Label(inner_frame, text=f"Version: {APP_VERSION}", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=5)
        
        mode_text = "Demo Mode" if not SD_AVAILABLE else "Ready"
        self.model_info_label = tk.Label(inner_frame, 
                                        text=f"Status: {mode_text}", 
                                        bg=THEME_COLORS['bg_light'], 
                                        fg=THEME_COLORS['text_secondary'],
                                        font=('Arial', 10))
        self.model_info_label.pack(anchor='w', pady=5)
    
    def _create_model_settings_section(self, parent):
        """Create model settings section"""
        model_frame = self._create_label_frame(parent, "Model Settings")
        model_frame.pack(fill='x', pady=(0, 20))
        
        inner_frame = tk.Frame(model_frame, bg=THEME_COLORS['bg_light'])
        inner_frame.pack(fill='x', padx=20, pady=20)
        
        # Model path
        tk.Label(inner_frame, text="Model Path:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        path_frame = tk.Frame(inner_frame, bg=THEME_COLORS['bg_light'])
        path_frame.pack(fill='x', pady=(0, 15))
        
        self.model_path_var = tk.StringVar(value=self.config['model_path'])
        model_path_entry = ModernInput(path_frame, 
                                      placeholder="Select model file...", 
                                      textvariable=self.model_path_var)
        model_path_entry.pack(side=tk.LEFT, fill='x', expand=True, padx=(0, 10))
        
        browse_btn = RoundedButton(path_frame, text="Browse", 
                                  command=self._browse_model, 
                                  width=80, height=35)
        browse_btn.pack(side=tk.RIGHT)
        
        # Threads
        tk.Label(inner_frame, text="Threads:", 
                bg=THEME_COLORS['bg_light'], 
                fg=THEME_COLORS['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.threads_var = tk.IntVar(value=self.config['n_threads'])
        threads_spin = tk.Spinbox(inner_frame, from_=1, to=16, 
                                 textvariable=self.threads_var, 
                                 bg=THEME_COLORS['bg_light'],
                                 fg=THEME_COLORS['text'],
                                 buttonbackground=THEME_COLORS['bg_light'],
                                 width=10)
        threads_spin.pack(anchor='w', pady=(0, 15))
    
    def _create_app_settings_section(self, parent):
        """Create application settings section"""
        app_frame = self._create_label_frame(parent, "Application Settings")
        app_frame.pack(fill='x', pady=(0, 20))
        
        inner_frame = tk.Frame(app_frame, bg=THEME_COLORS['bg_light'])
        inner_frame.pack(fill='x', padx=20, pady=20)
        
        # Auto-save
        self.auto_save_var = tk.BooleanVar(value=self.config['auto_save'])
        auto_save_cb = tk.Checkbutton(inner_frame, 
                                     text="Auto-save images", 
                                     variable=self.auto_save_var, 
                                     bg=THEME_COLORS['bg_light'], 
                                     fg=THEME_COLORS['text'],
                                     selectcolor=THEME_COLORS['primary'],
                                     activebackground=THEME_COLORS['bg_light'],
                                     activeforeground=THEME_COLORS['text'],
                                     font=('Arial', 10))
        auto_save_cb.pack(anchor='w', pady=5)
        
        # Notifications
        self.show_notify_var = tk.BooleanVar(value=self.config['show_notifications'])
        notify_cb = tk.Checkbutton(inner_frame, 
                                  text="Show notifications", 
                                  variable=self.show_notify_var, 
                                  bg=THEME_COLORS['bg_light'], 
                                  fg=THEME_COLORS['text'],
                                  selectcolor=THEME_COLORS['primary'],
                                  activebackground=THEME_COLORS['bg_light'],
                                  activeforeground=THEME_COLORS['text'],
                                  font=('Arial', 10))
        notify_cb.pack(anchor='w', pady=5)
    
    def _create_settings_buttons(self, parent):
        """Create settings action buttons"""
        btn_frame = tk.Frame(parent, bg=THEME_COLORS['bg_dark'])
        btn_frame.pack(fill='x', pady=(0, 20))
        
        save_btn = RoundedButton(btn_frame, text="Save Settings", 
                                command=self.save_settings, 
                                width=150, height=40)
        save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        reset_btn = RoundedButton(btn_frame, text="Reset Settings", 
                                 command=self.reset_settings, 
                                 width=150, height=40,
                                 bg_color=THEME_COLORS['bg_medium'],
                                 hover_color=THEME_COLORS['bg_dark'])
        reset_btn.pack(side=tk.LEFT)
    
    # Helper methods for UI creation
    def _create_label_frame(self, parent, text):
        """Create a styled label frame"""
        return tk.LabelFrame(parent, 
                            text=text,
                            font=('Arial', 11, 'bold'),
                            bg=THEME_COLORS['bg_dark'],
                            fg=THEME_COLORS['text'],
                            relief=tk.FLAT,
                            bd=1)
    
    def _create_scrollable_text(self, parent, height=5):
        """Create a scrollable text widget"""
        frame = tk.Frame(parent, bg=THEME_COLORS['bg_medium'])
        frame.pack_propagate(False)
        
        inner_frame = tk.Frame(frame, bg=THEME_COLORS['bg_light'])
        inner_frame.pack(fill='both', expand=True, padx=1, pady=1)
        
        text_widget = scrolledtext.ScrolledText(inner_frame, 
                                               bg=THEME_COLORS['bg_light'], 
                                               fg=THEME_COLORS['text_secondary'],
                                               insertbackground=THEME_COLORS['text_secondary'],
                                               highlightthickness=0,
                                               height=height)
        text_widget.pack(fill='both', expand=True, padx=2, pady=2)
        
        # Store reference for easy access
        frame.text = text_widget
        frame.get = lambda i1, i2: text_widget.get(i1, i2)
        frame.insert = lambda index, text: text_widget.insert(index, text)
        
        return frame
    
    # Model and generation methods
    def _show_demo_mode_warning(self):
        """Show demo mode warning"""
        self.status_label.config(text="Demo mode - stable_diffusion_cpp not available")
        self.model_status_label.config(text="Mode: Demo")
        self.model_info_label.config(text="Status: Demo Mode")
        
        # Show notification
        self.show_notification("Running in demo mode", "warning")
    
    def _load_model(self):
        """Load Stable Diffusion model"""
        if not SD_AVAILABLE:
            return
        
        try:
            model_path = self.config['model_path']
            if not model_path or not os.path.exists(model_path):
                self.show_notification("Model not found", "error")
                return
            
            self.status_label.config(text="Loading model...")
            self.model_status_label.config(text="Loading...")
            self.root.update()
            
            self.sd_model = StableDiffusion(
                model_path=model_path,
                n_threads=self.config['n_threads']
            )
            
            model_name = os.path.basename(model_path)
            self.model_info_label.config(text=f"Model: {model_name}")
            self.model_status_label.config(text=f"Model: {model_name}")
            self.show_notification("Model loaded successfully", "success")
            self.status_label.config(text="System ready")
            
        except Exception as e:
            self.show_notification(f"Error loading model: {str(e)}", "error")
            self.status_label.config(text="Error loading model")
    
    def generate_image(self):
        """Generate an image"""
        if SD_AVAILABLE and not self.sd_model:
            self.show_notification("Model not loaded", "error")
            return
        
        if self.is_generating:
            return
        
        # Get parameters
        prompt = self.prompt_text.get('1.0', 'end-1c').strip()
        if not prompt:
            self.show_notification("Enter a prompt", "warning")
            return
        
        negative_prompt = self.negative_prompt_text.get('1.0', 'end-1c').strip()
        width = self.width_var.get()
        height = self.height_var.get()
        
        # Parse seed
        try:
            seed = int(self.seed_var.get())
            if seed == -1:
                seed = random.randint(0, 2**32 - 1)
        except ValueError:
            seed = random.randint(0, 2**32 - 1)
        
        # Update UI
        self.is_generating = True
        self.generate_btn.itemconfig(self.generate_btn.text_id, text="Generating...")
        self.status_label.config(text="Generating image...")
        
        # Start generation in thread
        thread = threading.Thread(
            target=self._generate_image_thread,
            args=(prompt, negative_prompt, width, height, seed),
            daemon=True
        )
        thread.start()
    
    def _generate_image_thread(self, prompt, negative_prompt, width, height, seed):
        """Thread for image generation"""
        try:
            start_time = time.time()
            
            if SD_AVAILABLE and self.sd_model:
                # Real generation with Stable Diffusion
                images = self.sd_model.generate_image(
                    prompt=prompt,
                    negative_prompt=negative_prompt,
                    width=width,
                    height=height,
                    seed=seed
                )
                image = images[0] if images else None
            else:
                # Demo mode - generate gradient image
                time.sleep(2)  # Simulate generation time
                image = self._generate_demo_image(width, height, prompt)
            
            if image:
                generation_time = time.time() - start_time
                
                # Auto-save
                if self.config['auto_save']:
                    self._save_generated_image(image, prompt, negative_prompt, 
                                              width, height, seed, generation_time)
                
                # Update UI
                self.root.after(0, self._display_image, image, 
                               width, height, seed, generation_time)
                
                self.root.after(0, self.show_notification, 
                              f"Generated in {generation_time:.1f}s", "success")
            else:
                self.root.after(0, self.show_notification, "Generation failed", "error")
            
        except Exception as e:
            self.root.after(0, self.show_notification, f"Error: {str(e)}", "error")
        
        finally:
            self.root.after(0, self._generation_complete)
    
    def _generate_demo_image(self, width, height, prompt):
        """Generate a demo image (gradient with text)"""
        # Create gradient based on prompt hash
        prompt_hash = hash(prompt) % 360
        hue = prompt_hash
        
        # Create image with gradient
        img = Image.new('RGB', (width, height), color='black')
        draw = ImageDraw.Draw(img)
        
        # Simple gradient
        for y in range(height):
            # Vary brightness
            brightness = int(100 + 155 * (y / height))
            color = self._hsv_to_rgb(hue, 0.7, brightness/255)
            draw.line([(0, y), (width, y)], fill=color)
        
        # Add text
        try:
            font = ImageFont.truetype("arial.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        text = f"Demo: {prompt[:30]}..."
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        draw.text(((width - text_width)//2, (height - text_height)//2), 
                 text, fill='white', font=font)
        
        return img
    
    def _hsv_to_rgb(self, h, s, v):
        """Convert HSV to RGB"""
        h = h % 360
        c = v * s
        x = c * (1 - abs((h / 60) % 2 - 1))
        m = v - c
        
        if 0 <= h < 60:
            r, g, b = c, x, 0
        elif 60 <= h < 120:
            r, g, b = x, c, 0
        elif 120 <= h < 180:
            r, g, b = 0, c, x
        elif 180 <= h < 240:
            r, g, b = 0, x, c
        elif 240 <= h < 300:
            r, g, b = x, 0, c
        else:
            r, g, b = c, 0, x
        
        r = int((r + m) * 255)
        g = int((g + m) * 255)
        b = int((b + m) * 255)
        
        return (r, g, b)
    
    def _save_generated_image(self, image, prompt, negative_prompt, 
                             width, height, seed, generation_time):
        """Save generated image with metadata"""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"generated_{timestamp}.png"
        filepath = os.path.join(IMAGE_DIR, filename)
        
        try:
            # Add metadata
            from PIL import PngImagePlugin
            meta = PngImagePlugin.PngInfo()
            meta.add_text("Prompt", prompt[:500])
            if negative_prompt:
                meta.add_text("NegativePrompt", negative_prompt[:500])
            meta.add_text("Width", str(width))
            meta.add_text("Height", str(height))
            meta.add_text("Seed", str(seed))
            meta.add_text("Time", f"{generation_time:.1f}s")
            meta.add_text("Generator", f"ImageGenerator v{APP_VERSION}")
            
            image.save(filepath, pnginfo=meta)
        except Exception as e:
            # Fallback without metadata
            image.save(filepath)
            print(f"Error saving metadata: {e}")
    
    def _display_image(self, image, width, height, seed, generation_time):
        """Display generated image"""
        self.current_image = image
        
        # Resize for display if needed
        display_size = (500, 500)
        if image.size[0] > display_size[0] or image.size[1] > display_size[1]:
            image.thumbnail(display_size, Image.Resampling.LANCZOS)
        
        # Convert for tkinter
        self.photo_reference = ImageTk.PhotoImage(image)
        
        # Clear canvas and display image
        self.image_canvas.delete("all")
        
        canvas_width = self.image_canvas.winfo_width() or 500
        canvas_height = self.image_canvas.winfo_height() or 500
        
        x = (canvas_width - image.size[0]) // 2
        y = (canvas_height - image.size[1]) // 2
        
        self.image_canvas.create_image(x, y, anchor='nw', image=self.photo_reference)
        
        # Update info
        info_text = f"✓ Generated!\n"
        info_text += f"Size: {width}x{height}\n"
        info_text += f"Seed: {seed}\n"
        info_text += f"Time: {generation_time:.1f}s"
        
        self.image_info_label.config(text=info_text)
    
    def _generation_complete(self):
        """Clean up after generation"""
        self.is_generating = False
        self.generate_btn.itemconfig(self.generate_btn.text_id, text="Generate Image")
        self.status_label.config(text="System ready")
    
    # Image management methods
    def save_image(self):
        """Save current image"""
        if not self.current_image:
            self.show_notification("No image to save", "warning")
            return
        
        filetypes = [
            ('PNG files', '*.png'),
            ('JPEG files', '*.jpg;*.jpeg'),
            ('All files', '*.*')
        ]
        
        filename = filedialog.asksaveasfilename(
            defaultextension='.png',
            filetypes=filetypes,
            initialdir=IMAGE_DIR,
            initialfile=f"image_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        )
        
        if filename:
            try:
                self.current_image.save(filename)
                self.show_notification("Image saved", "success")
                self._load_gallery()
            except Exception as e:
                self.show_notification(f"Save error: {str(e)}", "error")
    
    def clear_image(self):
        """Clear current image"""
        self.image_canvas.delete("all")
        self.image_info_label.config(text="Generated image will appear here")
        self.current_image = None
        self.photo_reference = None
    
    # Gallery methods
    def _load_gallery(self):
        """Load images from gallery directory"""
        # Clear current gallery
        for widget in self.gallery_content.winfo_children():
            widget.destroy()
        
        # Get image files
        image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.bmp', '*.gif']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(Path(IMAGE_DIR).glob(ext))
        
        # Sort by modification time (newest first)
        image_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        if not image_files:
            self.gallery_stats_label.config(text="Gallery is empty")
            return
        
        # Display thumbnails
        row, col = 0, 0
        max_cols = 4
        thumb_size = 180
        
        for i, filepath in enumerate(image_files[:32]):  # Limit to 32 images
            try:
                img = Image.open(filepath)
                img.thumbnail((thumb_size, thumb_size), Image.Resampling.LANCZOS)
                
                photo = ImageTk.PhotoImage(img)
                
                # Create thumbnail frame
                thumb_frame = tk.Frame(self.gallery_content, 
                                      bg=THEME_COLORS['bg_light'], 
                                      relief=tk.FLAT, 
                                      bd=1)
                thumb_frame.grid(row=row, column=col, padx=10, pady=10)
                
                # Thumbnail label
                label = tk.Label(thumb_frame, image=photo, bg=THEME_COLORS['bg_light'])
                label.image = photo  # Keep reference
                label.pack(padx=5, pady=5)
                
                # Filename
                filename = filepath.name
                if len(filename) > 20:
                    filename = filename[:17] + "..."
                
                tk.Label(thumb_frame, text=filename, 
                        bg=THEME_COLORS['bg_light'], 
                        fg=THEME_COLORS['text_secondary'],
                        font=('Arial', 8)).pack(padx=5, pady=(0, 5))
                
                # Bind click event
                label.bind("<Button-1>", lambda e, f=filepath: self._view_image(f))
                thumb_frame.bind("<Button-1>", lambda e, f=filepath: self._view_image(f))
                
                # Update grid position
                col += 1
                if col >= max_cols:
                    col = 0
                    row += 1
                    
            except Exception as e:
                print(f"Error loading thumbnail {filepath}: {e}")
                continue
        
        # Configure grid columns
        for i in range(max_cols):
            self.gallery_content.grid_columnconfigure(i, weight=1)
        
        self.gallery_stats_label.config(text=f"Images: {len(image_files)}")
    
    def _view_image(self, filepath):
        """View image in full size"""
        try:
            img = Image.open(filepath)
            
            # Create viewing window
            view_window = tk.Toplevel(self.root)
            view_window.title(f"View: {filepath.name}")
            view_window.configure(bg=THEME_COLORS['bg_dark'])
            
            # Calculate window size
            max_width = min(img.width, 900)
            max_height = min(img.height, 700)
            
            if img.width > max_width or img.height > max_height:
                ratio = min(max_width / img.width, max_height / img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img_display = img.resize(new_size, Image.Resampling.LANCZOS)
            else:
                img_display = img
            
            # Create photo
            photo = ImageTk.PhotoImage(img_display)
            
            # Canvas for image
            canvas = tk.Canvas(view_window, bg=THEME_COLORS['bg_light'], 
                              highlightthickness=0)
            canvas.pack(fill='both', expand=True, padx=20, pady=20)
            
            canvas.create_image(0, 0, anchor='nw', image=photo)
            canvas.image = photo  # Keep reference
            
            # Center window
            view_window.update_idletasks()
            width = view_window.winfo_width()
            height = view_window.winfo_height()
            x = (view_window.winfo_screenwidth() // 2) - (width // 2)
            y = (view_window.winfo_screenheight() // 2) - (height // 2)
            view_window.geometry(f'{width}x{height}+{x}+{y}')
            
        except Exception as e:
            self.show_notification(f"Error viewing image: {str(e)}", "error")
    
    def _open_image_folder(self):
        """Open images folder"""
        try:
            if os.path.exists(IMAGE_DIR):
                os.startfile(IMAGE_DIR) if os.name == 'nt' else os.system(f'open "{IMAGE_DIR}"')
            else:
                self.show_notification("Images folder not found", "error")
        except Exception as e:
            self.show_notification(f"Error opening folder: {str(e)}", "error")
    
    # Settings methods
    def _browse_model(self):
        """Browse for model file"""
        filename = filedialog.askopenfilename(
            title="Select model file",
            filetypes=[("GGUF files", "*.gguf"), ("All files", "*.*")],
            initialdir="models"
        )
        
        if filename:
            self.model_path_var.set(filename)
    
    def save_settings(self):
        """Save settings to config"""
        self.config.update({
            "width": self.width_var.get(),
            "height": self.height_var.get(),
            "steps": self.steps_var.get(),
            "cfg_scale": self.cfg_var.get(),
            "n_threads": self.threads_var.get(),
            "model_path": self.model_path_var.get(),
            "auto_save": self.auto_save_var.get(),
            "show_notifications": self.show_notify_var.get()
        })
        
        self._save_config()
        
        # Reload model if path changed
        if self.config['model_path'] != self.model_path_var.get():
            self._load_model()
        
        self.show_notification("Settings saved", "success")
    
    def reset_settings(self):
        """Reset settings to defaults"""
        if messagebox.askyesno("Reset Settings", 
                              "Reset all settings to defaults?"):
            # Remove config file
            if os.path.exists(CONFIG_FILE):
                os.remove(CONFIG_FILE)
            
            # Reload defaults
            self.config = self._load_config()
            
            # Update UI
            self.width_var.set(self.config['width'])
            self.height_var.set(self.config['height'])
            self.steps_var.set(self.config['steps'])
            self.cfg_var.set(self.config['cfg_scale'])
            self.threads_var.set(self.config['n_threads'])
            self.model_path_var.set(self.config['model_path'])
            self.auto_save_var.set(self.config['auto_save'])
            self.show_notify_var.set(self.config['show_notifications'])
            
            self.show_notification("Settings reset", "success")
    
    # Utility methods
    def _random_seed(self):
        """Generate random seed"""
        self.seed_var.set(str(random.randint(0, 2**32 - 1)))
    
    def show_notification(self, message, msg_type="info"):
        """Show notification message"""
        if not self.config['show_notifications']:
            return
        
        # Colors for different message types
        colors = {
            "info": THEME_COLORS['primary'],
            "success": THEME_COLORS['success'],
            "warning": THEME_COLORS['warning'],
            "error": THEME_COLORS['error']
        }
        
        bg_color = colors.get(msg_type, THEME_COLORS['primary'])
        
        # Close existing notification
        if self.notification_window and self.notification_window.winfo_exists():
            self.notification_window.destroy()
        
        # Create new notification
        self.notification_window = tk.Toplevel(self.root)
        self.notification_window.overrideredirect(True)
        self.notification_window.configure(bg=bg_color)
        
        # Position notification
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        root_width = self.root.winfo_width()
        
        notif_width = 300
        notif_height = 60
        
        x = root_x + root_width - notif_width - 20
        y = root_y + 20
        
        self.notification_window.geometry(f"{notif_width}x{notif_height}+{x}+{y}")
        
        # Message label
        tk.Label(self.notification_window, text=message, bg=bg_color, fg='white',
                font=('Arial', 10), wraplength=280).pack(expand=True, fill='both', 
                                                        padx=15, pady=15)
        
        # Fade in animation
        self.notification_window.attributes('-alpha', 0)
        self._fade_in(self.notification_window)
        
        # Auto close after 3 seconds
        self.root.after(3000, lambda: self._fade_out(self.notification_window))
    
    def _fade_in(self, window):
        """Fade in animation"""
        if window and window.winfo_exists():
            alpha = window.attributes('-alpha')
            if alpha < 1:
                alpha += 0.1
                window.attributes('-alpha', alpha)
                self.root.after(20, lambda: self._fade_in(window))
    
    def _fade_out(self, window):
        """Fade out animation"""
        if window and window.winfo_exists():
            alpha = window.attributes('-alpha')
            if alpha > 0:
                alpha -= 0.1
                window.attributes('-alpha', alpha)
                self.root.after(20, lambda: self._fade_out(window))
            else:
                window.destroy()
    
    def on_closing(self):
        """Handle window closing"""
        if self.is_generating:
            if not messagebox.askyesno("Exit", 
                                      "Generation in progress. Exit anyway?"):
                return
        
        self.save_settings()
        self.root.destroy()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = ImageGeneratorApp(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Start application
    root.mainloop()


if __name__ == "__main__":
    main()
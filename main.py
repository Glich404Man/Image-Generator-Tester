from stable_diffusion_cpp import StableDiffusion
from PIL import Image, ImageTk, ImageDraw, ImageFont
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import time
import os
import datetime
import json
from pathlib import Path
import numpy as np
import random
from io import BytesIO

# Конфигурация
VERSION = "1.0.1"
MODEL_NAME = "stable-diffusion-v1-5-pruned-emaonly-Q4_0.gguf"
IMAGES_DIR = "images"
CONFIG_FILE = "config.json"

class ModernButton(tk.Canvas):
    """Современная кнопка с анимацией"""
    def __init__(self, parent, text, command, width=120, height=40, 
                 bg_color="#4a6fa5", hover_color="#5a8ac5", text_color="white"):
        super().__init__(parent, width=width, height=height, 
                        highlightthickness=0, bg=parent.cget("bg"))
        
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.width = width
        self.height = height
        
        # Создание фона кнопки
        self.rect = self.create_rounded_rect(0, 0, width, height, 10, fill=bg_color)
        
        # Текст кнопки
        self.text_id = self.create_text(width//2, height//2, text=text, 
                                       fill=text_color, font=('Arial', 10, 'bold'))
        
        # Привязка событий
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
        
    def create_rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        """Создание прямоугольника со скругленными углами"""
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
    
    def on_enter(self, event):
        """Анимация при наведении"""
        self.itemconfig(self.rect, fill=self.hover_color)
    
    def on_leave(self, event):
        """Анимация при уходе курсора"""
        self.itemconfig(self.rect, fill=self.bg_color)
    
    def on_click(self, event):
        """Обработка клика"""
        self.command()

class ModernEntry(tk.Frame):
    """Современное поле ввода"""
    def __init__(self, parent, placeholder="", width=30, height=35, **kwargs):
        super().__init__(parent, bg='#1e1e1e')
        
        self.placeholder = placeholder
        self.has_focus = False
        
        # Внутренний фрейм
        inner_frame = tk.Frame(self, bg='#2b2b2b', height=height)
        inner_frame.pack(fill='x', padx=1, pady=1)
        inner_frame.pack_propagate(False)
        
        # Поле ввода
        self.entry = tk.Entry(inner_frame, bg='#2b2b2b', fg='#cccccc', 
                             insertbackground='#cccccc', bd=0, **kwargs)
        self.entry.pack(fill='both', expand=True, padx=10)
        
        # Заполнитель
        self.placeholder_label = tk.Label(inner_frame, text=placeholder, 
                                         bg='#2b2b2b', fg='#666666')
        self.placeholder_label.place(relx=0.02, rely=0.5, anchor='w')
        
        # Привязка событий
        self.entry.bind('<FocusIn>', self.on_focus_in)
        self.entry.bind('<FocusOut>', self.on_focus_out)
        self.entry.bind('<KeyRelease>', self.on_key_release)
        
        # Установить текст по умолчанию если есть
        if 'textvariable' in kwargs:
            self.text_var = kwargs['textvariable']
            self.text_var.trace('w', self.on_text_change)
    
    def on_focus_in(self, event):
        self.has_focus = True
        self.configure(bg='#4a6fa5')
        self.placeholder_label.place_forget()
    
    def on_focus_out(self, event):
        self.has_focus = False
        self.configure(bg='#1e1e1e')
        if not self.entry.get():
            self.placeholder_label.place(relx=0.02, rely=0.5, anchor='w')
    
    def on_key_release(self, event):
        if self.entry.get():
            self.placeholder_label.place_forget()
    
    def on_text_change(self, *args):
        if self.text_var.get():
            self.placeholder_label.place_forget()
        elif not self.has_focus:
            self.placeholder_label.place(relx=0.02, rely=0.5, anchor='w')
    
    def get(self):
        return self.entry.get()
    
    def insert(self, index, text):
        self.entry.insert(index, text)
        self.placeholder_label.place_forget()

class ModernSpinbox(tk.Frame):
    """Современный спинбокс"""
    def __init__(self, parent, from_, to, **kwargs):
        super().__init__(parent, bg='#1e1e1e')
        
        inner_frame = tk.Frame(self, bg='#2b2b2b', height=35)
        inner_frame.pack(fill='x', padx=1, pady=1)
        inner_frame.pack_propagate(False)
        
        self.spinbox = tk.Spinbox(inner_frame, from_=from_, to=to, 
                                 bg='#2b2b2b', fg='#cccccc', 
                                 buttonbackground='#2b2b2b',
                                 buttonuprelief='flat',
                                 buttondownrelief='flat',
                                 insertbackground='#cccccc',
                                 highlightthickness=0,
                                 **kwargs)
        self.spinbox.pack(fill='both', expand=True, padx=10)
    
    def get(self):
        return self.spinbox.get()
    
    def configure(self, **kwargs):
        self.spinbox.configure(**kwargs)

class ModernScrollText(tk.Frame):
    """Современное текстовое поле с прокруткой"""
    def __init__(self, parent, height=5, **kwargs):
        super().__init__(parent, bg='#1e1e1e')
        
        inner_frame = tk.Frame(self, bg='#2b2b2b')
        inner_frame.pack(fill='both', expand=True, padx=1, pady=1)
        
        self.text = scrolledtext.ScrolledText(inner_frame, 
                                             bg='#2b2b2b', 
                                             fg='#cccccc',
                                             insertbackground='#cccccc',
                                             highlightthickness=0,
                                             height=height,
                                             **kwargs)
        self.text.pack(fill='both', expand=True, padx=2, pady=2)
    
    def get(self, index1, index2):
        return self.text.get(index1, index2)
    
    def insert(self, index, text):
        self.text.insert(index, text)

class SDApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"Image Generator Tester v{VERSION}")
        self.root.geometry("1300x750")
        self.root.configure(bg='#0f0f0f')
        
        # Установка иконки
        try:
            self.root.iconbitmap(default='icon.ico')
        except:
            pass
        
        # Инициализация переменных
        self.sd_model = None
        self.is_generating = False
        self.generated_images = []
        self.current_image = None
        self.image_cache = {}
        self.notification_window = None
        self.generation_overlay = None
        
        # Создание папок
        self.create_folders()
        
        # Загрузка конфигурации
        self.config = self.load_config()
        
        # Настройка стилей
        self.setup_styles()
        
        # Создание виджетов
        self.setup_ui()
        
        # Загрузка модели
        self.load_model()
        
        # Загрузка галереи
        self.load_gallery()
        
        # Центрирование окна
        self.center_window()
    
    def create_folders(self):
        """Создание необходимых папок"""
        os.makedirs(IMAGES_DIR, exist_ok=True)
        os.makedirs("models", exist_ok=True)
    
    def center_window(self):
        """Центрирование окна на экране"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def load_config(self):
        """Загрузка конфигурации"""
        default_config = {
            "width": 512,
            "height": 512,
            "steps": 20,
            "cfg_scale": 7.5,
            "seed": -1,
            "batch_size": 1,
            "n_threads": 8,
            "model_path": self.find_model(),
            "auto_save": True,
            "show_notifications": True,
            "theme": "dark"
        }
        
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    loaded_config = json.load(f)
                    default_config.update(loaded_config)
            except:
                pass
        
        return default_config
    
    def save_config(self):
        """Сохранение конфигурации"""
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(self.config, f, indent=4)
        except:
            pass
    
    def find_model(self):
        """Поиск модели"""
        search_paths = [
            os.path.join("models", MODEL_NAME),
            os.path.join(".", MODEL_NAME),
            os.path.join("model", MODEL_NAME),
        ]
        
        for path in search_paths:
            if os.path.exists(path):
                return path
        return ""
    
    def setup_styles(self):
        """Настройка стилей"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Цветовая схема
        colors = {
            'bg': '#0f0f0f',
            'bg_light': '#1e1e1e',
            'bg_lighter': '#2b2b2b',
            'accent': '#4a6fa5',
            'accent_hover': '#5a8ac5',
            'text': '#ffffff',
            'text_secondary': '#cccccc',
            'success': '#4a8a5a',
            'warning': '#8a7a4a',
            'error': '#8a4a5a'
        }
        
        self.colors = colors
        
        style.configure('TNotebook', background=colors['bg'], borderwidth=0)
        style.configure('TNotebook.Tab', 
                       background=colors['bg_light'], 
                       foreground=colors['text_secondary'],
                       padding=[20, 10],
                       font=('Arial', 10, 'bold'))
        style.map('TNotebook.Tab', 
                 background=[('selected', colors['accent'])],
                 foreground=[('selected', colors['text'])])
        
        style.configure('TFrame', background=colors['bg'])
        style.configure('TLabel', background=colors['bg'], foreground=colors['text'])
        style.configure('TButton', 
                       background=colors['accent'],
                       foreground=colors['text'],
                       borderwidth=0,
                       focusthickness=0)
        style.map('TButton',
                 background=[('active', colors['accent_hover'])])
    
    def setup_ui(self):
        """Настройка интерфейса"""
        # Заголовок
        header_frame = tk.Frame(self.root, bg=self.colors['bg'], height=80)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        # Логотип и название
        title_label = tk.Label(header_frame, 
                              text="IMAGE GENERATOR TESTER", 
                              font=('Arial', 20, 'bold'),
                              bg=self.colors['bg'], 
                              fg=self.colors['text'])
        title_label.pack(side=tk.LEFT, padx=30, pady=20)
        
        # Версия
        version_label = tk.Label(header_frame, 
                                text=f"v{VERSION}", 
                                font=('Arial', 10),
                                bg=self.colors['bg'], 
                                fg=self.colors['text_secondary'])
        version_label.pack(side=tk.RIGHT, padx=30, pady=20)
        
        # Создание вкладок
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        
        # Вкладка генерации
        self.tab_generate = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_generate, text='ГЕНЕРАЦИЯ')
        
        # Вкладка галереи
        self.tab_gallery = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_gallery, text='ГАЛЕРЕЯ')
        
        # Вкладка настроек
        self.tab_settings = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_settings, text='НАСТРОЙКИ')
        
        # Настройка вкладок
        self.setup_generation_tab()
        self.setup_gallery_tab()
        self.setup_settings_tab()
        
        # Статус бар
        self.status_bar = tk.Frame(self.root, bg=self.colors['bg_lighter'], height=30)
        self.status_bar.pack(side=tk.BOTTOM, fill='x')
        
        self.status_label = tk.Label(self.status_bar, text="✓ Система готова", 
                                    bg=self.colors['bg_lighter'], 
                                    fg=self.colors['text_secondary'],
                                    font=('Arial', 9))
        self.status_label.pack(side=tk.LEFT, padx=20)
        
        self.model_status_label = tk.Label(self.status_bar, text="Модель: не загружена", 
                                          bg=self.colors['bg_lighter'], 
                                          fg=self.colors['text_secondary'],
                                          font=('Arial', 9))
        self.model_status_label.pack(side=tk.RIGHT, padx=20)
    
    def setup_generation_tab(self):
        """Настройка вкладки генерации"""
        main_frame = tk.Frame(self.tab_generate, bg=self.colors['bg'])
        main_frame.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Разделение на две колонки
        left_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        left_frame.pack(side=tk.LEFT, fill='both', expand=True, padx=(0, 15))
        
        right_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        right_frame.pack(side=tk.RIGHT, fill='both', expand=True, padx=(15, 0))
        
        # Левая колонка - параметры
        params_frame = tk.LabelFrame(left_frame, 
                                    text="ПАРАМЕТРЫ ГЕНЕРАЦИИ",
                                    font=('Arial', 11, 'bold'),
                                    bg=self.colors['bg'],
                                    fg=self.colors['text'],
                                    relief=tk.FLAT,
                                    bd=1)
        params_frame.pack(fill='both', expand=True)
        
        # Внутренний фрейм для параметров
        inner_params_frame = tk.Frame(params_frame, bg=self.colors['bg_lighter'])
        inner_params_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Промпт
        tk.Label(inner_params_frame, text="Промпт:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.prompt_text = ModernScrollText(inner_params_frame, height=6)
        self.prompt_text.pack(fill='x', pady=(0, 15))
        self.prompt_text.text.insert('1.0', "a cute robot, cinematic lighting, highly detailed")
        
        # Негативный промпт
        tk.Label(inner_params_frame, text="Негативный промпт:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.negative_prompt_text = ModernScrollText(inner_params_frame, height=3)
        self.negative_prompt_text.pack(fill='x', pady=(0, 15))
        
        # Размеры
        size_frame = tk.Frame(inner_params_frame, bg=self.colors['bg_lighter'])
        size_frame.pack(fill='x', pady=(0, 15))
        
        tk.Label(size_frame, text="Ширина:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.width_var = tk.IntVar(value=self.config['width'])
        self.width_spin = ModernSpinbox(size_frame, from_=256, to=1024, 
                                       textvariable=self.width_var, width=10)
        self.width_spin.pack(side=tk.LEFT, padx=(0, 30))
        
        tk.Label(size_frame, text="Высота:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.height_var = tk.IntVar(value=self.config['height'])
        self.height_spin = ModernSpinbox(size_frame, from_=256, to=1024, 
                                        textvariable=self.height_var, width=10)
        self.height_spin.pack(side=tk.LEFT)
        
        # Шаги и CFG Scale
        controls_frame = tk.Frame(inner_params_frame, bg=self.colors['bg_lighter'])
        controls_frame.pack(fill='x', pady=(0, 15))
        
        # Шаги
        steps_frame = tk.Frame(controls_frame, bg=self.colors['bg_lighter'])
        steps_frame.pack(side=tk.LEFT, fill='x', expand=True)
        
        tk.Label(steps_frame, text="Шаги:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.steps_var = tk.IntVar(value=self.config['steps'])
        steps_scale = tk.Scale(steps_frame, from_=1, to=50, variable=self.steps_var, 
                              orient=tk.HORIZONTAL, 
                              bg=self.colors['bg_lighter'], 
                              fg=self.colors['text'],
                              highlightthickness=0,
                              troughcolor=self.colors['accent'],
                              sliderrelief='flat',
                              length=200)
        steps_scale.pack(fill='x', pady=(0, 5))
        tk.Label(steps_frame, textvariable=self.steps_var, 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text_secondary'],
                font=('Arial', 9)).pack()
        
        # CFG Scale
        cfg_frame = tk.Frame(controls_frame, bg=self.colors['bg_lighter'])
        cfg_frame.pack(side=tk.RIGHT, fill='x', expand=True)
        
        tk.Label(cfg_frame, text="CFG Scale:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.cfg_var = tk.DoubleVar(value=self.config['cfg_scale'])
        cfg_scale = tk.Scale(cfg_frame, from_=1, to=20, variable=self.cfg_var, 
                            orient=tk.HORIZONTAL, resolution=0.5,
                            bg=self.colors['bg_lighter'], 
                            fg=self.colors['text'],
                            highlightthickness=0,
                            troughcolor=self.colors['accent'],
                            sliderrelief='flat',
                            length=200)
        cfg_scale.pack(fill='x', pady=(0, 5))
        tk.Label(cfg_frame, textvariable=self.cfg_var, 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text_secondary'],
                font=('Arial', 9)).pack()
        
        # Seed
        seed_frame = tk.Frame(inner_params_frame, bg=self.colors['bg_lighter'])
        seed_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(seed_frame, text="Seed:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.seed_var = tk.StringVar(value="-1")
        seed_entry = ModernEntry(seed_frame, placeholder="Авто", 
                                textvariable=self.seed_var, width=15)
        seed_entry.pack(side=tk.LEFT, padx=(0, 10))
        
        seed_button = ModernButton(seed_frame, text="🎲 Случайный", 
                                  command=self.random_seed, 
                                  width=120, height=35)
        seed_button.pack(side=tk.LEFT)
        
        # Кнопка генерации
        self.generate_btn = ModernButton(inner_params_frame, 
                                        text="🚀 ГЕНЕРИРОВАТЬ", 
                                        command=self.generate_image, 
                                        width=300, height=50)
        self.generate_btn.pack(fill='x', pady=(10, 0))
        
        # Правая колонка - результат
        result_frame = tk.LabelFrame(right_frame, 
                                    text="РЕЗУЛЬТАТ",
                                    font=('Arial', 11, 'bold'),
                                    bg=self.colors['bg'],
                                    fg=self.colors['text'],
                                    relief=tk.FLAT,
                                    bd=1)
        result_frame.pack(fill='both', expand=True)
        
        # Внутренний фрейм для результата
        inner_result_frame = tk.Frame(result_frame, bg=self.colors['bg_lighter'])
        inner_result_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Холст для изображения
        self.image_canvas = tk.Canvas(inner_result_frame, 
                                      bg=self.colors['bg'], 
                                      highlightthickness=0)
        self.image_canvas.pack(fill='both', expand=True)
        
        # Оверлей для состояния генерации
        self.generation_overlay = tk.Canvas(self.image_canvas, 
                                           bg=self.colors['bg'], 
                                           highlightthickness=0)
        
        # Информация об изображении
        self.image_info_frame = tk.Frame(inner_result_frame, 
                                        bg=self.colors['bg_lighter'])
        self.image_info_frame.pack(fill='x', pady=(15, 0))
        
        self.image_info_label = tk.Label(self.image_info_frame, 
                                        text="Здесь будет отображено сгенерированное изображение",
                                        bg=self.colors['bg_lighter'], 
                                        fg=self.colors['text_secondary'],
                                        font=('Arial', 9),
                                        justify='left')
        self.image_info_label.pack(anchor='w')
        
        # Кнопки управления изображением
        btn_frame = tk.Frame(inner_result_frame, bg=self.colors['bg_lighter'])
        btn_frame.pack(fill='x', pady=(15, 0))
        
        self.save_btn = ModernButton(btn_frame, text="💾 СОХРАНИТЬ", 
                                    command=self.save_current_image, 
                                    width=140, height=35)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.clear_btn = ModernButton(btn_frame, text="🗑️ ОЧИСТИТЬ", 
                                     command=self.clear_image, 
                                     width=140, height=35,
                                     bg_color=self.colors['bg_light'],
                                     hover_color=self.colors['bg'])
        self.clear_btn.pack(side=tk.LEFT)
    
    def setup_gallery_tab(self):
        """Настройка вкладки галереи"""
        main_frame = tk.Frame(self.tab_gallery, bg=self.colors['bg'])
        main_frame.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Панель управления
        control_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        control_frame.pack(fill='x', pady=(0, 20))
        
        # Статистика
        stats_frame = tk.Frame(control_frame, bg=self.colors['bg_lighter'])
        stats_frame.pack(side=tk.LEFT, fill='x', expand=True, padx=(0, 10))
        
        self.gallery_stats_label = tk.Label(stats_frame, 
                                           text="Загрузка галереи...", 
                                           bg=self.colors['bg_lighter'], 
                                           fg=self.colors['text'],
                                           font=('Arial', 10))
        self.gallery_stats_label.pack(pady=15)
        
        # Кнопки
        buttons_frame = tk.Frame(control_frame, bg=self.colors['bg'])
        buttons_frame.pack(side=tk.RIGHT)
        
        refresh_btn = ModernButton(buttons_frame, text="🔄 Обновить", 
                                  command=self.load_gallery, 
                                  width=120, height=35)
        refresh_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        open_folder_btn = ModernButton(buttons_frame, text="📁 Открыть папку", 
                                      command=self.open_images_folder, 
                                      width=140, height=35)
        open_folder_btn.pack(side=tk.LEFT)
        
        # Контейнер для галереи с прокруткой
        gallery_container = tk.Frame(main_frame, bg=self.colors['bg'])
        gallery_container.pack(fill='both', expand=True)
        
        # Canvas с прокруткой
        self.gallery_canvas = tk.Canvas(gallery_container, 
                                       bg=self.colors['bg'], 
                                       highlightthickness=0)
        gallery_scrollbar = ttk.Scrollbar(gallery_container, 
                                         orient="vertical", 
                                         command=self.gallery_canvas.yview)
        
        self.gallery_content = tk.Frame(self.gallery_canvas, bg=self.colors['bg'])
        self.gallery_content.bind(
            "<Configure>",
            lambda e: self.gallery_canvas.configure(scrollregion=self.gallery_canvas.bbox("all"))
        )
        
        self.gallery_canvas.create_window((0, 0), window=self.gallery_content, anchor="nw")
        self.gallery_canvas.configure(yscrollcommand=gallery_scrollbar.set)
        
        self.gallery_canvas.pack(side="left", fill="both", expand=True)
        gallery_scrollbar.pack(side="right", fill="y")
    
    def setup_settings_tab(self):
        """Настройка вкладки настроек"""
        # Контейнер с прокруткой
        container = tk.Frame(self.tab_settings, bg=self.colors['bg'])
        container.pack(fill='both', expand=True)
        
        canvas = tk.Canvas(container, bg=self.colors['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=self.colors['bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=30, pady=30)
        scrollbar.pack(side="right", fill="y")
        
        # Информация о программе
        info_frame = tk.LabelFrame(scrollable_frame, 
                                  text="ИНФОРМАЦИЯ О ПРОГРАММЕ",
                                  font=('Arial', 11, 'bold'),
                                  bg=self.colors['bg'],
                                  fg=self.colors['text'],
                                  relief=tk.FLAT,
                                  bd=1)
        info_frame.pack(fill='x', pady=(0, 20))
        
        inner_info_frame = tk.Frame(info_frame, bg=self.colors['bg_lighter'])
        inner_info_frame.pack(fill='x', padx=20, pady=20)
        
        tk.Label(inner_info_frame, text=f"Версия программы: {VERSION}", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=5)
        
        self.model_info_label = tk.Label(inner_info_frame, 
                                        text="Модель: не загружена", 
                                        bg=self.colors['bg_lighter'], 
                                        fg=self.colors['text_secondary'],
                                        font=('Arial', 10))
        self.model_info_label.pack(anchor='w', pady=5)
        
        # Настройки модели
        model_frame = tk.LabelFrame(scrollable_frame, 
                                   text="НАСТРОЙКИ МОДЕЛИ",
                                   font=('Arial', 11, 'bold'),
                                   bg=self.colors['bg'],
                                   fg=self.colors['text'],
                                   relief=tk.FLAT,
                                   bd=1)
        model_frame.pack(fill='x', pady=(0, 20))
        
        inner_model_frame = tk.Frame(model_frame, bg=self.colors['bg_lighter'])
        inner_model_frame.pack(fill='x', padx=20, pady=20)
        
        # Путь к модели
        tk.Label(inner_model_frame, text="Путь к модели:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        path_frame = tk.Frame(inner_model_frame, bg=self.colors['bg_lighter'])
        path_frame.pack(fill='x', pady=(0, 15))
        
        self.model_path_var = tk.StringVar(value=self.config['model_path'])
        model_path_entry = ModernEntry(path_frame, 
                                      placeholder="Выберите файл модели...", 
                                      textvariable=self.model_path_var)
        model_path_entry.pack(side=tk.LEFT, fill='x', expand=True, padx=(0, 10))
        
        browse_btn = ModernButton(path_frame, text="📂 Обзор", 
                                 command=self.browse_model, 
                                 width=80, height=35)
        browse_btn.pack(side=tk.RIGHT)
        
        # Количество потоков
        tk.Label(inner_model_frame, text="Количество потоков:", 
                bg=self.colors['bg_lighter'], 
                fg=self.colors['text'],
                font=('Arial', 10)).pack(anchor='w', pady=(0, 5))
        
        self.threads_var = tk.IntVar(value=self.config['n_threads'])
        threads_spin = ModernSpinbox(inner_model_frame, from_=1, to=16, 
                                    textvariable=self.threads_var, width=10)
        threads_spin.pack(anchor='w', pady=(0, 15))
        
        # Настройки приложения
        app_frame = tk.LabelFrame(scrollable_frame, 
                                 text="НАСТРОЙКИ ПРИЛОЖЕНИЯ",
                                 font=('Arial', 11, 'bold'),
                                 bg=self.colors['bg'],
                                 fg=self.colors['text'],
                                 relief=tk.FLAT,
                                 bd=1)
        app_frame.pack(fill='x', pady=(0, 20))
        
        inner_app_frame = tk.Frame(app_frame, bg=self.colors['bg_lighter'])
        inner_app_frame.pack(fill='x', padx=20, pady=20)
        
        # Автосохранение
        self.auto_save_var = tk.BooleanVar(value=self.config['auto_save'])
        auto_save_cb = tk.Checkbutton(inner_app_frame, 
                                     text="Автоматически сохранять изображения", 
                                     variable=self.auto_save_var, 
                                     bg=self.colors['bg_lighter'], 
                                     fg=self.colors['text'],
                                     selectcolor=self.colors['accent'],
                                     activebackground=self.colors['bg_lighter'],
                                     activeforeground=self.colors['text'],
                                     font=('Arial', 10))
        auto_save_cb.pack(anchor='w', pady=5)
        
        # Уведомления
        self.show_notify_var = tk.BooleanVar(value=self.config['show_notifications'])
        notify_cb = tk.Checkbutton(inner_app_frame, 
                                  text="Показывать уведомления", 
                                  variable=self.show_notify_var, 
                                  bg=self.colors['bg_lighter'], 
                                  fg=self.colors['text'],
                                  selectcolor=self.colors['accent'],
                                  activebackground=self.colors['bg_lighter'],
                                  activeforeground=self.colors['text'],
                                  font=('Arial', 10))
        notify_cb.pack(anchor='w', pady=5)
        
        # Кнопки управления настройками
        btn_frame = tk.Frame(scrollable_frame, bg=self.colors['bg'])
        btn_frame.pack(fill='x', pady=(0, 20))
        
        save_btn = ModernButton(btn_frame, text="💾 СОХРАНИТЬ НАСТРОЙКИ", 
                               command=self.save_settings, 
                               width=200, height=40)
        save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        reset_btn = ModernButton(btn_frame, text="🔄 СБРОСИТЬ НАСТРОЙКИ", 
                                command=self.reset_settings, 
                                width=200, height=40,
                                bg_color=self.colors['bg_light'],
                                hover_color=self.colors['bg'])
        reset_btn.pack(side=tk.LEFT)
    
    def show_generation_overlay(self):
        """Показ оверлея генерации"""
        self.generation_overlay.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Фон оверлея (полупрозрачный белый)
        self.generation_overlay.delete("all")
        self.generation_overlay.create_rectangle(0, 0, 1000, 1000, 
                                                fill="#ffffff", 
                                                stipple="gray50", 
                                                width=0)
        
        # Текст "Идет генерация..."
        self.generation_overlay.create_text(250, 200, 
                                           text="Идет генерация...", 
                                           font=('Arial', 20, 'bold'),
                                           fill=self.colors['accent'])
        
        # Прогресс бар
        self.generation_overlay.create_rectangle(50, 250, 450, 270, 
                                                fill=self.colors['bg_lighter'], 
                                                outline="")
        
        self.progress_bar = self.generation_overlay.create_rectangle(50, 250, 50, 270, 
                                                                    fill=self.colors['accent'], 
                                                                    outline="")
        
        # Запуск анимации прогресса
        self.animate_progress(50)
    
    def animate_progress(self, current_x):
        """Анимация прогресс бара"""
        if hasattr(self, 'is_generating') and self.is_generating:
            new_x = min(current_x + 2, 450)  # Медленно заполняем до 450
            self.generation_overlay.coords(self.progress_bar, 50, 250, new_x, 270)
            
            # Если достигли конца, начинаем сначала
            if new_x >= 450:
                self.root.after(100, lambda: self.animate_progress(50))
            else:
                self.root.after(50, lambda: self.animate_progress(new_x))
    
    def hide_generation_overlay(self):
        """Скрытие оверлея генерации"""
        if self.generation_overlay:
            self.generation_overlay.place_forget()
    
    def load_model(self):
        """Загрузка модели"""
        try:
            model_path = self.config['model_path']
            if not model_path or not os.path.exists(model_path):
                self.show_notification("Модель не найдена!", "error")
                return
            
            self.status_label.config(text="Загрузка модели...")
            self.model_status_label.config(text="Загрузка...")
            self.root.update()
            
            self.sd_model = StableDiffusion(
                model_path=model_path,
                n_threads=self.config['n_threads']
            )
            
            model_name = os.path.basename(model_path)
            self.model_info_label.config(text=f"Модель: {model_name}")
            self.model_status_label.config(text=f"Модель: {model_name}")
            self.show_notification("Модель успешно загружена!", "success")
            self.status_label.config(text="✓ Система готова")
            
        except Exception as e:
            self.show_notification(f"Ошибка загрузки модели: {str(e)}", "error")
            self.status_label.config(text="✗ Ошибка загрузки модели")
    
    def generate_image(self):
        """Генерация изображения"""
        if not self.sd_model:
            self.show_notification("Модель не загружена!", "error")
            return
        
        if self.is_generating:
            return
        
        # Получение параметров
        prompt = self.prompt_text.get('1.0', 'end-1c').strip()
        if not prompt:
            self.show_notification("Введите промпт!", "warning")
            return
        
        negative_prompt = self.negative_prompt_text.get('1.0', 'end-1c').strip()
        width = self.width_var.get()
        height = self.height_var.get()
        
        try:
            seed = int(self.seed_var.get())
            if seed == -1:
                seed = random.randint(0, 2**32 - 1)
        except:
            seed = random.randint(0, 2**32 - 1)
        
        # Обновление интерфейса
        self.is_generating = True
        self.generate_btn.itemconfig(self.generate_btn.text_id, text="ГЕНЕРАЦИЯ...")
        self.show_generation_overlay()
        self.status_label.config(text="Генерация изображения...")
        
        # Запуск в отдельном потоке
        thread = threading.Thread(
            target=self._generate_image_thread,
            args=(prompt, negative_prompt, width, height, seed)
        )
        thread.daemon = True
        thread.start()
    
    def _generate_image_thread(self, prompt, negative_prompt, width, height, seed):
        """Поток для генерации изображения"""
        try:
            start_time = time.time()
            
            # Генерация
            images = self.sd_model.generate_image(
                prompt=prompt,
                negative_prompt=negative_prompt,
                width=width,
                height=height,
                seed=seed
            )
            
            generation_time = time.time() - start_time
            
            if images and len(images) > 0:
                image = images[0]
                
                # Автосохранение
                if self.config['auto_save']:
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"generated_{timestamp}.png"
                    filepath = os.path.join(IMAGES_DIR, filename)
                    image.save(filepath)
                    
                    # Добавление метаданных
                    try:
                        from PIL import PngImagePlugin
                        meta = PngImagePlugin.PngInfo()
                        meta.add_text("Prompt", prompt)
                        meta.add_text("Negative Prompt", negative_prompt)
                        meta.add_text("Width", str(width))
                        meta.add_text("Height", str(height))
                        meta.add_text("Seed", str(seed))
                        meta.add_text("Time", f"{generation_time:.1f} сек")
                        image.save(filepath, pnginfo=meta)
                    except:
                        pass
                
                # Обновление интерфейса в основном потоке
                self.root.after(0, self._update_image, image, prompt, negative_prompt, width, height, seed, generation_time)
                
                self.root.after(0, self.show_notification, 
                              f"Генерация завершена за {generation_time:.1f} сек", "success")
                
            else:
                self.root.after(0, self.show_notification, "Ошибка генерации: нет изображений", "error")
            
        except Exception as e:
            self.root.after(0, self.show_notification, f"Ошибка генерации: {str(e)}", "error")
        
        finally:
            self.root.after(0, self._generation_complete)
    
    def _update_image(self, image, prompt, negative_prompt, width, height, seed, generation_time):
        """Обновление изображения в интерфейсе"""
        self.current_image = image
        
        # Изменение размера для отображения
        display_size = (500, 500)
        if image.size[0] > display_size[0] or image.size[1] > display_size[1]:
            image.thumbnail(display_size, Image.Resampling.LANCZOS)
        
        # Конвертация для tkinter
        photo = ImageTk.PhotoImage(image)
        
        # Очистка холста и скрытие оверлея
        self.image_canvas.delete("all")
        self.hide_generation_overlay()
        
        # Отображение изображения
        canvas_width = self.image_canvas.winfo_width() or 500
        canvas_height = self.image_canvas.winfo_height() or 500
        
        x = (canvas_width - image.size[0]) // 2
        y = (canvas_height - image.size[1]) // 2
        
        self.image_canvas.create_image(x, y, anchor='nw', image=photo)
        self.image_canvas.image = photo
        
        # Обновление информации
        info_text = f"✓ Готово!\n"
        info_text += f"Размер: {width}x{height}\n"
        info_text += f"Seed: {seed}\n"
        info_text += f"Время: {generation_time:.1f} сек"
        
        self.image_info_label.config(text=info_text)
    
    def _generation_complete(self):
        """Завершение генерации"""
        self.is_generating = False
        self.generate_btn.itemconfig(self.generate_btn.text_id, text="🚀 ГЕНЕРИРОВАТЬ")
        self.status_label.config(text="✓ Готово")
    
    def save_current_image(self):
        """Сохранение текущего изображения"""
        if not self.current_image:
            self.show_notification("Нет изображения для сохранения", "warning")
            return
        
        filetypes = [
            ('PNG файлы', '*.png'),
            ('JPEG файлы', '*.jpg'),
            ('Все файлы', '*.*')
        ]
        
        filename = filedialog.asksaveasfilename(
            defaultextension='.png',
            filetypes=filetypes,
            initialdir=IMAGES_DIR,
            initialfile=f"generated_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        )
        
        if filename:
            try:
                self.current_image.save(filename)
                self.show_notification(f"Изображение сохранено", "success")
                self.load_gallery()
            except Exception as e:
                self.show_notification(f"Ошибка сохранения", "error")
    
    def clear_image(self):
        """Очистка изображения"""
        self.image_canvas.delete("all")
        self.image_info_label.config(text="Здесь будет отображено сгенерированное изображение")
        self.current_image = None
    
    def load_gallery(self):
        """Загрузка галереи"""
        # Очистка галереи
        for widget in self.gallery_content.winfo_children():
            widget.destroy()
        
        # Получение списка изображений
        image_files = []
        for ext in ['*.png', '*.jpg', '*.jpeg']:
            image_files.extend(Path(IMAGES_DIR).glob(ext))
        
        image_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        if not image_files:
            self.gallery_stats_label.config(text="Галерея пуста")
            return
        
        # Отображение миниатюр
        row, col = 0, 0
        max_cols = 4
        thumb_size = 200
        
        for i, filepath in enumerate(image_files):
            try:
                img = Image.open(filepath)
                img.thumbnail((thumb_size, thumb_size), Image.Resampling.LANCZOS)
                
                photo = ImageTk.PhotoImage(img)
                
                # Создание фрейма для миниатюры
                thumb_frame = tk.Frame(self.gallery_content, 
                                      bg=self.colors['bg_lighter'], 
                                      relief=tk.FLAT, 
                                      bd=1)
                thumb_frame.grid(row=row, column=col, padx=10, pady=10, sticky='nsew')
                
                # Миниатюра
                label = tk.Label(thumb_frame, image=photo, bg=self.colors['bg_lighter'])
                label.image = photo
                label.pack(padx=5, pady=5)
                
                # Имя файла
                filename = filepath.name[:20] + "..." if len(filepath.name) > 20 else filepath.name
                tk.Label(thumb_frame, text=filename, 
                        bg=self.colors['bg_lighter'], 
                        fg=self.colors['text_secondary'],
                        font=('Arial', 8)).pack(padx=5, pady=(0, 5))
                
                # Привязка событий
                label.bind("<Button-1>", lambda e, f=filepath: self.view_image(f))
                thumb_frame.bind("<Button-1>", lambda e, f=filepath: self.view_image(f))
                
                # Обновление позиции
                col += 1
                if col >= max_cols:
                    col = 0
                    row += 1
                
                if i >= 32:  # Ограничение на количество отображаемых изображений
                    break
                    
            except Exception as e:
                continue
        
        # Настройка сетки
        for i in range(max_cols):
            self.gallery_content.grid_columnconfigure(i, weight=1)
        
        self.gallery_stats_label.config(text=f"Найдено изображений: {len(image_files)}")
    
    def view_image(self, filepath):
        """Просмотр изображения в полном размере"""
        try:
            img = Image.open(filepath)
            
            # Создание нового окна
            view_window = tk.Toplevel(self.root)
            view_window.title(f"Просмотр: {filepath.name}")
            view_window.geometry(f"{min(img.width + 40, 900)}x{min(img.height + 100, 700)}")
            view_window.configure(bg=self.colors['bg'])
            
            # Центрирование окна
            view_window.update_idletasks()
            width = view_window.winfo_width()
            height = view_window.winfo_height()
            x = (view_window.winfo_screenwidth() // 2) - (width // 2)
            y = (view_window.winfo_screenheight() // 2) - (height // 2)
            view_window.geometry(f'{width}x{height}+{x}+{y}')
            
            # Изменение размера для отображения
            display_width = min(img.width, 800)
            display_height = min(img.height, 600)
            
            if img.width > display_width or img.height > display_height:
                ratio = min(display_width / img.width, display_height / img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img_display = img.resize(new_size, Image.Resampling.LANCZOS)
            else:
                img_display = img
            
            photo = ImageTk.PhotoImage(img_display)
            
            # Холст для изображения
            canvas = tk.Canvas(view_window, bg=self.colors['bg_light'], highlightthickness=0)
            canvas.pack(fill='both', expand=True, padx=20, pady=20)
            
            canvas.create_image(0, 0, anchor='nw', image=photo)
            canvas.image = photo
            
            # Информация
            info_text = f"Файл: {filepath.name}\n"
            info_text += f"Размер: {img.width}x{img.height}\n"
            
            # Чтение метаданных
            try:
                info = img.info
                if 'Prompt' in info:
                    info_text += f"Промпт: {info['Prompt'][:100]}...\n"
                if 'Seed' in info:
                    info_text += f"Seed: {info['Seed']}\n"
                if 'Time' in info:
                    info_text += f"Время генерации: {info['Time']}"
            except:
                pass
            
            tk.Label(view_window, text=info_text, bg=self.colors['bg'], 
                    fg=self.colors['text_secondary'], justify='left').pack(pady=(0, 20))
            
        except Exception as e:
            self.show_notification(f"Ошибка открытия изображения", "error")
    
    def browse_model(self):
        """Выбор модели через диалоговое окно"""
        filename = filedialog.askopenfilename(
            title="Выберите файл модели",
            filetypes=[("GGUF файлы", "*.gguf"), ("Все файлы", "*.*")],
            initialdir="models"
        )
        
        if filename:
            self.model_path_var.set(filename)
    
    def save_settings(self):
        """Сохранение настроек"""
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
        
        self.save_config()
        
        # Перезагрузка модели если путь изменился
        if self.config['model_path'] != self.model_path_var.get():
            self.load_model()
        
        self.show_notification("Настройки сохранены", "success")
    
    def reset_settings(self):
        """Сброс настроек"""
        if messagebox.askyesno("Сброс настроек", "Вы уверены, что хотите сбросить настройки к заводским?"):
            # Удаляем конфиг файл
            if os.path.exists(CONFIG_FILE):
                os.remove(CONFIG_FILE)
            
            # Перезагружаем конфигурацию
            self.config = self.load_config()
            
            # Обновляем интерфейс
            self.width_var.set(self.config['width'])
            self.height_var.set(self.config['height'])
            self.steps_var.set(self.config['steps'])
            self.cfg_var.set(self.config['cfg_scale'])
            self.threads_var.set(self.config['n_threads'])
            self.model_path_var.set(self.config['model_path'])
            self.auto_save_var.set(self.config['auto_save'])
            self.show_notify_var.set(self.config['show_notifications'])
            
            self.show_notification("Настройки сброшены", "success")
    
    def random_seed(self):
        """Генерация случайного seed"""
        self.seed_var.set(str(random.randint(0, 2**32 - 1)))
    
    def open_images_folder(self):
        """Открытие папки с изображениями"""
        try:
            os.startfile(IMAGES_DIR)
        except:
            try:
                os.system(f'open "{IMAGES_DIR}"')
            except:
                self.show_notification("Не удалось открыть папку", "error")
    
    def show_notification(self, message, type="info"):
        """Показ уведомления"""
        if not self.config['show_notifications']:
            return
        
        # Цвета для разных типов уведомлений
        colors = {
            "info": self.colors['accent'],
            "success": self.colors['success'],
            "warning": self.colors['warning'],
            "error": self.colors['error']
        }
        
        bg_color = colors.get(type, self.colors['accent'])
        
        # Создание окна уведомления
        if self.notification_window and self.notification_window.winfo_exists():
            self.notification_window.destroy()
        
        self.notification_window = tk.Toplevel(self.root)
        self.notification_window.overrideredirect(True)
        self.notification_window.configure(bg=bg_color)
        
        # Позиционирование
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        root_width = self.root.winfo_width()
        
        notif_width = 350
        notif_height = 70
        
        x = root_x + root_width - notif_width - 20
        y = root_y + 20
        
        self.notification_window.geometry(f"{notif_width}x{notif_height}+{x}+{y}")
        
        # Сообщение
        tk.Label(self.notification_window, text=message, bg=bg_color, fg='white',
                font=('Arial', 10), wraplength=330).pack(expand=True, fill='both', padx=15, pady=15)
        
        # Анимация появления
        self.notification_window.attributes('-alpha', 0)
        self.fade_in(self.notification_window)
        
        # Автоматическое закрытие
        self.root.after(3000, lambda: self.fade_out(self.notification_window))
    
    def fade_in(self, window):
        """Анимация появления"""
        alpha = window.attributes('-alpha')
        if alpha < 1:
            alpha += 0.1
            window.attributes('-alpha', alpha)
            self.root.after(20, lambda: self.fade_in(window))
    
    def fade_out(self, window):
        """Анимация исчезновения"""
        if window and window.winfo_exists():
            alpha = window.attributes('-alpha')
            if alpha > 0:
                alpha -= 0.1
                window.attributes('-alpha', alpha)
                self.root.after(20, lambda: self.fade_out(window))
            else:
                window.destroy()
    
    def on_closing(self):
        """Действие при закрытии окна"""
        if self.is_generating:
            if not messagebox.askyesno("Выход", "Генерация еще не завершена. Вы уверены, что хотите выйти?"):
                return
        
        self.save_settings()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = SDApp(root)
    
    # Обработка закрытия окна
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Запуск приложения
    root.mainloop()

if __name__ == "__main__":
    main()
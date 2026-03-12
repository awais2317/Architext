import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, Canvas, Text, Frame, Label, Button, PhotoImage, Scrollbar, simpledialog
from PIL import Image, ImageDraw, ImageTk
from functools import partial
import math
import os
import json
import numpy as np
import torch
import threading
import time
import webbrowser

from functools import partial
import tkinter as tk
from tkinter import ttk, Canvas, Text




from predict import predict_prepare
from prompt2json import prompt2json, updatePrompt
from openai import OpenAI
from floorplan_to_3d_conversion import FloorPlanTo3D

# Load API information
try:
    api_info = json.load(open("api_info.json"))
    client = OpenAI(
        api_key=api_info["api_key"],
        base_url=api_info["base_url"],
    )
except Exception as e:
    print(f"Error loading API information: {e}")
    api_info = {"api_key": "", "base_url": "", "model": ""}
    client = None


class ThemeColors:
    """Class to manage theme colors for the application."""
    PRIMARY = "#4a6fa5"  # Main color for primary elements
    SECONDARY = "#65a9e5"  # Lighter blue for secondary elements
    DARK = "#2c3e50"  # Dark color for text and borders
    LIGHT = "#ecf0f1"  # Light background color
    ACCENT = "#e67e22"  # Orange accent color for highlights
    SUCCESS = "#2ecc71"  # Green for success indicators
    WARNING = "#f39c12"  # Yellow for warnings
    ERROR = "#e74c3c"  # Red for errors

    # Background gradients
    GRADIENT_LIGHT = "#f5f7fa"
    GRADIENT_DARK = "#e0e4e8"

    # Disabled state
    DISABLED = "#bdc3c7"


class CustomButton(tk.Button):
    """Custom styled button class."""

    def __init__(self, parent, text="Button", command=None, width=10, button_type="primary", **kwargs):
        self.button_type = button_type

        if button_type == "primary":
            color = ThemeColors.PRIMARY
            hover_color = "#3d5d8a"  # Darker primary
        elif button_type == "secondary":
            color = ThemeColors.SECONDARY
            hover_color = "#5597d0"  # Darker secondary
        elif button_type == "accent":
            color = ThemeColors.ACCENT
            hover_color = "#d35400"  # Darker accent
        elif button_type == "success":
            color = ThemeColors.SUCCESS
            hover_color = "#27ae60"  # Darker success
        else:
            color = ThemeColors.LIGHT
            hover_color = "#d0d3d4"  # Darker light

        super().__init__(
            parent,
            text=text,
            command=command,
            width=width,
            bg=color,
            fg="white" if button_type != "light" else ThemeColors.DARK,
            relief=tk.FLAT,
            borderwidth=0,
            padx=10,
            pady=5,
            font=("Helvetica", 10),
            cursor="hand2",
            **kwargs
        )

        self.configure(activebackground=hover_color, activeforeground="white")

        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def on_enter(self, e):
        if self.button_type == "primary":
            self.config(bg="#3d5d8a")
        elif self.button_type == "secondary":
            self.config(bg="#5597d0")
        elif self.button_type == "accent":
            self.config(bg="#d35400")
        elif self.button_type == "success":
            self.config(bg="#27ae60")
        else:
            self.config(bg="#d0d3d4")

    def on_leave(self, e):
        if self.button_type == "primary":
            self.config(bg=ThemeColors.PRIMARY)
        elif self.button_type == "secondary":
            self.config(bg=ThemeColors.SECONDARY)
        elif self.button_type == "accent":
            self.config(bg=ThemeColors.ACCENT)
        elif self.button_type == "success":
            self.config(bg=ThemeColors.SUCCESS)
        else:
            self.config(bg=ThemeColors.LIGHT)


class ToolTip:
    """Create a tooltip for a given widget."""

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)

    def show_tooltip(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25

        # Create a toplevel window
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")

        label = tk.Label(self.tooltip, text=self.text, background=ThemeColors.DARK,
                         foreground="white", relief="solid", borderwidth=1,
                         padx=5, pady=2, font=("Helvetica", 9))
        label.pack()

    def hide_tooltip(self, event=None):
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None


class StatusBar(tk.Frame):
    """Status bar to show application status."""

    def __init__(self, master):
        super().__init__(master, height=22, bg=ThemeColors.DARK)
        self.pack(side=tk.BOTTOM, fill=tk.X)

        self.status_label = tk.Label(self, text="Ready", fg=ThemeColors.LIGHT, bg=ThemeColors.DARK,
                                     font=("Helvetica", 9), anchor=tk.W, padx=10)
        self.status_label.pack(side=tk.LEFT, fill=tk.X)

        self.progress_bar = ttk.Progressbar(self, orient="horizontal", length=200, mode="determinate")

    def set_status(self, text, show_progress=False, progress_value=0):
        self.status_label.config(text=text)
        if show_progress:
            self.progress_bar.pack(side=tk.RIGHT, padx=10)
            self.progress_bar["value"] = progress_value
        else:
            self.progress_bar.pack_forget()

    def clear_status(self):
        self.status_label.config(text="Ready")
        self.progress_bar.pack_forget()


class LoadingIndicator:
    """Create a loading animation."""

    def __init__(self, canvas, x, y, radius=20, color=ThemeColors.PRIMARY):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.angle = 0
        self.arc_length = 120  # Length of the arc in degrees
        self.speed = 5
        self.running = False
        self.arc_id = None

    def start(self):
        self.running = True
        self.draw()

    def stop(self):
        self.running = False
        if self.arc_id:
            self.canvas.delete(self.arc_id)
            self.arc_id = None

    def draw(self):
        if not self.running:
            return

        start_angle = self.angle
        end_angle = (self.angle + self.arc_length) % 360

        if self.arc_id:
            self.canvas.delete(self.arc_id)

        # Convert angles to radians for create_arc
        start_angle_rad = math.radians(start_angle)
        end_angle_rad = math.radians(end_angle)

        # Create the arc
        self.arc_id = self.canvas.create_arc(
            self.x - self.radius, self.y - self.radius,
            self.x + self.radius, self.y + self.radius,
            start=start_angle, extent=self.arc_length,
            outline=self.color, width=4, style="arc"
        )

        self.angle = (self.angle + self.speed) % 360
        self.canvas.after(40, self.draw)  # Update every 40ms


class PropertiesPanel(tk.Frame):
    """Panel for displaying and editing properties."""

    def __init__(self, master, app):
        super().__init__(master, bg=ThemeColors.LIGHT, width=250)
        self.app = app

        # Title label for the panel
        title_frame = tk.Frame(self, bg=ThemeColors.PRIMARY, height=30)
        title_frame.pack(fill=tk.X)
        title_label = tk.Label(title_frame, text="Properties", bg=ThemeColors.PRIMARY,
                               fg="white", font=("Helvetica", 11, "bold"))
        title_label.pack(pady=5)

        # Canvas properties
        self.properties_frame = tk.Frame(self, bg=ThemeColors.LIGHT)
        self.properties_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Canvas size
        tk.Label(self.properties_frame, text="Canvas Settings", bg=ThemeColors.LIGHT,
                 font=("Helvetica", 10, "bold")).pack(anchor=tk.W, pady=(0, 5))

        size_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        size_frame.pack(fill=tk.X, pady=2)

        tk.Label(size_frame, text="Size:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        size_values = ["400x400", "600x600", "800x800", "1000x1000"]
        self.size_var = tk.StringVar(value=size_values[0])
        size_dropdown = ttk.Combobox(size_frame, textvariable=self.size_var, values=size_values, width=10)
        size_dropdown.pack(side=tk.RIGHT)
        size_dropdown.bind("<<ComboboxSelected>>", self.on_size_change)

        # Grid settings
        tk.Label(self.properties_frame, text="Grid Settings", bg=ThemeColors.LIGHT,
                 font=("Helvetica", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))

        grid_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        grid_frame.pack(fill=tk.X, pady=2)

        self.show_grid_var = tk.BooleanVar(value=True)
        grid_check = tk.Checkbutton(grid_frame, text="Show Grid", variable=self.show_grid_var,
                                    bg=ThemeColors.LIGHT, command=self.app.toggle_grid)
        grid_check.pack(side=tk.LEFT)

        snap_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        snap_frame.pack(fill=tk.X, pady=2)

        tk.Label(snap_frame, text="Snap Distance:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        self.snap_var = tk.StringVar(value="10")
        snap_entry = ttk.Entry(snap_frame, textvariable=self.snap_var, width=5)
        snap_entry.pack(side=tk.RIGHT)
        snap_entry.bind("<Return>", self.on_snap_change)
        snap_entry.bind("<FocusOut>", self.on_snap_change)

        # Line settings
        tk.Label(self.properties_frame, text="Line Settings", bg=ThemeColors.LIGHT,
                 font=("Helvetica", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))

        line_color_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        line_color_frame.pack(fill=tk.X, pady=2)

        tk.Label(line_color_frame, text="Line Color:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        self.line_color_var = tk.StringVar(value="black")
        color_options = ["black", "blue", "red", "green"]
        line_color_dropdown = ttk.Combobox(line_color_frame, textvariable=self.line_color_var,
                                           values=color_options, width=10)
        line_color_dropdown.pack(side=tk.RIGHT)
        line_color_dropdown.bind("<<ComboboxSelected>>", self.on_line_color_change)

        line_width_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        line_width_frame.pack(fill=tk.X, pady=2)

        tk.Label(line_width_frame, text="Line Width:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        self.line_width_var = tk.StringVar(value="2")
        width_options = ["1", "2", "3", "4", "5"]
        line_width_dropdown = ttk.Combobox(line_width_frame, textvariable=self.line_width_var,
                                           values=width_options, width=10)
        line_width_dropdown.pack(side=tk.RIGHT)
        line_width_dropdown.bind("<<ComboboxSelected>>", self.on_line_width_change)

        # 3D Settings
        tk.Label(self.properties_frame, text="3D Conversion Settings", bg=ThemeColors.LIGHT,
                 font=("Helvetica", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))

        wall_height_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        wall_height_frame.pack(fill=tk.X, pady=2)

        tk.Label(wall_height_frame, text="Wall Height:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        self.wall_height_var = tk.StringVar(value="0.5")
        wall_height_entry = ttk.Entry(wall_height_frame, textvariable=self.wall_height_var, width=5)
        wall_height_entry.pack(side=tk.RIGHT)

        wall_thickness_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        wall_thickness_frame.pack(fill=tk.X, pady=2)

        tk.Label(wall_thickness_frame, text="Wall Thickness:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        self.wall_thickness_var = tk.StringVar(value="0.05")
        wall_thickness_entry = ttk.Entry(wall_thickness_frame, textvariable=self.wall_thickness_var, width=5)
        wall_thickness_entry.pack(side=tk.RIGHT)

        # Model options for LLM
        tk.Label(self.properties_frame, text="LLM Settings", bg=ThemeColors.LIGHT,
                 font=("Helvetica", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))

        model_frame = tk.Frame(self.properties_frame, bg=ThemeColors.LIGHT)
        model_frame.pack(fill=tk.X, pady=2)

        tk.Label(model_frame, text="Model:", bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        model_options = ["llama3:instruct", "gpt-3.5-turbo", "gpt-4o"]
        self.model_var = tk.StringVar(value=api_info.get("model", model_options[0]))
        model_dropdown = ttk.Combobox(model_frame, textvariable=self.model_var,
                                      values=model_options, width=15)
        model_dropdown.pack(side=tk.RIGHT)
        model_dropdown.bind("<<ComboboxSelected>>", self.on_model_change)

        # API settings button
        api_settings_btn = CustomButton(
            self.properties_frame,
            text="API Settings",
            command=self.app.show_api_settings,
            button_type="secondary",
            width=15
        )
        api_settings_btn.pack(pady=10)

        # Apply button
        apply_btn = CustomButton(
            self.properties_frame,
            text="Apply Settings",
            command=self.apply_settings,
            button_type="primary",
            width=15
        )
        apply_btn.pack(pady=5)

    def on_size_change(self, event):
        width, height = map(int, self.size_var.get().split('x'))
        self.app.resize_canvas(width, height)

    def on_snap_change(self, event):
        try:
            snap_value = int(self.snap_var.get())
            self.app.snap_distance = snap_value
        except ValueError:
            self.snap_var.set("10")  # Reset to default if invalid

    def on_line_color_change(self, event):
        self.app.line_color = self.line_color_var.get()

    def on_line_width_change(self, event):
        self.app.line_width = int(self.line_width_var.get())

    def on_model_change(self, event):
        api_info["model"] = self.model_var.get()
        # Save updated API information
        with open("api_info.json", "w") as f:
            json.dump(api_info, f, indent=2)

    def apply_settings(self):
        # Apply all current settings
        self.on_size_change(None)
        self.on_snap_change(None)
        self.on_line_color_change(None)
        self.on_line_width_change(None)
        self.on_model_change(None)

        # Update 3D converter settings
        try:
            wall_height = float(self.wall_height_var.get())
            wall_thickness = float(self.wall_thickness_var.get())

            if hasattr(self.app, 'converter'):
                self.app.converter.wall_height = wall_height
                self.app.converter.wall_thickness = wall_thickness

            self.app.status_bar.set_status("Settings applied successfully")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numbers for wall dimensions")
            self.app.status_bar.set_status("Error applying settings")


class APISettingsDialog(tk.Toplevel):
    """Dialog for configuring API settings."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("API Settings")
        self.geometry("400x300")
        self.configure(bg=ThemeColors.LIGHT)
        self.resizable(False, False)

        # Make dialog modal
        self.transient(parent)
        self.grab_set()

        main_frame = tk.Frame(self, bg=ThemeColors.LIGHT, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = tk.Label(main_frame, text="API Configuration",
                               font=("Helvetica", 12, "bold"),
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        title_label.pack(pady=(0, 20))

        # API key
        key_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        key_frame.pack(fill=tk.X, pady=5)

        key_label = tk.Label(key_frame, text="API Key:", width=10, anchor=tk.W,
                             bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        key_label.pack(side=tk.LEFT)

        self.api_key_var = tk.StringVar(value=api_info.get("api_key", ""))
        self.api_key_entry = ttk.Entry(key_frame, textvariable=self.api_key_var, width=30, show="•")
        self.api_key_entry.pack(side=tk.LEFT, padx=5)

        show_key_btn = CustomButton(
            key_frame, text="👁", command=self.toggle_key_visibility,
            button_type="light", width=2
        )
        show_key_btn.pack(side=tk.LEFT)

        # Base URL
        url_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        url_frame.pack(fill=tk.X, pady=5)

        url_label = tk.Label(url_frame, text="Base URL:", width=10, anchor=tk.W,
                             bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        url_label.pack(side=tk.LEFT)

        self.base_url_var = tk.StringVar(value=api_info.get("base_url", ""))
        base_url_entry = ttk.Entry(url_frame, textvariable=self.base_url_var, width=30)
        base_url_entry.pack(side=tk.LEFT, padx=5)

        # Model selection
        model_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        model_frame.pack(fill=tk.X, pady=5)

        model_label = tk.Label(model_frame, text="Model:", width=10, anchor=tk.W,
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        model_label.pack(side=tk.LEFT)

        model_options = ["llama3:instruct", "gpt-3.5-turbo", "gpt-4o"]
        self.model_var = tk.StringVar(value=api_info.get("model", model_options[0]))
        model_dropdown = ttk.Combobox(model_frame, textvariable=self.model_var,
                                      values=model_options, width=28)
        model_dropdown.pack(side=tk.LEFT, padx=5)

        # Default endpoints
        endpoints_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        endpoints_frame.pack(fill=tk.X, pady=15)

        preset_label = tk.Label(endpoints_frame, text="Presets:",
                                bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        preset_label.pack(anchor=tk.W, pady=(0, 5))

        openai_btn = CustomButton(
            endpoints_frame, text="OpenAI",
            command=lambda: self.set_preset("OpenAI"),
            button_type="secondary", width=10
        )
        openai_btn.pack(side=tk.LEFT, padx=5)

        ollama_btn = CustomButton(
            endpoints_frame, text="Ollama",
            command=lambda: self.set_preset("Ollama"),
            button_type="secondary", width=10
        )
        ollama_btn.pack(side=tk.LEFT, padx=5)

        anthropic_btn = CustomButton(
            endpoints_frame, text="Anthropic",
            command=lambda: self.set_preset("Anthropic"),
            button_type="secondary", width=10
        )
        anthropic_btn.pack(side=tk.LEFT, padx=5)

        # Buttons
        buttons_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        buttons_frame.pack(fill=tk.X, pady=20)

        save_btn = CustomButton(
            buttons_frame, text="Save", command=self.save_settings,
            button_type="primary", width=10
        )
        save_btn.pack(side=tk.RIGHT, padx=5)

        cancel_btn = CustomButton(
            buttons_frame, text="Cancel", command=self.destroy,
            button_type="light", width=10
        )
        cancel_btn.pack(side=tk.RIGHT, padx=5)

        # Test connection button
        test_btn = CustomButton(
            buttons_frame, text="Test Connection",
            command=self.test_connection,
            button_type="accent", width=15
        )
        test_btn.pack(side=tk.LEFT, padx=5)

        # Status label for connection test
        self.status_label = tk.Label(main_frame, text="",
                                     bg=ThemeColors.LIGHT, fg=ThemeColors.SUCCESS)
        self.status_label.pack(anchor=tk.W, pady=5)

        # Center the dialog
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.parent.winfo_width() // 2) - (width // 2) + self.parent.winfo_x()
        y = (self.parent.winfo_height() // 2) - (height // 2) + self.parent.winfo_y()
        self.geometry(f"{width}x{height}+{x}+{y}")

        # Key visibility flag
        self.show_key = False

    def toggle_key_visibility(self):
        self.show_key = not self.show_key
        self.api_key_entry.config(show="" if self.show_key else "•")

    def set_preset(self, preset):
        if preset == "OpenAI":
            self.base_url_var.set("https://api.openai.com/v1")
            self.model_var.set("gpt-3.5-turbo")
        elif preset == "Ollama":
            self.base_url_var.set("http://localhost:11434/v1")
            self.model_var.set("llama3:instruct")
        elif preset == "Anthropic":
            self.base_url_var.set("https://api.anthropic.com/v1")
            self.model_var.set("claude-3-opus-20240229")

    def save_settings(self):
        global api_info, client

        api_info["api_key"] = self.api_key_var.get()
        api_info["base_url"] = self.base_url_var.get()
        api_info["model"] = self.model_var.get()

        try:
            with open("api_info.json", "w") as f:
                json.dump(api_info, f, indent=2)

            # Update client
            client = OpenAI(
                api_key=api_info["api_key"],
                base_url=api_info["base_url"],
            )

            messagebox.showinfo("Success", "API settings saved successfully")
            self.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save API settings: {e}")

    def test_connection(self):
        try:
            # Create temporary client with current settings
            temp_client = OpenAI(
                api_key=self.api_key_var.get(),
                base_url=self.base_url_var.get(),
            )

            # Simple test request
            response = temp_client.chat.completions.create(
                model=self.model_var.get(),
                messages=[{"role": "user", "content": "Hello, are you working?"}],
                max_tokens=5
            )

            # If we get here, the connection was successful
            self.status_label.config(
                text="✓ Connection successful",
                fg=ThemeColors.SUCCESS
            )

        except Exception as e:
            print(f"Connection test error: {e}")
            self.status_label.config(
                text=f"✗ Connection failed: {str(e)[:50]}...",
                fg=ThemeColors.ERROR
            )


class TextPromptPanel(tk.Frame):
    """Panel for entering and managing text prompts."""

    def __init__(self, master, app):
        super().__init__(master, bg=ThemeColors.LIGHT)
        self.app = app

        # Main frame
        main_frame = tk.Frame(self, bg=ThemeColors.LIGHT, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = tk.Label(main_frame, text="Text Prompt",
                               font=("Helvetica", 11, "bold"),
                               bg=ThemeColors.LIGHT)
        title_label.pack(anchor=tk.W)

        description_label = tk.Label(main_frame,
                                     text="Describe the rooms and layout you want to generate:",
                                     bg=ThemeColors.LIGHT, fg=ThemeColors.DARK,
                                     font=("Helvetica", 9), anchor=tk.W)
        description_label.pack(anchor=tk.W, pady=(5, 0))

        # Text entry with scrollbar
        text_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.text_input = Text(text_frame, width=40, height=6,
                               font=("Helvetica", 10), wrap=tk.WORD,
                               bg=ThemeColors.GRADIENT_LIGHT,
                               fg=ThemeColors.DARK)
        self.text_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient="vertical",
                                  command=self.text_input.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_input.config(yscrollcommand=scrollbar.set)

        # Default example text
        default_text = "A modern apartment with a living room, master bedroom, kitchen, bathroom, and a balcony. The living room should be in the center with the kitchen nearby."
        self.text_input.insert("1.0", default_text)

        # Prompt templates
        templates_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        templates_frame.pack(fill=tk.X, pady=5)

        templates_label = tk.Label(templates_frame, text="Quick Prompts:",
                                   bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        templates_label.pack(side=tk.LEFT)

        # Template buttons
        apartment_btn = CustomButton(
            templates_frame, text="Apartment", width=8,
            command=lambda: self.use_template("apartment"),
            button_type="secondary"
        )
        apartment_btn.pack(side=tk.LEFT, padx=2)

        house_btn = CustomButton(
            templates_frame, text="House", width=8,
            command=lambda: self.use_template("house"),
            button_type="secondary"
        )
        house_btn.pack(side=tk.LEFT, padx=2)

        office_btn = CustomButton(
            templates_frame, text="Office", width=8,
            command=lambda: self.use_template("office"),
            button_type="secondary"
        )
        office_btn.pack(side=tk.LEFT, padx=2)

        # Action buttons
        buttons_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        buttons_frame.pack(fill=tk.X, pady=10)

        clear_btn = CustomButton(
            buttons_frame, text="Clear", width=8,
            command=self.clear_text,
            button_type="light"
        )
        clear_btn.pack(side=tk.LEFT)

        self.save_btn = CustomButton(
            buttons_frame, text="Save Prompt", width=12,
            command=self.save_prompt,
            button_type="secondary"
        )
        self.save_btn.pack(side=tk.RIGHT)

        # Saved prompts
        saved_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        saved_frame.pack(fill=tk.X, pady=5)

        saved_label = tk.Label(saved_frame, text="Saved Prompts:",
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK,
                               font=("Helvetica", 10, "bold"))
        saved_label.pack(anchor=tk.W)

        # Listbox with scrollbar for saved prompts
        list_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.prompts_listbox = tk.Listbox(list_frame, height=5,
                                          font=("Helvetica", 9),
                                          bg=ThemeColors.GRADIENT_LIGHT,
                                          fg=ThemeColors.DARK,
                                          selectbackground=ThemeColors.PRIMARY,
                                          selectforeground="white")
        self.prompts_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar2 = ttk.Scrollbar(list_frame, orient="vertical",
                                   command=self.prompts_listbox.yview)
        scrollbar2.pack(side=tk.RIGHT, fill=tk.Y)
        self.prompts_listbox.config(yscrollcommand=scrollbar2.set)

        # Bind double-click event to load prompt
        self.prompts_listbox.bind("<Double-Button-1>", self.load_selected_prompt)

        # Delete selected prompt button
        delete_btn = CustomButton(
            main_frame, text="Delete Selected", width=12,
            command=self.delete_selected_prompt,
            button_type="accent"
        )
        delete_btn.pack(anchor=tk.W, pady=5)

        # Load saved prompts
        self.load_saved_prompts()

    def use_template(self, template_type):
        """Use a predefined template."""
        templates = {
            "apartment": "A modern apartment with a living room, master bedroom, kitchen, bathroom, and a balcony. The living room should be in the center with the kitchen nearby.",
            "house": "A two-story house with a living room, kitchen, dining room, and bathroom on the first floor. Upstairs there should be a master bedroom, two smaller bedrooms, and another bathroom.",
            "office": "An office space with a reception area, main office room, meeting room, small kitchen area, and bathroom. The reception should be near the entrance with the meeting room adjacent."
        }

        self.text_input.delete("1.0", tk.END)
        self.text_input.insert("1.0", templates.get(template_type, ""))

    def clear_text(self):
        """Clear the text input."""
        self.text_input.delete("1.0", tk.END)

    def save_prompt(self):
        """Save the current prompt."""
        prompt = self.text_input.get("1.0", tk.END).strip()

        if not prompt:
            messagebox.showinfo("Info", "Please enter a prompt to save")
            return

        # Get prompt name from user
        prompt_name = simpledialog.askstring("Save Prompt", "Enter a name for this prompt:")

        if not prompt_name:
            return

        # Load existing prompts
        prompts = self.load_prompts_data()

        # Add new prompt
        prompts[prompt_name] = prompt

        # Save prompts
        try:
            with open("saved_prompts.json", "w") as f:
                json.dump(prompts, f, indent=2)

            self.load_saved_prompts()
            messagebox.showinfo("Success", f"Prompt '{prompt_name}' saved successfully")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save prompt: {e}")

    def load_prompts_data(self):
        """Load prompts data from file."""
        try:
            with open("saved_prompts.json", "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def load_saved_prompts(self):
        """Load saved prompts into listbox."""
        self.prompts_listbox.delete(0, tk.END)

        prompts = self.load_prompts_data()

        for name in prompts.keys():
            self.prompts_listbox.insert(tk.END, name)

    def load_selected_prompt(self, event=None):
        """Load the selected prompt from the listbox."""
        if not self.prompts_listbox.curselection():
            return

        selected_index = self.prompts_listbox.curselection()[0]
        prompt_name = self.prompts_listbox.get(selected_index)

        prompts = self.load_prompts_data()
        prompt_text = prompts.get(prompt_name, "")

        self.text_input.delete("1.0", tk.END)
        self.text_input.insert("1.0", prompt_text)

    def delete_selected_prompt(self):
        """Delete the selected prompt."""
        if not self.prompts_listbox.curselection():
            messagebox.showinfo("Info", "Please select a prompt to delete")
            return

        selected_index = self.prompts_listbox.curselection()[0]
        prompt_name = self.prompts_listbox.get(selected_index)

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete prompt '{prompt_name}'?"):
            prompts = self.load_prompts_data()

            if prompt_name in prompts:
                del prompts[prompt_name]

                try:
                    with open("saved_prompts.json", "w") as f:
                        json.dump(prompts, f, indent=2)

                    self.load_saved_prompts()
                    messagebox.showinfo("Success", f"Prompt '{prompt_name}' deleted successfully")

                except Exception as e:
                    messagebox.showerror("Error", f"Failed to delete prompt: {e}")

    def get_current_prompt(self):
        """Get the current prompt text."""
        return self.text_input.get("1.0", tk.END).strip()


class DrawingApp:
    """Main application class for the floor plan generator."""

    def __init__(self, root):
        self.root = root
        self.root.title("Enhanced Floor Plan Generator")

        # Set initial canvas dimensions
        self.canvas_width = 400
        self.canvas_height = 400

        # Initialize drawing parameters
        self.drawing_enabled = False
        self.last_point = None
        self.lines = []
        self.image = None
        self.image_draw = None
        self.binary_image = None
        self.text_history = []
        self.line_color = "black"
        self.line_width = 2
        self.snap_distance = 10
        self.show_grid = True
        self.grid_size = 20

        # 3D model attributes
        self.scene = None
        self.converter = FloorPlanTo3D()

        # Set up the main window
        self.root.configure(bg=ThemeColors.DARK)
        self.root.minsize(1200, 700)

        # Create main panel structure
        self.setup_ui()

        # Initialize the trainer for prediction
        try:
            self.trainer = predict_prepare()
        except Exception as e:
            print(f"Error initializing prediction model: {e}")
            messagebox.showerror("Error", f"Failed to initialize prediction model: {e}")

        # Set up key bindings
        self.setup_bindings()

        # Initial image setup
        self.setup_image()

        # Draw initial grid
        if self.show_grid:
            self.draw_grid()

        # Setup loading indicator
        self.loading_indicator = LoadingIndicator(self.canvas, self.canvas_width // 2, self.canvas_height // 2)

    def setup_ui(self):
        """Set up the main UI components with comprehensive layout and functionality."""
        # Create main container
        main_container = tk.Frame(self.root, bg=ThemeColors.LIGHT)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Top toolbar
        toolbar = tk.Frame(main_container, bg=ThemeColors.DARK, height=40)
        toolbar.pack(fill=tk.X, pady=(0, 10))

        # Logo or application name
        logo_label = tk.Label(toolbar, text="Enhanced Floor Plan Generator",
                              font=("Helvetica", 12, "bold"),
                              bg=ThemeColors.DARK, fg="white")
        logo_label.pack(side=tk.LEFT, padx=10)

        # File operations buttons
        file_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        file_frame.pack(side=tk.LEFT, padx=20)

        # New button
        new_btn = CustomButton(
            file_frame, text="New", command=self.clear_canvas,
            button_type="primary", width=6
        )
        new_btn.pack(side=tk.LEFT, padx=2)

        # Save button (added as class attribute)
        self.save_button = CustomButton(
            file_frame, text="Save", command=self.save_image,
            button_type="primary", width=6
        )
        self.save_button.pack(side=tk.LEFT, padx=2)

        # Load button
        load_btn = CustomButton(
            file_frame, text="Load", command=self.load_image,
            button_type="primary", width=6
        )
        load_btn.pack(side=tk.LEFT, padx=2)

        # Template management button
        templates_btn = CustomButton(
            file_frame, text="Templates", command=self.open_template_manager,
            button_type="primary", width=8
        )
        templates_btn.pack(side=tk.LEFT, padx=2)

        # Central area with canvas and panels
        central_area = tk.Frame(main_container, bg=ThemeColors.LIGHT)
        central_area.pack(fill=tk.BOTH, expand=True, pady=10)

        # Left properties panel
        self.properties_panel = PropertiesPanel(central_area, self)
        self.properties_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Center canvas frame
        canvas_frame = tk.Frame(central_area, bg=ThemeColors.LIGHT)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Create navigation toolbar for canvas
        nav_frame = tk.Frame(canvas_frame, bg=ThemeColors.DARK, height=30)
        nav_frame.pack(fill=tk.X)

        # Canvas navigation controls
        pan_btn = CustomButton(
            nav_frame, text="Pan", command=self.toggle_pan_mode,
            button_type="secondary", width=6
        )
        pan_btn.pack(side=tk.LEFT, padx=2, pady=2)

        self.draw_mode_button = CustomButton(
            nav_frame, text="Draw", command=self.toggle_draw_mode,
            button_type="secondary", width=6
        )
        self.draw_mode_button.pack(side=tk.LEFT, padx=2, pady=2)

        zoom_in_btn = CustomButton(
            nav_frame, text="Zoom +", command=lambda: self.zoom_canvas(1.2),
            button_type="secondary", width=6
        )
        zoom_in_btn.pack(side=tk.LEFT, padx=2, pady=2)

        zoom_out_btn = CustomButton(
            nav_frame, text="Zoom -", command=lambda: self.zoom_canvas(0.8),
            button_type="secondary", width=6
        )
        zoom_out_btn.pack(side=tk.LEFT, padx=2, pady=2)

        reset_view_btn = CustomButton(
            nav_frame, text="Reset View", command=self.reset_canvas_view,
            button_type="secondary", width=10
        )
        reset_view_btn.pack(side=tk.LEFT, padx=2, pady=2)

        # Canvas with scrollbars
        canvas_container = tk.Frame(canvas_frame, bg=ThemeColors.LIGHT)
        canvas_container.pack(fill=tk.BOTH, expand=True)

        self.canvas = Canvas(
            canvas_container,
            bg="white",
            width=self.canvas_width,
            height=self.canvas_height,
            scrollregion=(0, 0, self.canvas_width, self.canvas_height)
        )

        h_scrollbar = ttk.Scrollbar(canvas_container, orient="horizontal", command=self.canvas.xview)
        v_scrollbar = ttk.Scrollbar(canvas_container, orient="vertical", command=self.canvas.yview)

        self.canvas.config(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)

        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Right panels (stacked)
        right_panels = tk.Frame(central_area, bg=ThemeColors.LIGHT)
        right_panels.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        # Room legend panel
        self.room_legend = RoomLegendPanel(right_panels)
        self.room_legend.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Text prompt panel
        self.text_prompt_panel = TextPromptPanel(right_panels, self)
        self.text_prompt_panel.pack(fill=tk.BOTH, expand=True)

        # Generation buttons frame
        gen_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        gen_frame.pack(side=tk.LEFT, padx=10)

        # Generate button
        self.generate_button = CustomButton(
            gen_frame, text="Generate",
            command=partial(self.generate_image, repredict=False),
            button_type="accent", width=8
        )
        self.generate_button.pack(side=tk.LEFT, padx=2)

        # Regenerate button
        self.regenerate_button = CustomButton(
            gen_frame, text="Regenerate",
            command=partial(self.generate_image, repredict=True),
            button_type="accent", width=10
        )
        self.regenerate_button.pack(side=tk.LEFT, padx=2)
        self.regenerate_button.config(state=tk.DISABLED)

        # 3D conversion buttons frame
        conversion_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        conversion_frame.pack(side=tk.LEFT, padx=10)

        # Convert to 3D button
        self.convert_3d_button = CustomButton(
            conversion_frame, text="Convert to 3D",
            command=self.convert_to_3d,
            button_type="success", width=12
        )
        self.convert_3d_button.pack(side=tk.LEFT, padx=2)
        self.convert_3d_button.config(state=tk.DISABLED)

        # Save OBJ button
        self.save_obj_button = CustomButton(
            conversion_frame, text="Save OBJ",
            command=self.save_obj,
            button_type="success", width=8
        )
        self.save_obj_button.pack(side=tk.LEFT, padx=2)
        self.save_obj_button.config(state=tk.DISABLED)

        # Help button (right-aligned)
        help_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        help_frame.pack(side=tk.RIGHT, padx=10)

        help_btn = CustomButton(
            help_frame, text="Help", command=self.show_help,
            button_type="light", width=6
        )
        help_btn.pack(side=tk.RIGHT, padx=2)

        # Backup text input (hidden)
        backup_text_frame = tk.Frame(main_container, bg=ThemeColors.LIGHT, height=0)
        backup_text_frame.pack_forget()

        self.text_input = Text(backup_text_frame, height=0, width=0)
        self.text_input.pack_forget()

        # Status bar
        self.status_bar = StatusBar(main_container)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)


    # def setup_ui(self):
    #     """Set up the main UI components with comprehensive scrollability."""
    #     # Create main container with scrollbars
    #     main_container = tk.Frame(self.root, bg=ThemeColors.LIGHT)
    #     main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    #
    #     # Vertical scrollbar for main container
    #     v_scrollbar = ttk.Scrollbar(self.root, orient="vertical")
    #     v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    #
    #     # Horizontal scrollbar for main container
    #     h_scrollbar = ttk.Scrollbar(self.root, orient="horizontal")
    #     h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
    #
    #     # Canvas to hold the main container
    #     main_canvas = tk.Canvas(
    #         self.root,
    #         bg=ThemeColors.LIGHT,
    #         yscrollcommand=v_scrollbar.set,
    #         xscrollcommand=h_scrollbar.set
    #     )
    #     main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    #
    #     # Configure scrollbars
    #     v_scrollbar.config(command=main_canvas.yview)
    #     h_scrollbar.config(command=main_canvas.xview)
    #
    #     # Frame inside canvas to hold actual content
    #     scrollable_frame = tk.Frame(main_canvas, bg=ThemeColors.LIGHT)
    #     main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    #
    #     # Top toolbar
    #     toolbar_frame = tk.Frame(scrollable_frame, bg=ThemeColors.DARK)
    #     toolbar_frame.pack(fill=tk.X, pady=(0, 10))
    #     self.setup_toolbar(toolbar_frame)
    #
    #     # Central area with canvas and panels
    #     central_area = tk.Frame(scrollable_frame, bg=ThemeColors.LIGHT)
    #     central_area.pack(fill=tk.BOTH, expand=True, pady=10)
    #
    #     # Left side (Properties and Canvas)
    #     left_side = tk.Frame(central_area, bg=ThemeColors.LIGHT)
    #     left_side.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
    #
    #     # Vertical scrollbar for left side
    #     left_v_scrollbar = ttk.Scrollbar(left_side, orient="vertical")
    #     left_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    #
    #     # Canvas for left side
    #     left_canvas = tk.Canvas(
    #         left_side,
    #         bg=ThemeColors.LIGHT,
    #         yscrollcommand=left_v_scrollbar.set
    #     )
    #     left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    #
    #     # Configure left scrollbar
    #     left_v_scrollbar.config(command=left_canvas.yview)
    #
    #     # Frame for left side content
    #     left_frame = tk.Frame(left_canvas, bg=ThemeColors.LIGHT)
    #     left_canvas.create_window((0, 0), window=left_frame, anchor="nw")
    #
    #     # Properties Panel
    #     self.properties_panel = PropertiesPanel(left_frame, self)
    #     self.properties_panel.pack(fill=tk.X, padx=5, pady=5)
    #
    #     # Canvas Frame
    #     canvas_frame = tk.Frame(left_frame, bg=ThemeColors.LIGHT)
    #     canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    #
    #     # Canvas Navigation Toolbar
    #     nav_frame = tk.Frame(canvas_frame, bg=ThemeColors.DARK, height=30)
    #     nav_frame.pack(fill=tk.X)
    #
    #     # Canvas Navigation Buttons
    #     nav_buttons = [
    #         ("Pan", self.toggle_pan_mode),
    #         ("Draw", self.toggle_draw_mode),
    #         ("Zoom +", lambda: self.zoom_canvas(1.2)),
    #         ("Zoom -", lambda: self.zoom_canvas(0.8)),
    #         ("Reset View", self.reset_canvas_view)
    #     ]
    #
    #     for text, command in nav_buttons:
    #         btn = CustomButton(
    #             nav_frame, text=text, command=command,
    #             button_type="secondary", width=6
    #         )
    #         btn.pack(side=tk.LEFT, padx=2, pady=2)
    #
    #     # Canvas with Scrollbars
    #     canvas_container = tk.Frame(canvas_frame, bg=ThemeColors.LIGHT)
    #     canvas_container.pack(fill=tk.BOTH, expand=True)
    #
    #     self.canvas = Canvas(
    #         canvas_container,
    #         bg="white",
    #         width=self.canvas_width,
    #         height=self.canvas_height,
    #         scrollregion=(0, 0, self.canvas_width, self.canvas_height)
    #     )
    #
    #     canvas_h_scrollbar = ttk.Scrollbar(canvas_container, orient="horizontal", command=self.canvas.xview)
    #     canvas_v_scrollbar = ttk.Scrollbar(canvas_container, orient="vertical", command=self.canvas.yview)
    #
    #     self.canvas.config(xscrollcommand=canvas_h_scrollbar.set, yscrollcommand=canvas_v_scrollbar.set)
    #
    #     canvas_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
    #     canvas_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    #     self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    #
    #     # Right side container
    #     right_side = tk.Frame(central_area, bg=ThemeColors.LIGHT)
    #     right_side.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
    #
    #     # Vertical scrollbar for right side
    #     right_v_scrollbar = ttk.Scrollbar(right_side, orient="vertical")
    #     right_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    #
    #     # Canvas for right side
    #     right_canvas = tk.Canvas(
    #         right_side,
    #         bg=ThemeColors.LIGHT,
    #         yscrollcommand=right_v_scrollbar.set
    #     )
    #     right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    #
    #     # Configure right scrollbar
    #     right_v_scrollbar.config(command=right_canvas.yview)
    #
    #     # Frame for right side content
    #     right_frame = tk.Frame(right_canvas, bg=ThemeColors.LIGHT)
    #     right_canvas.create_window((0, 0), window=right_frame, anchor="nw")
    #
    #     # Room Legend Panel with Scrollbar
    #     room_legend_container = tk.Frame(right_frame, bg=ThemeColors.LIGHT)
    #     room_legend_container.pack(fill=tk.X, padx=5, pady=5)
    #
    #     # Vertical scrollbar for Room Legend
    #     room_legend_v_scrollbar = ttk.Scrollbar(room_legend_container, orient="vertical")
    #     room_legend_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    #
    #     # Canvas for Room Legend
    #     room_legend_canvas = tk.Canvas(
    #         room_legend_container,
    #         bg=ThemeColors.LIGHT,
    #         yscrollcommand=room_legend_v_scrollbar.set,
    #         height=200  # Optional: set a fixed height
    #     )
    #     room_legend_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    #
    #     # Configure Room Legend scrollbar
    #     room_legend_v_scrollbar.config(command=room_legend_canvas.yview)
    #
    #     # Frame inside canvas to hold Room Legend content
    #     room_legend_frame = tk.Frame(room_legend_canvas, bg=ThemeColors.LIGHT)
    #     room_legend_canvas.create_window((0, 0), window=room_legend_frame, anchor="nw")
    #
    #     # Create Room Legend Panel inside the scrollable frame
    #     self.room_legend = RoomLegendPanel(room_legend_frame)
    #     self.room_legend.pack(fill=tk.X)
    #
    #     # Text Prompt Panel
    #     self.text_prompt_panel = TextPromptPanel(right_frame, self)
    #     self.text_prompt_panel.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    #
    #     # Status bar
    #     self.status_bar = StatusBar(scrollable_frame)
    #     self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    #
    #     # Update scroll regions when content changes
    #     def on_left_configure(event):
    #         left_canvas.configure(scrollregion=left_canvas.bbox("all"))
    #
    #     def on_right_configure(event):
    #         right_canvas.configure(scrollregion=right_canvas.bbox("all"))
    #
    #     def on_main_configure(event):
    #         main_canvas.configure(scrollregion=main_canvas.bbox("all"))
    #
    #     def on_room_legend_configure(event):
    #         room_legend_canvas.configure(scrollregion=room_legend_canvas.bbox("all"))
    #
    #     left_frame.bind("<Configure>", on_left_configure)
    #     right_frame.bind("<Configure>", on_right_configure)
    #     scrollable_frame.bind("<Configure>", on_main_configure)
    #     room_legend_frame.bind("<Configure>", on_room_legend_configure)
    #
    #     # Backup text input (hidden)
    #     text_frame = tk.Frame(scrollable_frame, bg=ThemeColors.LIGHT, height=0)
    #     text_frame.pack_forget()
    #
    #     self.text_input = Text(text_frame, height=0, width=0)
    #     self.text_input.pack_forget()

    def use_template(self, template_type):
        """Use a predefined template."""
        templates = {
            "apartment": "A modern apartment with a living room, master bedroom, kitchen, bathroom, and a balcony. The living room should be in the center with the kitchen nearby.",
            "house": "A two-story house with a living room, kitchen, dining room, and bathroom on the first floor. Upstairs there should be a master bedroom, two smaller bedrooms, and another bathroom.",
            "office": "An office space with a reception area, main office room, meeting room, small kitchen area, and bathroom. The reception should be near the entrance with the meeting room adjacent."
        }

        self.text_input.delete("1.0", tk.END)
        self.text_input.insert("1.0", templates.get(template_type, ""))

    def clear_text_input(self):
        """Clear the text input."""
        self.text_input.delete("1.0", tk.END)

class TemplateManager(tk.Toplevel):
    """Window for managing floor plan templates."""

    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.title("Template Manager")
        self.geometry("600x500")
        self.configure(bg=ThemeColors.LIGHT)
        self.templates_dir = "templates"

        # Create templates directory if it doesn't exist
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir)

        # Create main frame
        main_frame = tk.Frame(self, bg=ThemeColors.LIGHT, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = tk.Label(main_frame, text="Floor Plan Templates",
                               font=("Helvetica", 14, "bold"),
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        title_label.pack(pady=(0, 20))

        # Split into two columns
        columns_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        columns_frame.pack(fill=tk.BOTH, expand=True)

        # Template list (left column)
        list_frame = tk.Frame(columns_frame, bg=ThemeColors.LIGHT, width=200)
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))

        list_label = tk.Label(list_frame, text="Available Templates",
                              font=("Helvetica", 11, "bold"),
                              bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        list_label.pack(anchor=tk.W, pady=(0, 10))

        # Listbox with scrollbar
        list_container = tk.Frame(list_frame, bg=ThemeColors.LIGHT)
        list_container.pack(fill=tk.BOTH, expand=True)

        self.template_listbox = tk.Listbox(list_container, width=25, height=15,
                                           font=("Helvetica", 10),
                                           bg=ThemeColors.GRADIENT_LIGHT,
                                           fg=ThemeColors.DARK,
                                           selectbackground=ThemeColors.PRIMARY,
                                           selectforeground="white")
        self.template_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_container, orient="vertical",
                                  command=self.template_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.template_listbox.config(yscrollcommand=scrollbar.set)

        # Buttons for template management
        buttons_frame = tk.Frame(list_frame, bg=ThemeColors.LIGHT)
        buttons_frame.pack(fill=tk.X, pady=10)

        load_btn = CustomButton(
            buttons_frame, text="Load", command=self.load_template,
            button_type="primary", width=8
        )
        load_btn.pack(side=tk.LEFT, padx=2)

        delete_btn = CustomButton(
            buttons_frame, text="Delete", command=self.delete_template,
            button_type="accent", width=8
        )
        delete_btn.pack(side=tk.RIGHT, padx=2)

        # Preview area (right column)
        preview_frame = tk.Frame(columns_frame, bg=ThemeColors.LIGHT)
        preview_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        preview_label = tk.Label(preview_frame, text="Template Preview",
                                 font=("Helvetica", 11, "bold"),
                                 bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        preview_label.pack(anchor=tk.W, pady=(0, 10))

        self.preview_canvas = Canvas(preview_frame, width=300, height=300, bg="white")
        self.preview_canvas.pack(pady=10)

        # Save current as template
        save_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT, pady=10)
        save_frame.pack(fill=tk.X)

        tk.Label(save_frame, text="Save current floor plan as template:",
                 bg=ThemeColors.LIGHT).pack(side=tk.LEFT)

        self.template_name_var = tk.StringVar()
        name_entry = ttk.Entry(save_frame, textvariable=self.template_name_var, width=20)
        name_entry.pack(side=tk.LEFT, padx=10)

        save_btn = CustomButton(
            save_frame, text="Save Template", command=self.save_template,
            button_type="success"
        )
        save_btn.pack(side=tk.LEFT)

        # Close button
        close_btn = CustomButton(
            main_frame, text="Close", command=self.destroy,
            button_type="light", width=10
        )
        close_btn.pack(pady=10)

        # Load template list
        self.load_template_list()

        # Bind listbox selection
        self.template_listbox.bind("<<ListboxSelect>>", self.show_template_preview)

    def load_template_list(self):
        """Load the list of available templates."""
        self.template_listbox.delete(0, tk.END)

        if not os.path.exists(self.templates_dir):
            return

        templates = [f for f in os.listdir(self.templates_dir) if f.endswith('.json')]
        for template in templates:
            name = template.replace('.json', '')
            self.template_listbox.insert(tk.END, name)

    def show_template_preview(self, event):
        """Show preview of the selected template."""
        if not self.template_listbox.curselection():
            return

        selected_index = self.template_listbox.curselection()[0]
        template_name = self.template_listbox.get(selected_index)
        template_path = os.path.join(self.templates_dir, f"{template_name}.json")

        try:
            with open(template_path, 'r') as f:
                template_data = json.load(f)

            # Clear canvas
            self.preview_canvas.delete("all")

            # Draw preview
            canvas_width = self.preview_canvas.winfo_width()
            canvas_height = self.preview_canvas.winfo_height()

            # Draw lines
            for line in template_data.get('lines', []):
                x1, y1 = line[0]
                x2, y2 = line[1]

                # Scale to fit preview canvas
                scale_x = canvas_width / template_data.get('canvas_width', 400)
                scale_y = canvas_height / template_data.get('canvas_height', 400)

                self.preview_canvas.create_line(
                    x1 * scale_x, y1 * scale_y,
                    x2 * scale_x, y2 * scale_y,
                    fill=template_data.get('line_color', 'black'),
                    width=template_data.get('line_width', 2)
                )

            # Show template metadata
            metadata_text = f"Size: {template_data.get('canvas_width', 400)}x{template_data.get('canvas_height', 400)}"
            self.preview_canvas.create_text(
                10, 10, anchor=tk.NW, text=metadata_text,
                fill=ThemeColors.DARK, font=("Helvetica", 8)
            )

        except Exception as e:
            print(f"Error loading template preview: {e}")

    def save_template(self):
        """Save the current floor plan as a template."""
        name = self.template_name_var.get().strip()

        if not name:
            messagebox.showerror("Error", "Please enter a template name")
            return

        if not self.app.lines:
            messagebox.showerror("Error", "No floor plan to save")
            return

        template_data = {
            'lines': self.app.lines,
            'canvas_width': self.app.canvas_width,
            'canvas_height': self.app.canvas_height,
            'line_color': self.app.line_color,
            'line_width': self.app.line_width
        }

        # Ensure templates directory exists
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir)

        # Save template
        template_path = os.path.join(self.templates_dir, f"{name}.json")

        try:
            with open(template_path, 'w') as f:
                json.dump(template_data, f, indent=2)

            messagebox.showinfo("Success", f"Template '{name}' saved successfully")
            self.template_name_var.set("")
            self.load_template_list()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save template: {e}")

    def load_template(self):
        """Load the selected template into the main application."""
        if not self.template_listbox.curselection():
            messagebox.showinfo("Info", "Please select a template to load")
            return

        selected_index = self.template_listbox.curselection()[0]
        template_name = self.template_listbox.get(selected_index)
        template_path = os.path.join(self.templates_dir, f"{template_name}.json")

        try:
            with open(template_path, 'r') as f:
                template_data = json.load(f)

            # Confirm if current work should be discarded
            if self.app.lines and messagebox.askyesno(
                    "Confirm Load",
                    "Loading a template will discard your current work. Continue?"
            ):
                self.app.clear_canvas()

                # Resize canvas if needed
                canvas_width = template_data.get('canvas_width', 400)
                canvas_height = template_data.get('canvas_height', 400)
                if (canvas_width != self.app.canvas_width or
                        canvas_height != self.app.canvas_height):
                    self.app.resize_canvas(canvas_width, canvas_height)

                # Set properties
                self.app.line_color = template_data.get('line_color', 'black')
                self.app.line_width = template_data.get('line_width', 2)
                self.app.properties_panel.line_color_var.set(self.app.line_color)
                self.app.properties_panel.line_width_var.set(str(self.app.line_width))

                # Load lines
                self.app.lines = template_data.get('lines', [])
                self.app.redraw_canvas()

                messagebox.showinfo("Success", f"Template '{template_name}' loaded successfully")
                self.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load template: {e}")

    def delete_template(self):
        """Delete the selected template."""
        if not self.template_listbox.curselection():
            messagebox.showinfo("Info", "Please select a template to delete")
            return

        selected_index = self.template_listbox.curselection()[0]
        template_name = self.template_listbox.get(selected_index)
        template_path = os.path.join(self.templates_dir, f"{template_name}.json")

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete template '{template_name}'?"):
            try:
                os.remove(template_path)
                messagebox.showinfo("Success", f"Template '{template_name}' deleted successfully")
                self.load_template_list()
                self.preview_canvas.delete("all")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete template: {e}")


class APISettingsDialog(tk.Toplevel):
    """Dialog for configuring API settings."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("API Settings")
        self.geometry("400x300")
        self.configure(bg=ThemeColors.LIGHT)
        self.resizable(False, False)

        # Make dialog modal
        self.transient(parent)
        self.grab_set()

        main_frame = tk.Frame(self, bg=ThemeColors.LIGHT, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = tk.Label(main_frame, text="API Configuration",
                               font=("Helvetica", 12, "bold"),
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        title_label.pack(pady=(0, 20))

        # API key
        key_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        key_frame.pack(fill=tk.X, pady=5)

        key_label = tk.Label(key_frame, text="API Key:", width=10, anchor=tk.W,
                             bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        key_label.pack(side=tk.LEFT)

        self.api_key_var = tk.StringVar(value=api_info.get("api_key", ""))
        self.api_key_entry = ttk.Entry(key_frame, textvariable=self.api_key_var, width=30, show="•")
        self.api_key_entry.pack(side=tk.LEFT, padx=5)

        show_key_btn = CustomButton(
            key_frame, text="👁", command=self.toggle_key_visibility,
            button_type="light", width=2
        )
        show_key_btn.pack(side=tk.LEFT)

        # Base URL
        url_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        url_frame.pack(fill=tk.X, pady=5)

        url_label = tk.Label(url_frame, text="Base URL:", width=10, anchor=tk.W,
                             bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        url_label.pack(side=tk.LEFT)

        self.base_url_var = tk.StringVar(value=api_info.get("base_url", ""))
        base_url_entry = ttk.Entry(url_frame, textvariable=self.base_url_var, width=30)
        base_url_entry.pack(side=tk.LEFT, padx=5)

        # Model selection
        model_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        model_frame.pack(fill=tk.X, pady=5)

        model_label = tk.Label(model_frame, text="Model:", width=10, anchor=tk.W,
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        model_label.pack(side=tk.LEFT)

        model_options = ["llama3:instruct", "gpt-3.5-turbo", "gpt-4o"]
        self.model_var = tk.StringVar(value=api_info.get("model", model_options[0]))
        model_dropdown = ttk.Combobox(model_frame, textvariable=self.model_var,
                                      values=model_options, width=28)
        model_dropdown.pack(side=tk.LEFT, padx=5)

        # Default endpoints
        endpoints_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        endpoints_frame.pack(fill=tk.X, pady=15)

        preset_label = tk.Label(endpoints_frame, text="Presets:",
                                bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        preset_label.pack(anchor=tk.W, pady=(0, 5))

        openai_btn = CustomButton(
            endpoints_frame, text="OpenAI",
            command=lambda: self.set_preset("OpenAI"),
            button_type="secondary", width=10
        )
        openai_btn.pack(side=tk.LEFT, padx=5)

        ollama_btn = CustomButton(
            endpoints_frame, text="Ollama",
            command=lambda: self.set_preset("Ollama"),
            button_type="secondary", width=10
        )
        ollama_btn.pack(side=tk.LEFT, padx=5)

        anthropic_btn = CustomButton(
            endpoints_frame, text="Anthropic",
            command=lambda: self.set_preset("Anthropic"),
            button_type="secondary", width=10
        )
        anthropic_btn.pack(side=tk.LEFT, padx=5)

        # Buttons
        buttons_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        buttons_frame.pack(fill=tk.X, pady=20)

        save_btn = CustomButton(
            buttons_frame, text="Save", command=self.save_settings,
            button_type="primary", width=10
        )
        save_btn.pack(side=tk.RIGHT, padx=5)

        cancel_btn = CustomButton(
            buttons_frame, text="Cancel", command=self.destroy,
            button_type="light", width=10
        )
        cancel_btn.pack(side=tk.RIGHT, padx=5)

        # Test connection button
        test_btn = CustomButton(
            buttons_frame, text="Test Connection",
            command=self.test_connection,
            button_type="accent", width=15
        )
        test_btn.pack(side=tk.LEFT, padx=5)

        # Status label for connection test
        self.status_label = tk.Label(main_frame, text="",
                                     bg=ThemeColors.LIGHT, fg=ThemeColors.SUCCESS)
        self.status_label.pack(anchor=tk.W, pady=5)

        # Center the dialog
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.parent.winfo_width() // 2) - (width // 2) + self.parent.winfo_x()
        y = (self.parent.winfo_height() // 2) - (height // 2) + self.parent.winfo_y()
        self.geometry(f"{width}x{height}+{x}+{y}")

        # Key visibility flag
        self.show_key = False

    def toggle_key_visibility(self):
        self.show_key = not self.show_key
        self.api_key_entry.config(show="" if self.show_key else "•")

    def set_preset(self, preset):
        if preset == "OpenAI":
            self.base_url_var.set("https://api.openai.com/v1")
            self.model_var.set("gpt-3.5-turbo")
        elif preset == "Ollama":
            self.base_url_var.set("http://localhost:11434/v1")
            self.model_var.set("llama3:instruct")
        elif preset == "Anthropic":
            self.base_url_var.set("https://api.anthropic.com/v1")
            self.model_var.set("claude-3-opus-20240229")

    def save_settings(self):
        global api_info, client

        api_info["api_key"] = self.api_key_var.get()
        api_info["base_url"] = self.base_url_var.get()
        api_info["model"] = self.model_var.get()

        try:
            with open("api_info.json", "w") as f:
                json.dump(api_info, f, indent=2)

            # Update client
            client = OpenAI(
                api_key=api_info["api_key"],
                base_url=api_info["base_url"],
            )

            messagebox.showinfo("Success", "API settings saved successfully")
            self.destroy()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save API settings: {e}")

    def test_connection(self):
        try:
            # Create temporary client with current settings
            temp_client = OpenAI(
                api_key=self.api_key_var.get(),
                base_url=self.base_url_var.get(),
            )

            # Simple test request
            response = temp_client.chat.completions.create(
                model=self.model_var.get(),
                messages=[{"role": "user", "content": "Hello, are you working?"}],
                max_tokens=5
            )

            # If we get here, the connection was successful
            self.status_label.config(
                text="✓ Connection successful",
                fg=ThemeColors.SUCCESS
            )

        except Exception as e:
            print(f"Connection test error: {e}")
            self.status_label.config(
                text=f"✗ Connection failed: {str(e)[:50]}...",
                fg=ThemeColors.ERROR
            )


class TextPromptPanel(tk.Frame):
    """Panel for entering and managing text prompts."""

    def __init__(self, master, app):
        super().__init__(master, bg=ThemeColors.LIGHT)
        self.app = app

        # Main frame
        main_frame = tk.Frame(self, bg=ThemeColors.LIGHT, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = tk.Label(main_frame, text="Text Prompt",
                               font=("Helvetica", 11, "bold"),
                               bg=ThemeColors.LIGHT)
        title_label.pack(anchor=tk.W)

        description_label = tk.Label(main_frame,
                                     text="Describe the rooms and layout you want to generate:",
                                     bg=ThemeColors.LIGHT, fg=ThemeColors.DARK,
                                     font=("Helvetica", 9), anchor=tk.W)
        description_label.pack(anchor=tk.W, pady=(5, 0))

        # Text entry with scrollbar
        text_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.text_input = Text(text_frame, width=40, height=6,
                               font=("Helvetica", 10), wrap=tk.WORD,
                               bg=ThemeColors.GRADIENT_LIGHT,
                               fg=ThemeColors.DARK)
        self.text_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient="vertical",
                                  command=self.text_input.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_input.config(yscrollcommand=scrollbar.set)

        # Default example text
        default_text = "A modern apartment with a living room, master bedroom, kitchen, bathroom, and a balcony. The living room should be in the center with the kitchen nearby."
        self.text_input.insert("1.0", default_text)

        # Prompt templates
        templates_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        templates_frame.pack(fill=tk.X, pady=5)

        templates_label = tk.Label(templates_frame, text="Quick Prompts:",
                                   bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        templates_label.pack(side=tk.LEFT)

        # Template buttons
        apartment_btn = CustomButton(
            templates_frame, text="Apartment", width=8,
            command=lambda: self.use_template("apartment"),
            button_type="secondary"
        )
        apartment_btn.pack(side=tk.LEFT, padx=2)

        house_btn = CustomButton(
            templates_frame, text="House", width=8,
            command=lambda: self.use_template("house"),
            button_type="secondary"
        )
        house_btn.pack(side=tk.LEFT, padx=2)

        office_btn = CustomButton(
            templates_frame, text="Office", width=8,
            command=lambda: self.use_template("office"),
            button_type="secondary"
        )
        office_btn.pack(side=tk.LEFT, padx=2)

        # Action buttons
        buttons_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        buttons_frame.pack(fill=tk.X, pady=10)

        clear_btn = CustomButton(
            buttons_frame, text="Clear", width=8,
            command=self.clear_text,
            button_type="light"
        )
        clear_btn.pack(side=tk.LEFT)

        self.save_btn = CustomButton(
            buttons_frame, text="Save Prompt", width=12,
            command=self.save_prompt,
            button_type="secondary"
        )
        self.save_btn.pack(side=tk.RIGHT)

        # Saved prompts
        saved_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        saved_frame.pack(fill=tk.X, pady=5)

        saved_label = tk.Label(saved_frame, text="Saved Prompts:",
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK,
                               font=("Helvetica", 10, "bold"))
        saved_label.pack(anchor=tk.W)

        # Listbox with scrollbar for saved prompts
        list_frame = tk.Frame(main_frame, bg=ThemeColors.LIGHT)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.prompts_listbox = tk.Listbox(list_frame, height=5,
                                          font=("Helvetica", 9),
                                          bg=ThemeColors.GRADIENT_LIGHT,
                                          fg=ThemeColors.DARK,
                                          selectbackground=ThemeColors.PRIMARY,
                                          selectforeground="white")
        self.prompts_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar2 = ttk.Scrollbar(list_frame, orient="vertical",
                                   command=self.prompts_listbox.yview)
        scrollbar2.pack(side=tk.RIGHT, fill=tk.Y)
        self.prompts_listbox.config(yscrollcommand=scrollbar2.set)

        # Bind double-click event to load prompt
        self.prompts_listbox.bind("<Double-Button-1>", self.load_selected_prompt)

        # Delete selected prompt button
        delete_btn = CustomButton(
            main_frame, text="Delete Selected", width=12,
            command=self.delete_selected_prompt,
            button_type="accent"
        )
        delete_btn.pack(anchor=tk.W, pady=5)

        # Load saved prompts
        self.load_saved_prompts()

    def use_template(self, template_type):
        """Use a predefined template."""
        templates = {
            "apartment": "A modern apartment with a living room, master bedroom, kitchen, bathroom, and a balcony. The living room should be in the center with the kitchen nearby.",
            "house": "A two-story house with a living room, kitchen, dining room, and bathroom on the first floor. Upstairs there should be a master bedroom, two smaller bedrooms, and another bathroom.",
            "office": "An office space with a reception area, main office room, meeting room, small kitchen area, and bathroom. The reception should be near the entrance with the meeting room adjacent."
        }

        self.text_input.delete("1.0", tk.END)
        self.text_input.insert("1.0", templates.get(template_type, ""))

    def clear_text(self):
        """Clear the text input."""
        self.text_input.delete("1.0", tk.END)

    def save_prompt(self):
        """Save the current prompt."""
        prompt = self.text_input.get("1.0", tk.END).strip()

        if not prompt:
            messagebox.showinfo("Info", "Please enter a prompt to save")
            return

        # Get prompt name from user
        prompt_name = simpledialog.askstring("Save Prompt", "Enter a name for this prompt:")

        if not prompt_name:
            return

        # Load existing prompts
        prompts = self.load_prompts_data()

        # Add new prompt
        prompts[prompt_name] = prompt

        # Save prompts
        try:
            with open("saved_prompts.json", "w") as f:
                json.dump(prompts, f, indent=2)

            self.load_saved_prompts()
            messagebox.showinfo("Success", f"Prompt '{prompt_name}' saved successfully")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save prompt: {e}")

    def load_prompts_data(self):
        """Load prompts data from file."""
        try:
            with open("saved_prompts.json", "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def load_saved_prompts(self):
        """Load saved prompts into listbox."""
        self.prompts_listbox.delete(0, tk.END)

        prompts = self.load_prompts_data()

        for name in prompts.keys():
            self.prompts_listbox.insert(tk.END, name)

    def load_selected_prompt(self, event=None):
        """Load the selected prompt from the listbox."""
        if not self.prompts_listbox.curselection():
            return

        selected_index = self.prompts_listbox.curselection()[0]
        prompt_name = self.prompts_listbox.get(selected_index)

        prompts = self.load_prompts_data()
        prompt_text = prompts.get(prompt_name, "")

        self.text_input.delete("1.0", tk.END)
        self.text_input.insert("1.0", prompt_text)

    def delete_selected_prompt(self):
        """Delete the selected prompt."""
        if not self.prompts_listbox.curselection():
            messagebox.showinfo("Info", "Please select a prompt to delete")
            return

        selected_index = self.prompts_listbox.curselection()[0]
        prompt_name = self.prompts_listbox.get(selected_index)

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete prompt '{prompt_name}'?"):
            prompts = self.load_prompts_data()

            if prompt_name in prompts:
                del prompts[prompt_name]

                try:
                    with open("saved_prompts.json", "w") as f:
                        json.dump(prompts, f, indent=2)

                    self.load_saved_prompts()
                    messagebox.showinfo("Success", f"Prompt '{prompt_name}' deleted successfully")

                except Exception as e:
                    messagebox.showerror("Error", f"Failed to delete prompt: {e}")

    def get_current_prompt(self):
        """Get the current prompt text."""
        return self.text_input.get("1.0", tk.END).strip()


class RoomLegendPanel(tk.Frame):
    """Panel for displaying room legend and room types."""

    def __init__(self, master):
        super().__init__(master, bg=ThemeColors.LIGHT, width=200)

        # Title label for the panel
        title_frame = tk.Frame(self, bg=ThemeColors.PRIMARY, height=30)
        title_frame.pack(fill=tk.X)
        title_label = tk.Label(title_frame, text="Room Legend", bg=ThemeColors.PRIMARY,
                               fg="white", font=("Helvetica", 11, "bold"))
        title_label.pack(pady=5)

        # Room types and colors
        self.legend_frame = tk.Frame(self, bg=ThemeColors.LIGHT)
        self.legend_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Define room types and their colors
        self.room_types = [
            ("Living Room", "#EED892"),  # Light yellow
            ("Master Bedroom", "#FFA500"),  # Orange
            ("Kitchen", "#F08080"),  # Light red
            ("Bathroom", "#ADD8E6"),  # Light blue
            ("Dining Room", "#6B8E23"),  # Olive green
            ("Balcony", "#87CEEB"),  # Sky blue
            ("Storage Room", "#DDA0DD"),  # Plum
            ("Common Room", "#FFD700"),  # Gold
            ("Wall", "#808080"),  # Gray
            ("Door", "#A0522D"),  # Brown
        ]

        # Create legend entries
        for room_type, color in self.room_types:
            item_frame = tk.Frame(self.legend_frame, bg=ThemeColors.LIGHT, pady=2)
            item_frame.pack(fill=tk.X)

            color_box = tk.Canvas(item_frame, width=15, height=15, bg=color,
                                  highlightthickness=1, highlightbackground=ThemeColors.DARK)
            color_box.pack(side=tk.LEFT, padx=5)

            label = tk.Label(item_frame, text=room_type, bg=ThemeColors.LIGHT,
                             fg=ThemeColors.DARK, anchor=tk.W)
            label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Information label
        info_label = tk.Label(self, text="These room types are automatically\ndetected in the generated floor plan.",
                              bg=ThemeColors.LIGHT, fg=ThemeColors.DARK,
                              font=("Helvetica", 9), justify=tk.LEFT, wraplength=180)
        info_label.pack(fill=tk.X, padx=10, pady=10)

        # Add example image
        self.example_frame = tk.Frame(self, bg=ThemeColors.LIGHT)
        self.example_frame.pack(fill=tk.X, padx=10, pady=5)

        example_label = tk.Label(self.example_frame, text="Example Floor Plan:",
                                 bg=ThemeColors.LIGHT, fg=ThemeColors.DARK,
                                 font=("Helvetica", 10, "bold"), anchor=tk.W)
        example_label.pack(anchor=tk.W)

        # Try to load an example image if available
        try:
            example_img = Image.open("example_floorplan.png")
            example_img = example_img.resize((180, 180), Image.Resampling.LANCZOS)
            self.example_photo = ImageTk.PhotoImage(example_img)

            example_canvas = tk.Canvas(self.example_frame, width=180, height=180,
                                       bg="white", highlightthickness=1,
                                       highlightbackground=ThemeColors.DARK)
            example_canvas.pack(pady=5)
            example_canvas.create_image(90, 90, image=self.example_photo)

        except Exception as e:
            print(f"Could not load example image: {e}")
            placeholder = tk.Label(self.example_frame, text="Example image not available",
                                   bg=ThemeColors.LIGHT, height=10, width=20)
            placeholder.pack(pady=5)


class DrawingApp:
    """Main application class for the floor plan generator."""

    def __init__(self, root):
        self.root = root
        self.root.title("Enhanced Floor Plan Generator")

        # Set initial canvas dimensions
        self.canvas_width = 400
        self.canvas_height = 400

        # Initialize drawing parameters
        self.drawing_enabled = False
        self.last_point = None
        self.lines = []
        self.image = None
        self.image_draw = None
        self.binary_image = None
        self.text_history = []
        self.line_color = "black"
        self.line_width = 2
        self.snap_distance = 10
        self.show_grid = True
        self.grid_size = 20

        # 3D model attributes
        self.scene = None
        self.converter = FloorPlanTo3D()

        # Set up the main window
        self.root.configure(bg=ThemeColors.DARK)
        self.root.minsize(1200, 700)

        # Create main panel structure
        self.setup_ui()

        # Initialize the trainer for prediction
        try:
            self.trainer = predict_prepare()
        except Exception as e:
            print(f"Error initializing prediction model: {e}")
            messagebox.showerror("Error", f"Failed to initialize prediction model: {e}")

        # Set up key bindings
        self.setup_bindings()

        # Initial image setup
        self.setup_image()

        # Draw initial grid
        if self.show_grid:
            self.draw_grid()

        # Setup loading indicator
        self.loading_indicator = LoadingIndicator(self.canvas, self.canvas_width // 2, self.canvas_height // 2)

    def setup_ui(self):
        """Set up the main UI components."""
        # Create main container
        main_container = tk.Frame(self.root, bg=ThemeColors.LIGHT)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Top toolbar
        self.setup_toolbar(main_container)

        # Central area with canvas and panels
        central_area = tk.Frame(main_container, bg=ThemeColors.LIGHT)
        central_area.pack(fill=tk.BOTH, expand=True, pady=10)

        # Left properties panel
        self.properties_panel = PropertiesPanel(central_area, self)
        self.properties_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Center canvas frame
        canvas_frame = tk.Frame(central_area, bg=ThemeColors.LIGHT)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Create navigation toolbar for canvas
        nav_frame = tk.Frame(canvas_frame, bg=ThemeColors.DARK, height=30)
        nav_frame.pack(fill=tk.X)

        # Canvas navigation controls
        pan_btn = CustomButton(
            nav_frame, text="Pan", command=self.toggle_pan_mode,
            button_type="secondary", width=6
        )
        pan_btn.pack(side=tk.LEFT, padx=2, pady=2)

        self.draw_mode_button = CustomButton(
            nav_frame, text="Draw", command=self.toggle_draw_mode,
            button_type="secondary", width=6
        )
        self.draw_mode_button.pack(side=tk.LEFT, padx=2, pady=2)

        zoom_in_btn = CustomButton(
            nav_frame, text="Zoom +", command=lambda: self.zoom_canvas(1.2),
            button_type="secondary", width=6
        )
        zoom_in_btn.pack(side=tk.LEFT, padx=2, pady=2)

        zoom_out_btn = CustomButton(
            nav_frame, text="Zoom -", command=lambda: self.zoom_canvas(0.8),
            button_type="secondary", width=6
        )
        zoom_out_btn.pack(side=tk.LEFT, padx=2, pady=2)

        reset_view_btn = CustomButton(
            nav_frame, text="Reset View", command=self.reset_canvas_view,
            button_type="secondary", width=10
        )
        reset_view_btn.pack(side=tk.LEFT, padx=2, pady=2)

        # Canvas with scrollbars
        canvas_container = tk.Frame(canvas_frame, bg=ThemeColors.LIGHT)
        canvas_container.pack(fill=tk.BOTH, expand=True)

        self.canvas = Canvas(
            canvas_container,
            bg="white",
            width=self.canvas_width,
            height=self.canvas_height,
            scrollregion=(0, 0, self.canvas_width, self.canvas_height)
        )

        h_scrollbar = ttk.Scrollbar(canvas_container, orient="horizontal", command=self.canvas.xview)
        v_scrollbar = ttk.Scrollbar(canvas_container, orient="vertical", command=self.canvas.yview)

        self.canvas.config(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)

        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Right panels (stacked)
        right_panels = tk.Frame(central_area, bg=ThemeColors.LIGHT)
        right_panels.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        # Room legend panel
        self.room_legend = RoomLegendPanel(right_panels)
        self.room_legend.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Text prompt panel
        self.text_prompt_panel = TextPromptPanel(right_panels, self)
        self.text_prompt_panel.pack(fill=tk.BOTH, expand=True)

        # Bottom area with text prompt (backup)
        bottom_frame = tk.Frame(main_container, bg=ThemeColors.LIGHT, padx=10, pady=5, height=100)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # Text input with scrollbar (as a backup/fallback)
        text_frame = tk.Frame(bottom_frame, bg=ThemeColors.LIGHT)
        text_frame.pack(fill=tk.X, expand=True, pady=5)

        self.text_input = Text(text_frame, height=4,
                               font=("Helvetica", 10), wrap=tk.WORD,
                               bg=ThemeColors.GRADIENT_LIGHT,
                               fg=ThemeColors.DARK)
        self.text_input.pack(side=tk.LEFT, fill=tk.X, expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient="vertical",
                                  command=self.text_input.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_input.config(yscrollcommand=scrollbar.set)

        # Default example text
        default_text = "A modern apartment with a living room, master bedroom, kitchen, bathroom, and a balcony. The living room should be in the center with the kitchen nearby."
        self.text_input.insert("1.0", default_text)

        # Status bar at the bottom
        self.status_bar = StatusBar(main_container)

    def setup_toolbar(self, parent):
        """Set up the top toolbar."""
        toolbar = tk.Frame(parent, bg=ThemeColors.DARK, height=40)
        toolbar.pack(fill=tk.X, pady=(0, 10))

        # Logo or application name
        logo_label = tk.Label(toolbar, text="Enhanced Floor Plan Generator",
                              font=("Helvetica", 12, "bold"),
                              bg=ThemeColors.DARK, fg="white")
        logo_label.pack(side=tk.LEFT, padx=10)

        # File operations buttons
        file_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        file_frame.pack(side=tk.LEFT, padx=20)

        new_btn = CustomButton(
            file_frame, text="New", command=self.clear_canvas,
            button_type="primary", width=6
        )
        new_btn.pack(side=tk.LEFT, padx=2)

        save_btn = CustomButton(
            file_frame, text="Save", command=self.save_image,
            button_type="primary", width=6
        )
        save_btn.pack(side=tk.LEFT, padx=2)

        load_btn = CustomButton(
            file_frame, text="Load", command=self.load_image,
            button_type="primary", width=6
        )
        load_btn.pack(side=tk.LEFT, padx=2)

        # Template management button
        templates_btn = CustomButton(
            file_frame, text="Templates", command=self.open_template_manager,
            button_type="primary", width=8
        )
        templates_btn.pack(side=tk.LEFT, padx=2)

        # Divider
        divider = tk.Frame(toolbar, width=2, bg=ThemeColors.LIGHT)
        divider.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)

        # Edit operations
        edit_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        edit_frame.pack(side=tk.LEFT, padx=10)

        undo_btn = CustomButton(
            edit_frame, text="Undo", command=self.undo,
            button_type="secondary", width=6
        )
        undo_btn.pack(side=tk.LEFT, padx=2)

        clear_btn = CustomButton(
            edit_frame, text="Clear", command=self.clear_canvas,
            button_type="secondary", width=6
        )
        clear_btn.pack(side=tk.LEFT, padx=2)

        # Divider
        divider2 = tk.Frame(toolbar, width=2, bg=ThemeColors.LIGHT)
        divider2.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)

        # Generation buttons
        gen_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        gen_frame.pack(side=tk.LEFT, padx=10)

        self.generate_button = CustomButton(
            gen_frame, text="Generate",
            command=partial(self.generate_image, repredict=False),
            button_type="accent", width=8
        )
        self.generate_button.pack(side=tk.LEFT, padx=2)

        self.regenerate_button = CustomButton(
            gen_frame, text="Regenerate",
            command=partial(self.generate_image, repredict=True),
            button_type="accent", width=10
        )
        self.regenerate_button.pack(side=tk.LEFT, padx=2)
        self.regenerate_button.config(state=tk.DISABLED)

        # Divider
        divider3 = tk.Frame(toolbar, width=2, bg=ThemeColors.LIGHT)
        divider3.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)

        # 3D conversion buttons
        conversion_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        conversion_frame.pack(side=tk.LEFT, padx=10)

        self.convert_3d_button = CustomButton(
            conversion_frame, text="Convert to 3D",
            command=self.convert_to_3d,
            button_type="success", width=12
        )
        self.convert_3d_button.pack(side=tk.LEFT, padx=2)
        self.convert_3d_button.config(state=tk.DISABLED)

        self.save_obj_button = CustomButton(
            conversion_frame, text="Save OBJ",
            command=self.save_obj,
            button_type="success", width=8
        )
        self.save_obj_button.pack(side=tk.LEFT, padx=2)
        self.save_obj_button.config(state=tk.DISABLED)

        # Help button (right-aligned)
        help_frame = tk.Frame(toolbar, bg=ThemeColors.DARK)
        help_frame.pack(side=tk.RIGHT, padx=10)

        help_btn = CustomButton(
            help_frame, text="Help", command=self.show_help,
            button_type="light", width=6
        )
        help_btn.pack(side=tk.RIGHT, padx=2)

    def setup_bindings(self):
        """Set up keyboard and mouse bindings."""
        self.canvas.bind("<Button-1>", self.handle_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.root.bind("<Control-z>", self.undo)
        self.root.bind("<Escape>", self.exit_draw_mode)
        self.root.bind("<Control-s>", lambda e: self.save_image())
        self.root.bind("<Control-o>", lambda e: self.load_image())
        self.root.bind("<Control-n>", lambda e: self.clear_canvas())

    def setup_image(self):
        """Initialize the image and drawing context."""
        self.image = Image.new("RGB", (self.canvas_width, self.canvas_height), "white")
        self.image_draw = ImageDraw.Draw(self.image)

    def resize_canvas(self, width, height):
        """Resize the canvas and related components."""
        self.canvas_width = width
        self.canvas_height = height

        # Update canvas size
        self.canvas.config(width=width, height=height, scrollregion=(0, 0, width, height))

        # Create new image with new dimensions
        new_image = Image.new("RGB", (width, height), "white")
        new_image.paste(self.image, (0, 0))
        self.image = new_image
        self.image_draw = ImageDraw.Draw(self.image)

        # Redraw everything
        self.redraw_canvas()

    def draw_grid(self):
        """Draw grid lines on the canvas."""
        if not self.show_grid:
            return

        # Remove existing grid
        self.canvas.delete("grid_line")

        # Draw new grid
        for x in range(0, self.canvas_width + 1, self.grid_size):
            self.canvas.create_line(
                x, 0, x, self.canvas_height,
                fill="#E0E0E0",
                tags="grid_line"
            )

        for y in range(0, self.canvas_height + 1, self.grid_size):
            self.canvas.create_line(
                0, y, self.canvas_width, y,
                fill="#E0E0E0",
                tags="grid_line"
            )

    def toggle_grid(self):
        """Toggle grid visibility."""
        self.show_grid = self.properties_panel.show_grid_var.get()

        if self.show_grid:
            self.draw_grid()
        else:
            self.canvas.delete("grid_line")

    def toggle_draw_mode(self):
        """Toggle drawing mode on/off."""
        self.drawing_enabled = not self.drawing_enabled
        self.draw_mode_button.config(
            text="Exit Draw" if self.drawing_enabled else "Draw",
            bg=ThemeColors.ACCENT if self.drawing_enabled else ThemeColors.SECONDARY
        )

        if not self.drawing_enabled:
            self.canvas.delete("temp_line")
            self.last_point = None

        self.status_bar.set_status(
            "Drawing mode enabled - click to place points" if self.drawing_enabled
            else "Drawing mode disabled"
        )

    def toggle_pan_mode(self):
        """Toggle panning mode for the canvas."""
        # Not implemented in this version
        pass

    def zoom_canvas(self, factor):
        """Zoom the canvas view by the given factor."""
        # Not fully implemented in this version
        self.status_bar.set_status(f"Zoom {'in' if factor > 1 else 'out'}")

    def reset_canvas_view(self):
        """Reset the canvas view to default."""
        # Reset scroll region
        self.canvas.config(scrollregion=(0, 0, self.canvas_width, self.canvas_height))
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.status_bar.set_status("Canvas view reset")

    def handle_click(self, event):
        """Handle mouse click on the canvas."""
        if not self.drawing_enabled:
            return

        snap_point = self.get_snap_point(event.x, event.y)
        if self.last_point:
            self.canvas.create_line(
                self.last_point + snap_point,
                fill=self.line_color,
                width=self.line_width
            )
            self.image_draw.line(
                self.last_point + snap_point,
                fill=self.line_color,
                width=self.line_width
            )
            self.lines.append((self.last_point, snap_point))
        self.last_point = snap_point
        self.canvas.delete("temp_line")

    def on_mouse_move(self, event):
        """Handle mouse movement on the canvas."""
        if not self.drawing_enabled or not self.last_point:
            return
        snap_point = self.get_snap_point(event.x, event.y)
        self.canvas.delete("temp_line")
        self.canvas.create_line(
            self.last_point + snap_point,
            fill=self.line_color,
            dash=(4, 2),
            tags="temp_line"
        )

    def get_snap_point(self, x, y):
        """Calculate snapped point coordinates based on orthogonal rules."""
        # Calculate the angle for orthogonal snapping
        if self.last_point:
            dx, dy = x - self.last_point[0], y - self.last_point[1]
            if dx != 0:  # Prevent division by zero
                angle = abs(math.atan(dy / dx) * (180 / math.pi))
                # Check if the angle is within snap_distance degrees of horizontal or vertical
                if angle < 10 or angle > 80:
                    if abs(dx) > abs(dy):
                        for line in self.lines[:-1]:
                            if abs(x - line[0][0]) < self.snap_distance:
                                return (line[0][0], self.last_point[1])
                        return (x, self.last_point[1])  # Snap horizontally
                    else:
                        for line in self.lines[:-1]:
                            if abs(y - line[0][1]) < self.snap_distance:
                                return (self.last_point[0], line[0][1])
                        return (self.last_point[0], y)  # Snap vertically

        # Grid snapping
        if self.show_grid:
            grid_x = round(x / self.grid_size) * self.grid_size
            grid_y = round(y / self.grid_size) * self.grid_size
            return (grid_x, grid_y)

        # Endpoint snapping
        for line in self.lines[:-1]:
            for point in (line[0], line[1]):
                if abs(x - point[0]) < self.snap_distance and abs(y - point[1]) < self.snap_distance:
                    return point
                if abs(x - point[0]) < self.snap_distance:
                    return (point[0], y)
                if abs(y - point[1]) < self.snap_distance:
                    return (x, point[1])

        return (x, y)

    def undo(self, event=None):
        """Undo the last drawn line."""
        if not self.lines:
            return
        self.lines.pop()
        self.last_point = self.lines[-1][1] if self.lines else None
        self.redraw_canvas()
        self.status_bar.set_status("Undo: removed last line")

    def redraw_canvas(self):
        """Redraw all lines on the canvas."""
        self.canvas.delete("all")
        self.image = Image.new("RGB", (self.canvas_width, self.canvas_height), "white")
        self.image_draw = ImageDraw.Draw(self.image)

        # Redraw grid if needed
        if self.show_grid:
            self.draw_grid()

        # Redraw all lines
        for line in self.lines:
            self.canvas.create_line(
                line[0] + line[1],
                fill=self.line_color,
                width=self.line_width
            )
            self.image_draw.line(
                line[0] + line[1],
                fill=self.line_color,
                width=self.line_width
            )

    def exit_draw_mode(self, event=None):
        """Exit drawing mode."""
        self.drawing_enabled = False
        self.draw_mode_button.config(
            text="Draw",
            bg=ThemeColors.SECONDARY
        )
        self.canvas.delete("temp_line")
        self.last_point = None
        self.status_bar.set_status("Drawing mode disabled")

    def get_binary(self):
        """Generate a binary image from the current drawing."""
        if len(self.lines) > 1:
            self.image_draw.line(
                self.lines[-1][1] + self.lines[0][0],
                fill="black",
                width=self.line_width
            )

        fill_image = self.image.copy()
        fill_draw = ImageDraw.Draw(fill_image)

        for line in self.lines:
            fill_draw.line(line[0] + line[1], fill="black", width=self.line_width)

        try:
            bbox = fill_image.getbbox()
            if bbox:
                ImageDraw.floodfill(
                    fill_image, xy=(bbox[0] + 1, bbox[1] + 1), value=(0, 0, 0), border=None
                )
        except Exception as e:
            print(f"Error in flood fill: {e}")
            # Try alternative approach if flood fill fails
            pass

        gray_image = fill_image.convert("L")
        binary_image = gray_image.point(lambda x: 0 if x > 128 else 255, "1")

        # Resize to model expected input size
        binary_image = binary_image.resize((64, 64), Image.Resampling.BOX)
        self.binary_image = binary_image

        # Save for debugging
        binary_image.save("mask.png")

    def clear_canvas(self):
        """Clear the canvas and reset the application state."""
        if self.lines and messagebox.askyesno("Confirm", "Are you sure you want to clear the canvas?"):
            self.canvas.delete("all")
            self.lines = []
            self.image = Image.new("RGB", (self.canvas_width, self.canvas_height), "white")
            self.image_draw = ImageDraw.Draw(self.image)

            # Use text input from text prompt panel or fallback
            text_input_widget = (
                self.text_prompt_panel.text_input
                if hasattr(self.text_prompt_panel, 'text_input')
                else self.text_input
            )
            text_input_widget.delete(1.0, tk.END)

            self.exit_draw_mode()
            self.binary_image = None
            self.generate_button.config(text="Generate")
            self.regenerate_button.config(state=tk.DISABLED)

            try:
                self.save_button.config(state=tk.DISABLED)
            except AttributeError:
                pass

            try:
                self.convert_3d_button.config(state=tk.DISABLED)
            except AttributeError:
                pass

            try:
                self.save_obj_button.config(state=tk.DISABLED)
            except AttributeError:
                pass

            self.scene = None

            # Redraw grid if needed
            if self.show_grid:
                self.draw_grid()

            self.status_bar.set_status("Canvas cleared")

    def generate_image(self, repredict=False):
        """Generate a floor plan based on the outline and text description."""
        # Start the loading indicator
        self.loading_indicator.start()
        self.status_bar.set_status("Generating floor plan...", show_progress=True, progress_value=10)

        # Get text prompt
        text = self.text_prompt_panel.get_current_prompt()

        if not text.strip():
            messagebox.showinfo("Missing Input", "Please enter a text description of your floor plan.")
            self.loading_indicator.stop()
            self.status_bar.clear_status()
            return

        if not self.lines:
            messagebox.showinfo("Missing Input", "Please draw an outline for your floor plan first.")
            self.loading_indicator.stop()
            self.status_bar.clear_status()
            return

        # Run generation in a separate thread to avoid UI freezing
        threading.Thread(target=self._generate_image_thread, args=(text, repredict)).start()

    def _generate_image_thread(self, text, repredict):
        """Worker thread for generating the floor plan image."""
        try:
            # Update progress
            self.root.after(0, lambda: self.status_bar.set_status(
                "Processing outline...", show_progress=True, progress_value=20
            ))

            # Generate binary mask
            if self.binary_image is None:
                self.get_binary()
            mask = self.binary_image

            # Update progress
            self.root.after(0, lambda: self.status_bar.set_status(
                "Converting text to JSON format...", show_progress=True, progress_value=40
            ))

            # Text generation
            if repredict:
                self.text_history = []
                if len(text) >= 5:
                    new_text, mid = prompt2json(text, client=client, model=api_info["model"])
            else:
                if self.generate_button.cget("text") == "Generate":
                    new_text, mid = prompt2json(text, client=client, model=api_info["model"])
                elif self.generate_button.cget("text") == "Edit":
                    new_text, mid = updatePrompt(
                        original_json_str=self.mid,
                        new_description=text,
                        client=client,
                        model=api_info["model"],
                    )
                self.mid = mid

            # Save new_text as json for debugging
            with open("new_text.json", "w") as f:
                f.write(new_text)
            self.text_history.append(new_text)

            # Update progress
            self.root.after(0, lambda: self.status_bar.set_status(
                "Running floor plan generation model...", show_progress=True, progress_value=70
            ))

            # Run model prediction
            prediction = self.trainer.predict(mask, new_text, repredict=repredict)

            # Update UI in the main thread
            self.root.after(0, lambda: self._update_ui_with_prediction(prediction))

        except Exception as e:
            print(f"Error in generation: {e}")
            self.root.after(0, lambda: messagebox.showerror("Generation Error",
                                                            f"An error occurred during generation: {e}"))
            self.root.after(0, lambda: self.loading_indicator.stop())
            self.root.after(0, lambda: self.status_bar.clear_status())

    def _update_ui_with_prediction(self, prediction):
        """Update the UI with the generated prediction."""
        try:
            # Clear canvas
            self.canvas.delete("all")
            self.lines = []

            # Resize prediction to canvas size
            prediction = prediction.resize((self.canvas_width, self.canvas_height))
            self.image = prediction
            self.image_draw = ImageDraw.Draw(self.image)

            # Display prediction on canvas
            self.tk_image = ImageTk.PhotoImage(prediction)
            self.canvas.create_image(0, 0, image=self.tk_image, anchor=tk.NW)

            # Update UI state
            self.exit_draw_mode()
            self.generate_button.config(text="Edit")
            self.regenerate_button.config(state=tk.NORMAL)
            self.save_button.config(state=tk.NORMAL)
            self.convert_3d_button.config(state=tk.NORMAL)

            # Stop loading indicator
            self.loading_indicator.stop()
            self.status_bar.set_status("Floor plan generated successfully", show_progress=True, progress_value=100)

            # Clear progress after a delay
            self.root.after(2000, lambda: self.status_bar.clear_status())

        except Exception as e:
            print(f"Error updating UI with prediction: {e}")
            messagebox.showerror("UI Update Error", f"An error occurred while updating the UI: {e}")
            self.loading_indicator.stop()
            self.status_bar.clear_status()

    def save_image(self):
        """Save the current image to a file."""
        if self.image is None:
            messagebox.showinfo("Info", "No image to save")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Files", "*.png"), ("JPEG Files", "*.jpg"), ("All Files", "*.*")]
        )

        if file_path:
            try:
                self.image.save(file_path)
                self.status_bar.set_status(f"Image saved as {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save image: {e}")

    def load_image(self):
        """Load an image from a file."""
        file_path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png *.jpg *.jpeg"), ("All Files", "*.*")]
        )

        if file_path:
            try:
                loaded_image = Image.open(file_path)
                # Resize to canvas dimensions
                loaded_image = loaded_image.resize((self.canvas_width, self.canvas_height))
                self.image = loaded_image
                self.image_draw = ImageDraw.Draw(self.image)

                # Display on canvas
                self.tk_image = ImageTk.PhotoImage(loaded_image)
                self.canvas.delete("all")
                self.canvas.create_image(0, 0, image=self.tk_image, anchor=tk.NW)

                # Reset lines as we loaded an image
                self.lines = []

                # Update UI state to allow 3D conversion
                self.convert_3d_button.config(state=tk.NORMAL)
                self.save_button.config(state=tk.NORMAL)

                self.status_bar.set_status(f"Loaded image from {os.path.basename(file_path)}")

            except Exception as e:
                messagebox.showerror("Load Error", f"Failed to load image: {e}")

    def convert_to_3d(self):
        """Convert the current floor plan to a 3D model."""
        if self.image is None:
            messagebox.showinfo("Info", "No floor plan to convert")
            return

        self.status_bar.set_status("Converting floor plan to 3D...", show_progress=True, progress_value=10)
        self.loading_indicator.start()

        # Run conversion in a separate thread
        threading.Thread(target=self._convert_to_3d_thread).start()

    def _convert_to_3d_thread(self):
        """Worker thread for 3D conversion."""
        try:
            # Save the current image temporarily
            temp_file = "temp_floorplan.png"
            self.image.save(temp_file)

            # Update progress
            self.root.after(0, lambda: self.status_bar.set_status(
                "Detecting rooms...", show_progress=True, progress_value=30
            ))

            # Get 3D converter parameters from properties panel
            wall_height = float(self.properties_panel.wall_height_var.get())
            wall_thickness = float(self.properties_panel.wall_thickness_var.get())

            # Update converter settings
            self.converter.wall_height = wall_height
            self.converter.wall_thickness = wall_thickness

            # Process with the 3D converter
            self.converter.load_image(temp_file)

            self.root.after(0, lambda: self.status_bar.set_status(
                "Detecting rooms...", show_progress=True, progress_value=50
            ))
            self.converter.detect_rooms()

            self.root.after(0, lambda: self.status_bar.set_status(
                "Extracting walls...", show_progress=True, progress_value=70
            ))
            self.converter.extract_walls_from_rooms()
            self.converter.detect_missing_interior_walls()

            self.root.after(0, lambda: self.status_bar.set_status(
                "Creating 3D model...", show_progress=True, progress_value=90
            ))

            # Create the 3D model
            scale_factor = 0.02  # Can make this adjustable in properties
            self.scene = self.converter.create_3d_model(scale_factor=scale_factor)

            # Update UI in main thread
            self.root.after(0, lambda: self._finish_3d_conversion())

            # Clean up temp file
            try:
                os.remove(temp_file)
            except:
                pass

        except Exception as e:
            print(f"Error in 3D conversion: {e}")
            self.root.after(0, lambda: messagebox.showerror("Conversion Error",
                                                            f"An error occurred during 3D conversion: {e}"))
            self.root.after(0, lambda: self.loading_indicator.stop())
            self.root.after(0, lambda: self.status_bar.clear_status())

    def _finish_3d_conversion(self):
        """Finish 3D conversion process and update UI."""
        # Enable save OBJ button
        self.save_obj_button.config(state=tk.NORMAL)

        # Show the 3D model
        self.converter.visualize(self.scene)

        # Stop loading indicator
        self.loading_indicator.stop()
        self.status_bar.set_status("3D conversion complete", show_progress=True, progress_value=100)

        # Clear progress after a delay
        self.root.after(2000, lambda: self.status_bar.clear_status())

    def save_obj(self):
        """Save the 3D model as an OBJ file."""
        if self.scene is None:
            messagebox.showinfo("Info", "No 3D model to save")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".obj",
            filetypes=[("OBJ Files", "*.obj"), ("All Files", "*.*")]
        )

        if file_path:
            try:
                # Export the scene as OBJ
                self.scene.export(file_path)
                self.status_bar.set_status(f"3D model saved as {os.path.basename(file_path)}")

                # Ask if user wants to open the containing folder
                if messagebox.askyesno("Success", "3D model saved successfully. Open containing folder?"):
                    folder_path = os.path.dirname(file_path)
                    os.startfile(folder_path) if os.name == 'nt' else subprocess.call(['open', folder_path])

            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save 3D model: {e}")

    def open_template_manager(self):
        """Open the template manager window."""
        TemplateManager(self.root, self)

    def show_api_settings(self):
        """Show API settings dialog."""
        APISettingsDialog(self.root)

    def show_help(self):
        """Show help information."""
        help_text = """
                Enhanced Floor Plan Generator Help

                Drawing Controls:
                - Click 'Draw' button to enter drawing mode
                - Click on canvas to place points
                - Lines will snap to horizontal or vertical
                - Press Esc to exit drawing mode
                - Ctrl+Z to undo last line

                Generation:
                - Draw an outline of your floor plan
                - Enter a text description in the prompt area
                - Click 'Generate' to create your floor plan
                - Click 'Regenerate' to try a different variation

                3D Conversion:
                - After generating a floor plan, click 'Convert to 3D'
                - Adjust wall height and thickness in the Properties panel
                - Save as OBJ format for use in 3D software

                Templates:
                - Save your floor plan outlines as templates
                - Load templates to quickly start new designs

                For more information, visit our documentation website.
                """

        help_window = tk.Toplevel(self.root)
        help_window.title("Help")
        help_window.geometry("600x500")
        help_window.configure(bg=ThemeColors.LIGHT)

        # Make dialog modal
        help_window.transient(self.root)
        help_window.grab_set()

        # Title
        title_label = tk.Label(help_window, text="Floor Plan Generator Help",
                               font=("Helvetica", 14, "bold"),
                               bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        title_label.pack(pady=20)

        # Help text
        text_frame = tk.Frame(help_window, bg=ThemeColors.LIGHT, padx=20)
        text_frame.pack(fill=tk.BOTH, expand=True)

        help_text_widget = Text(text_frame, wrap=tk.WORD, bg=ThemeColors.GRADIENT_LIGHT,
                                fg=ThemeColors.DARK, font=("Helvetica", 10),
                                padx=10, pady=10)
        help_text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        help_text_widget.insert("1.0", help_text)
        help_text_widget.config(state="disabled")

        # Scrollbar
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=help_text_widget.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        help_text_widget.config(yscrollcommand=scrollbar.set)

        # Documentation link
        link_frame = tk.Frame(help_window, bg=ThemeColors.LIGHT, pady=10)
        link_frame.pack(fill=tk.X)

        link_label = tk.Label(link_frame, text="For more detailed documentation:",
                              bg=ThemeColors.LIGHT, fg=ThemeColors.DARK)
        link_label.pack(side=tk.LEFT, padx=20)

        link_button = CustomButton(
            link_frame, text="Visit Documentation",
            command=lambda: webbrowser.open("https://github.com/yourusername/floorplan-generator"),
            button_type="primary"
        )
        link_button.pack(side=tk.LEFT)

        # Close button
        close_btn = CustomButton(
            help_window, text="Close", command=help_window.destroy,
            button_type="light", width=10
        )
        close_btn.pack(pady=20)

        # Center the dialog
        help_window.update_idletasks()
        width = help_window.winfo_width()
        height = help_window.winfo_height()
        x = (self.root.winfo_width() // 2) - (width // 2) + self.root.winfo_x()
        y = (self.root.winfo_height() // 2) - (height // 2) + self.root.winfo_y()
        help_window.geometry(f"{width}x{height}+{x}+{y}")

    def check_dependencies(self):
        """Check if all required dependencies are installed."""
        try:
            import tkinter
            import PIL
            import numpy
            import trimesh
            import cv2
            return True
        except ImportError as e:
            print(f"Missing dependency: {e}")
            return False

    def setup_style(self):
        """Set up the ttk style for the application."""
        style = ttk.Style()

        # Configure TButton style
        style.configure("TButton",
                        background=ThemeColors.PRIMARY,
                        foreground="white",
                        font=("Helvetica", 10),
                        padding=5)

        # Configure TEntry style
        style.configure("TEntry",
                        fieldbackground=ThemeColors.GRADIENT_LIGHT,
                        foreground=ThemeColors.DARK)

        # Configure TCombobox style
        style.configure("TCombobox",
                        fieldbackground=ThemeColors.GRADIENT_LIGHT,
                        foreground=ThemeColors.DARK)

        # Configure TScrollbar style
        style.configure("TScrollbar",
                        background=ThemeColors.PRIMARY,
                        troughcolor=ThemeColors.GRADIENT_LIGHT)

    def check_api_configuration(self):
        """Check if API configuration exists, create default if not."""
        if not os.path.exists("api_info.json"):
            default_config = {
                "api_key": "",
                "base_url": "http://localhost:11434/v1",
                "model": "llama3:instruct"
            }

            with open("api_info.json", "w") as f:
                json.dump(default_config, f, indent=2)

            return False
        return True


def check_dependencies():
    """Check if all required dependencies are installed."""
    try:
        import tkinter
        import PIL
        import numpy
        import trimesh
        import cv2
        return True
    except ImportError as e:
        print(f"Missing dependency: {e}")
        return False


def check_api_configuration():
    """Check if API configuration exists, create default if not."""
    if not os.path.exists("api_info.json"):
        default_config = {
            "api_key": "",
            "base_url": "http://localhost:11434/v1",
            "model": "llama3:instruct"
        }

        with open("api_info.json", "w") as f:
            json.dump(default_config, f, indent=2)

        return False
    return True


def setup_style():
    """Set up the ttk style for the application."""
    style = ttk.Style()

    # Configure TButton style
    style.configure("TButton",
                    background=ThemeColors.PRIMARY,
                    foreground="white",
                    font=("Helvetica", 10),
                    padding=5)

    # Configure TEntry style
    style.configure("TEntry",
                    fieldbackground=ThemeColors.GRADIENT_LIGHT,
                    foreground=ThemeColors.DARK)

    # Configure TCombobox style
    style.configure("TCombobox",
                    fieldbackground=ThemeColors.GRADIENT_LIGHT,
                    foreground=ThemeColors.DARK)

    # Configure TScrollbar style
    style.configure("TScrollbar",
                    background=ThemeColors.PRIMARY,
                    troughcolor=ThemeColors.GRADIENT_LIGHT)


def main():
        """Main function to run the application."""
        if not check_dependencies():
            print("Error: Some required dependencies are missing.")
            print("Please install all required packages before running the application.")
            return

        api_configured = check_api_configuration()

        root = tk.Tk()
        root.title("Enhanced Floor Plan Generator")

        # Set minimum size
        root.minsize(1200, 700)

        # Center the window
        window_width = 1280
        window_height = 800
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        root.geometry(f"{window_width}x{window_height}+{center_x}+{center_y}")

        # Set up ttk style
        setup_style()

        # Create application instance
        app = DrawingApp(root)

        # Check API configuration and show settings dialog if needed
        if not api_configured:
            root.after(1000, lambda: app.show_api_settings())

        # Run the application
        root.mainloop()

if __name__ == "__main__":
        main()




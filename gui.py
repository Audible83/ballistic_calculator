"""
Ballistic Calculator GUI
Windows application with trajectory visualization
"""

import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from ballistics import (
    BallisticCalculator, LoadData, BulletProfile,
    BULLET_PROFILES, TrajectoryPoint
)
from typing import List


class BallisticCalculatorApp:
    """Main application window"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Subsonic Ballistic Calculator")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)

        # Set app icon and colors
        self.bg_color = "#1a1a2e"
        self.fg_color = "#edf2f4"
        self.accent_color = "#e63946"
        self.secondary_color = "#457b9d"

        self.root.configure(bg=self.bg_color)

        # Style configuration
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self._configure_styles()

        # Current trajectory data
        self.trajectory: List[TrajectoryPoint] = []

        # Build UI
        self._create_widgets()

        # Load default profile (45-70)
        self._load_default_profile()

    def _configure_styles(self):
        """Configure ttk styles for dark theme"""
        self.style.configure('TFrame', background=self.bg_color)
        self.style.configure('TLabel', background=self.bg_color,
                           foreground=self.fg_color, font=('Segoe UI', 10))
        self.style.configure('Header.TLabel', font=('Segoe UI', 14, 'bold'),
                           foreground=self.accent_color)
        self.style.configure('TButton', font=('Segoe UI', 10, 'bold'))
        self.style.configure('TCombobox', font=('Segoe UI', 10))
        self.style.configure('TEntry', font=('Segoe UI', 10))

    def _create_widgets(self):
        """Create all UI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left panel - Controls
        left_panel = ttk.Frame(main_frame, padding="10")
        left_panel.pack(side=tk.LEFT, fill=tk.Y)

        # Right panel - Graph and table
        right_panel = ttk.Frame(main_frame, padding="10")
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # === LEFT PANEL CONTENTS ===

        # Title
        title_label = ttk.Label(left_panel, text="BALLISTIC CALCULATOR",
                               style='Header.TLabel')
        title_label.pack(pady=(0, 20))

        subtitle = ttk.Label(left_panel, text="Subsonic Optimized | Max 200m",
                           font=('Segoe UI', 9))
        subtitle.pack(pady=(0, 20))

        # Bullet Selection
        bullet_frame = ttk.LabelFrame(left_panel, text="Bullet Profile",
                                     padding="10")
        bullet_frame.pack(fill=tk.X, pady=5)

        self.bullet_var = tk.StringVar()
        self.bullet_combo = ttk.Combobox(bullet_frame, textvariable=self.bullet_var,
                                        state='readonly', width=25)
        self.bullet_combo['values'] = list(BULLET_PROFILES.keys())
        self.bullet_combo.pack(fill=tk.X)
        self.bullet_combo.bind('<<ComboboxSelected>>', self._on_bullet_change)

        # Velocity
        vel_frame = ttk.LabelFrame(left_panel, text="Muzzle Velocity", padding="10")
        vel_frame.pack(fill=tk.X, pady=5)

        vel_input_frame = ttk.Frame(vel_frame)
        vel_input_frame.pack(fill=tk.X)

        self.velocity_var = tk.StringVar(value="300")
        vel_entry = ttk.Entry(vel_input_frame, textvariable=self.velocity_var, width=10)
        vel_entry.pack(side=tk.LEFT)
        ttk.Label(vel_input_frame, text="m/s").pack(side=tk.LEFT, padx=5)

        # Show if subsonic
        self.subsonic_label = ttk.Label(vel_frame, text="SUBSONIC",
                                       foreground="#2ecc71", font=('Segoe UI', 9, 'bold'))
        self.subsonic_label.pack(anchor=tk.W, pady=(5, 0))

        # Zero Range
        zero_frame = ttk.LabelFrame(left_panel, text="Zero Range", padding="10")
        zero_frame.pack(fill=tk.X, pady=5)

        zero_input_frame = ttk.Frame(zero_frame)
        zero_input_frame.pack(fill=tk.X)

        self.zero_var = tk.StringVar(value="75")
        zero_entry = ttk.Entry(zero_input_frame, textvariable=self.zero_var, width=10)
        zero_entry.pack(side=tk.LEFT)
        ttk.Label(zero_input_frame, text="meters").pack(side=tk.LEFT, padx=5)

        # Sight Height
        sight_frame = ttk.LabelFrame(left_panel, text="Sight Height", padding="10")
        sight_frame.pack(fill=tk.X, pady=5)

        sight_input_frame = ttk.Frame(sight_frame)
        sight_input_frame.pack(fill=tk.X)

        self.sight_var = tk.StringVar(value="4.5")
        sight_entry = ttk.Entry(sight_input_frame, textvariable=self.sight_var, width=10)
        sight_entry.pack(side=tk.LEFT)
        ttk.Label(sight_input_frame, text="cm above bore").pack(side=tk.LEFT, padx=5)

        # Environmental Conditions
        env_frame = ttk.LabelFrame(left_panel, text="Conditions", padding="10")
        env_frame.pack(fill=tk.X, pady=5)

        # Wind
        wind_row = ttk.Frame(env_frame)
        wind_row.pack(fill=tk.X, pady=2)
        ttk.Label(wind_row, text="Wind:", width=10).pack(side=tk.LEFT)
        self.wind_var = tk.StringVar(value="0")
        wind_entry = ttk.Entry(wind_row, textvariable=self.wind_var, width=8)
        wind_entry.pack(side=tk.LEFT)
        ttk.Label(wind_row, text="m/s").pack(side=tk.LEFT, padx=2)

        # Temperature
        temp_row = ttk.Frame(env_frame)
        temp_row.pack(fill=tk.X, pady=2)
        ttk.Label(temp_row, text="Temp:", width=10).pack(side=tk.LEFT)
        self.temp_var = tk.StringVar(value="15")
        temp_entry = ttk.Entry(temp_row, textvariable=self.temp_var, width=8)
        temp_entry.pack(side=tk.LEFT)
        ttk.Label(temp_row, text="°C").pack(side=tk.LEFT, padx=2)

        # Altitude
        alt_row = ttk.Frame(env_frame)
        alt_row.pack(fill=tk.X, pady=2)
        ttk.Label(alt_row, text="Altitude:", width=10).pack(side=tk.LEFT)
        self.alt_var = tk.StringVar(value="0")
        alt_entry = ttk.Entry(alt_row, textvariable=self.alt_var, width=8)
        alt_entry.pack(side=tk.LEFT)
        ttk.Label(alt_row, text="m").pack(side=tk.LEFT, padx=2)

        # Calculate Button
        calc_btn = tk.Button(left_panel, text="CALCULATE TRAJECTORY",
                           bg=self.accent_color, fg="white",
                           font=('Segoe UI', 11, 'bold'),
                           relief=tk.FLAT, padx=20, pady=10,
                           command=self._calculate)
        calc_btn.pack(fill=tk.X, pady=20)

        # === RIGHT PANEL CONTENTS ===

        # Graph
        graph_frame = ttk.LabelFrame(right_panel, text="Trajectory", padding="5")
        graph_frame.pack(fill=tk.BOTH, expand=True)

        self.fig = Figure(figsize=(8, 4), dpi=100, facecolor=self.bg_color)
        self.ax = self.fig.add_subplot(111)
        self._setup_plot()

        self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Data Table
        table_frame = ttk.LabelFrame(right_panel, text="Drop Table", padding="5")
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # Create Treeview
        columns = ('range', 'drop', 'velocity', 'energy', 'time', 'windage')
        self.table = ttk.Treeview(table_frame, columns=columns, show='headings',
                                 height=8)

        self.table.heading('range', text='Range (m)')
        self.table.heading('drop', text='Drop (cm)')
        self.table.heading('velocity', text='Velocity (m/s)')
        self.table.heading('energy', text='Energy (J)')
        self.table.heading('time', text='Time (s)')
        self.table.heading('windage', text='Wind (cm)')

        for col in columns:
            self.table.column(col, width=100, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL,
                                 command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _setup_plot(self):
        """Setup the matplotlib plot"""
        self.ax.set_facecolor('#16213e')
        self.ax.set_xlabel('Range (meters)', color=self.fg_color)
        self.ax.set_ylabel('Drop (cm)', color=self.fg_color)
        self.ax.tick_params(colors=self.fg_color)
        self.ax.grid(True, alpha=0.3, color=self.fg_color)
        self.ax.spines['bottom'].set_color(self.fg_color)
        self.ax.spines['top'].set_color(self.fg_color)
        self.ax.spines['left'].set_color(self.fg_color)
        self.ax.spines['right'].set_color(self.fg_color)

    def _load_default_profile(self):
        """Load the default 45-70 profile"""
        self.bullet_var.set("45-70_405gr")
        self.velocity_var.set("300")
        self.zero_var.set("75")
        self._update_subsonic_indicator()
        self._calculate()

    def _on_bullet_change(self, event=None):
        """Handle bullet selection change"""
        self._update_subsonic_indicator()

    def _update_subsonic_indicator(self):
        """Update the subsonic/supersonic indicator"""
        try:
            velocity = float(self.velocity_var.get())
            if velocity < 343:
                self.subsonic_label.config(text="SUBSONIC", foreground="#2ecc71")
            else:
                self.subsonic_label.config(text="SUPERSONIC", foreground="#e74c3c")
        except ValueError:
            pass

    def _calculate(self):
        """Calculate and display trajectory"""
        try:
            # Get values
            bullet_key = self.bullet_var.get()
            if not bullet_key:
                messagebox.showerror("Error", "Please select a bullet profile")
                return

            bullet = BULLET_PROFILES[bullet_key]
            velocity = float(self.velocity_var.get())
            zero_range = float(self.zero_var.get())
            sight_height = float(self.sight_var.get())
            wind = float(self.wind_var.get())
            temp = float(self.temp_var.get())
            altitude = float(self.alt_var.get())

            # Validate
            if velocity <= 0 or velocity > 500:
                messagebox.showerror("Error", "Velocity must be between 1-500 m/s")
                return
            if zero_range <= 0 or zero_range > 200:
                messagebox.showerror("Error", "Zero range must be between 1-200 m")
                return

            # Create calculator
            load = LoadData(
                bullet=bullet,
                muzzle_velocity_ms=velocity,
                zero_range_m=zero_range,
                sight_height_cm=sight_height
            )

            calc = BallisticCalculator(load)

            # Calculate trajectory
            self.trajectory = calc.calculate_trajectory(
                max_range_m=200,
                step_m=1,
                wind_speed_ms=wind,
                temperature_c=temp,
                altitude_m=altitude
            )

            # Update displays
            self._update_plot()
            self._update_table()
            self._update_subsonic_indicator()

        except ValueError as e:
            messagebox.showerror("Input Error", f"Invalid input value: {e}")
        except Exception as e:
            messagebox.showerror("Calculation Error", f"Error: {e}")

    def _update_plot(self):
        """Update the trajectory plot"""
        self.ax.clear()
        self._setup_plot()

        if not self.trajectory:
            self.canvas.draw()
            return

        ranges = [p.range_m for p in self.trajectory]
        drops = [p.drop_cm for p in self.trajectory]

        # Main trajectory line
        self.ax.plot(ranges, drops, color=self.accent_color, linewidth=2,
                    label='Trajectory')

        # Zero line
        self.ax.axhline(y=0, color=self.secondary_color, linestyle='--',
                       alpha=0.7, label='Line of Sight')

        # Mark zero point
        zero_range = float(self.zero_var.get())
        self.ax.axvline(x=zero_range, color='#2ecc71', linestyle=':',
                       alpha=0.7, label=f'Zero @ {zero_range}m')

        # Mark key distances
        for dist in [50, 100, 150, 200]:
            if dist <= max(ranges):
                idx = min(int(dist), len(self.trajectory) - 1)
                point = self.trajectory[idx]
                self.ax.plot(point.range_m, point.drop_cm, 'o',
                           color=self.fg_color, markersize=6)
                # Position label above for negative drops, below for positive
                y_offset = 10 if point.drop_cm >= 0 else -15
                self.ax.annotate(f'{point.drop_cm:.1f}cm',
                               (point.range_m, point.drop_cm),
                               textcoords="offset points",
                               xytext=(0, y_offset),
                               ha='center',
                               fontsize=8,
                               color=self.fg_color)

        self.ax.legend(loc='lower left', facecolor=self.bg_color,
                      labelcolor=self.fg_color)
        self.ax.set_xlim(0, 210)

        self.fig.tight_layout()
        self.canvas.draw()

    def _update_table(self):
        """Update the drop table"""
        # Clear existing items
        for item in self.table.get_children():
            self.table.delete(item)

        if not self.trajectory:
            return

        # Add data at 25m intervals
        for point in self.trajectory:
            if point.range_m % 25 == 0 or point.range_m == 0:
                self.table.insert('', tk.END, values=(
                    f"{point.range_m:.0f}",
                    f"{point.drop_cm:.1f}",
                    f"{point.velocity_ms:.1f}",
                    f"{point.energy_joules:.0f}",
                    f"{point.time_of_flight_s:.3f}",
                    f"{point.windage_cm:.1f}"
                ))


def main():
    """Main entry point"""
    root = tk.Tk()
    app = BallisticCalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

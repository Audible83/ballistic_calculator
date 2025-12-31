"""
Ballistic Calculator GUI
Windows application with trajectory visualization and MOA reticle
"""

import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyBboxPatch
import numpy as np

from ballistics import (
    BallisticCalculator, LoadData, BulletProfile,
    BULLET_PROFILES, TrajectoryPoint, cm_to_moa, moa_to_cm,
    DEFAULT_BC
)
from typing import List, Dict, Tuple
from dataclasses import dataclass


@dataclass
class SavedTrajectory:
    """Stored trajectory with metadata"""
    name: str
    color: str
    trajectory: List[TrajectoryPoint]
    bullet_key: str
    velocity: float
    zero_range: float
    bc: float


class BallisticCalculatorApp:
    """Main application window"""

    # Colors for multiple trajectories
    TRAJECTORY_COLORS = [
        "#e63946",  # Red
        "#2ecc71",  # Green
        "#3498db",  # Blue
        "#f39c12",  # Orange
        "#9b59b6",  # Purple
        "#1abc9c",  # Teal
        "#e74c3c",  # Crimson
        "#00cec9",  # Cyan
    ]

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Subsonic Ballistic Calculator")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)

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

        # Stored trajectories
        self.trajectories: Dict[str, SavedTrajectory] = {}
        self.current_color_idx = 0

        # Current working trajectory
        self.current_trajectory: List[TrajectoryPoint] = []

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
        self.style.configure('TNotebook', background=self.bg_color)
        self.style.configure('TNotebook.Tab', font=('Segoe UI', 10, 'bold'),
                           padding=[10, 5])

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
        self._create_left_panel(left_panel)

        # === RIGHT PANEL CONTENTS ===
        self._create_right_panel(right_panel)

    def _create_left_panel(self, parent):
        """Create left control panel"""
        # Title
        title_label = ttk.Label(parent, text="BALLISTIC CALCULATOR",
                               style='Header.TLabel')
        title_label.pack(pady=(0, 10))

        subtitle = ttk.Label(parent, text="Subsonic Optimized | Max 200m",
                           font=('Segoe UI', 9))
        subtitle.pack(pady=(0, 15))

        # Bullet Selection
        bullet_frame = ttk.LabelFrame(parent, text="Bullet Profile", padding="10")
        bullet_frame.pack(fill=tk.X, pady=5)

        self.bullet_var = tk.StringVar()
        self.bullet_combo = ttk.Combobox(bullet_frame, textvariable=self.bullet_var,
                                        state='readonly', width=25)
        self.bullet_combo['values'] = list(BULLET_PROFILES.keys())
        self.bullet_combo.pack(fill=tk.X)
        self.bullet_combo.bind('<<ComboboxSelected>>', self._on_bullet_change)

        # Velocity
        vel_frame = ttk.LabelFrame(parent, text="Muzzle Velocity", padding="10")
        vel_frame.pack(fill=tk.X, pady=5)

        vel_input_frame = ttk.Frame(vel_frame)
        vel_input_frame.pack(fill=tk.X)

        self.velocity_var = tk.StringVar(value="300")
        vel_entry = ttk.Entry(vel_input_frame, textvariable=self.velocity_var, width=10)
        vel_entry.pack(side=tk.LEFT)
        ttk.Label(vel_input_frame, text="m/s").pack(side=tk.LEFT, padx=5)

        self.subsonic_label = ttk.Label(vel_frame, text="SUBSONIC",
                                       foreground="#2ecc71", font=('Segoe UI', 9, 'bold'))
        self.subsonic_label.pack(anchor=tk.W, pady=(5, 0))

        # Ballistic Coefficient
        bc_frame = ttk.LabelFrame(parent, text="Ballistic Coefficient (G1)", padding="10")
        bc_frame.pack(fill=tk.X, pady=5)

        bc_input_frame = ttk.Frame(bc_frame)
        bc_input_frame.pack(fill=tk.X)

        self.bc_var = tk.StringVar(value=str(DEFAULT_BC))
        bc_entry = ttk.Entry(bc_input_frame, textvariable=self.bc_var, width=10)
        bc_entry.pack(side=tk.LEFT)
        ttk.Label(bc_input_frame, text=f"(std: {DEFAULT_BC})").pack(side=tk.LEFT, padx=5)

        # BC info label
        bc_info = ttk.Label(bc_frame, text="Higher BC = less drag",
                           font=('Segoe UI', 8), foreground='#888888')
        bc_info.pack(anchor=tk.W, pady=(2, 0))

        # Zero Range
        zero_frame = ttk.LabelFrame(parent, text="Zero Range", padding="10")
        zero_frame.pack(fill=tk.X, pady=5)

        zero_input_frame = ttk.Frame(zero_frame)
        zero_input_frame.pack(fill=tk.X)

        self.zero_var = tk.StringVar(value="75")
        zero_entry = ttk.Entry(zero_input_frame, textvariable=self.zero_var, width=10)
        zero_entry.pack(side=tk.LEFT)
        ttk.Label(zero_input_frame, text="meters").pack(side=tk.LEFT, padx=5)

        # Sight Height
        sight_frame = ttk.LabelFrame(parent, text="Sight Height", padding="10")
        sight_frame.pack(fill=tk.X, pady=5)

        sight_input_frame = ttk.Frame(sight_frame)
        sight_input_frame.pack(fill=tk.X)

        self.sight_var = tk.StringVar(value="4.5")
        sight_entry = ttk.Entry(sight_input_frame, textvariable=self.sight_var, width=10)
        sight_entry.pack(side=tk.LEFT)
        ttk.Label(sight_input_frame, text="cm above bore").pack(side=tk.LEFT, padx=5)

        # Environmental Conditions
        env_frame = ttk.LabelFrame(parent, text="Conditions", padding="10")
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

        # Buttons frame
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, pady=10)

        # Calculate Button
        calc_btn = tk.Button(btn_frame, text="CALCULATE",
                           bg=self.accent_color, fg="white",
                           font=('Segoe UI', 10, 'bold'),
                           relief=tk.FLAT, padx=15, pady=8,
                           command=self._calculate)
        calc_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        # Add to comparison button
        add_btn = tk.Button(btn_frame, text="+ ADD",
                          bg=self.secondary_color, fg="white",
                          font=('Segoe UI', 10, 'bold'),
                          relief=tk.FLAT, padx=15, pady=8,
                          command=self._add_trajectory)
        add_btn.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Saved Trajectories List
        saved_frame = ttk.LabelFrame(parent, text="Saved Trajectories", padding="10")
        saved_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Listbox for saved trajectories
        self.traj_listbox = tk.Listbox(saved_frame, bg='#16213e', fg=self.fg_color,
                                       selectbackground=self.secondary_color,
                                       font=('Segoe UI', 9), height=6)
        self.traj_listbox.pack(fill=tk.BOTH, expand=True)

        # Remove button
        remove_btn = tk.Button(saved_frame, text="Remove Selected",
                             bg="#c0392b", fg="white",
                             font=('Segoe UI', 9),
                             relief=tk.FLAT, pady=5,
                             command=self._remove_trajectory)
        remove_btn.pack(fill=tk.X, pady=(5, 0))

        # Clear all button
        clear_btn = tk.Button(saved_frame, text="Clear All",
                            bg="#7f8c8d", fg="white",
                            font=('Segoe UI', 9),
                            relief=tk.FLAT, pady=5,
                            command=self._clear_trajectories)
        clear_btn.pack(fill=tk.X, pady=(5, 0))

    def _create_right_panel(self, parent):
        """Create right panel with tabs"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Tab 1: Trajectory Graph
        graph_tab = ttk.Frame(self.notebook)
        self.notebook.add(graph_tab, text="Trajectory Graph")
        self._create_trajectory_tab(graph_tab)

        # Tab 2: MOA Reticle
        reticle_tab = ttk.Frame(self.notebook)
        self.notebook.add(reticle_tab, text="MOA Reticle")
        self._create_reticle_tab(reticle_tab)

        # Tab 3: Drop Table
        table_tab = ttk.Frame(self.notebook)
        self.notebook.add(table_tab, text="Drop Table")
        self._create_table_tab(table_tab)

        # Bind tab change to refresh
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

    def _create_trajectory_tab(self, parent):
        """Create trajectory graph tab"""
        self.traj_fig = Figure(figsize=(8, 5), dpi=100, facecolor=self.bg_color)
        self.traj_ax = self.traj_fig.add_subplot(111)
        self._setup_traj_plot()

        self.traj_canvas = FigureCanvasTkAgg(self.traj_fig, master=parent)
        self.traj_canvas.draw()
        self.traj_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _create_reticle_tab(self, parent):
        """Create MOA reticle view tab"""
        # Info label
        info_frame = ttk.Frame(parent)
        info_frame.pack(fill=tk.X, pady=5)
        ttk.Label(info_frame, text="Range markers shown offset to side with labels",
                 font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=5)

        # Reticle figure
        self.reticle_fig = Figure(figsize=(6, 6), dpi=100, facecolor=self.bg_color)
        self.reticle_ax = self.reticle_fig.add_subplot(111)

        self.reticle_canvas = FigureCanvasTkAgg(self.reticle_fig, master=parent)
        self.reticle_canvas.draw()
        self.reticle_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _create_table_tab(self, parent):
        """Create drop table tab"""
        # Trajectory selector
        select_frame = ttk.Frame(parent)
        select_frame.pack(fill=tk.X, pady=5)

        ttk.Label(select_frame, text="Show:").pack(side=tk.LEFT, padx=5)
        self.table_traj_var = tk.StringVar(value="Current")
        self.table_combo = ttk.Combobox(select_frame, textvariable=self.table_traj_var,
                                       state='readonly', width=25)
        self.table_combo['values'] = ['Current']
        self.table_combo.pack(side=tk.LEFT)
        self.table_combo.bind('<<ComboboxSelected>>', lambda e: self._update_table())

        # Table
        table_frame = ttk.Frame(parent)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        columns = ('range', 'drop_cm', 'drop_moa', 'velocity', 'energy', 'time')
        self.table = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)

        self.table.heading('range', text='Range (m)')
        self.table.heading('drop_cm', text='Drop (cm)')
        self.table.heading('drop_moa', text='Drop (MOA)')
        self.table.heading('velocity', text='Velocity (m/s)')
        self.table.heading('energy', text='Energy (J)')
        self.table.heading('time', text='Time (s)')

        for col in columns:
            self.table.column(col, width=100, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL,
                                 command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _setup_traj_plot(self):
        """Setup the trajectory plot"""
        self.traj_ax.set_facecolor('#16213e')
        self.traj_ax.set_xlabel('Range (meters)', color=self.fg_color)
        self.traj_ax.set_ylabel('Drop (cm)', color=self.fg_color)
        self.traj_ax.tick_params(colors=self.fg_color)
        self.traj_ax.grid(True, alpha=0.3, color=self.fg_color)
        for spine in self.traj_ax.spines.values():
            spine.set_color(self.fg_color)

    def _load_default_profile(self):
        """Load the default 45-70 profile"""
        self.bullet_var.set("45-70_405gr")
        self.velocity_var.set("300")
        self.bc_var.set(str(BULLET_PROFILES["45-70_405gr"].bc_g1))
        self.zero_var.set("75")
        self._update_subsonic_indicator()
        self._calculate()

    def _on_bullet_change(self, event=None):
        """Handle bullet selection change"""
        self._update_subsonic_indicator()
        # Update BC to bullet's default BC
        bullet_key = self.bullet_var.get()
        if bullet_key and bullet_key in BULLET_PROFILES:
            bullet = BULLET_PROFILES[bullet_key]
            self.bc_var.set(str(bullet.bc_g1))

    def _on_tab_change(self, event=None):
        """Handle tab change"""
        current_tab = self.notebook.index(self.notebook.select())
        if current_tab == 1:  # Reticle tab
            self._update_reticle()
        elif current_tab == 2:  # Table tab
            self._update_table()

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

    def _get_next_color(self) -> str:
        """Get next color for trajectory"""
        color = self.TRAJECTORY_COLORS[self.current_color_idx % len(self.TRAJECTORY_COLORS)]
        self.current_color_idx += 1
        return color

    def _calculate(self):
        """Calculate and display trajectory"""
        try:
            bullet_key = self.bullet_var.get()
            if not bullet_key:
                messagebox.showerror("Error", "Please select a bullet profile")
                return

            bullet = BULLET_PROFILES[bullet_key]
            velocity = float(self.velocity_var.get())
            bc = float(self.bc_var.get())
            zero_range = float(self.zero_var.get())
            sight_height = float(self.sight_var.get())
            wind = float(self.wind_var.get())
            temp = float(self.temp_var.get())
            altitude = float(self.alt_var.get())

            if velocity <= 0 or velocity > 500:
                messagebox.showerror("Error", "Velocity must be between 1-500 m/s")
                return
            if zero_range <= 0 or zero_range > 200:
                messagebox.showerror("Error", "Zero range must be between 1-200 m")
                return
            if bc <= 0 or bc > 1.0:
                messagebox.showerror("Error", "BC must be between 0.01 and 1.0")
                return

            load = LoadData(
                bullet=bullet,
                muzzle_velocity_ms=velocity,
                zero_range_m=zero_range,
                sight_height_cm=sight_height,
                bc_override=bc
            )

            calc = BallisticCalculator(load)
            self.current_trajectory = calc.calculate_trajectory(
                max_range_m=200,
                step_m=1,
                wind_speed_ms=wind,
                temperature_c=temp,
                altitude_m=altitude
            )

            self._update_traj_plot()
            self._update_subsonic_indicator()

            # Update table combo
            self._update_table_combo()

        except ValueError as e:
            messagebox.showerror("Input Error", f"Invalid input value: {e}")
        except Exception as e:
            messagebox.showerror("Calculation Error", f"Error: {e}")

    def _add_trajectory(self):
        """Add current trajectory to saved list"""
        if not self.current_trajectory:
            messagebox.showwarning("Warning", "Calculate a trajectory first")
            return

        bullet_key = self.bullet_var.get()
        velocity = float(self.velocity_var.get())
        bc = float(self.bc_var.get())
        zero_range = float(self.zero_var.get())

        # Create name (include BC)
        name = f"{bullet_key} @ {velocity}m/s BC:{bc} (Z:{zero_range}m)"

        if name in self.trajectories:
            messagebox.showinfo("Info", "This trajectory is already saved")
            return

        color = self._get_next_color()

        self.trajectories[name] = SavedTrajectory(
            name=name,
            color=color,
            trajectory=self.current_trajectory.copy(),
            bullet_key=bullet_key,
            velocity=velocity,
            zero_range=zero_range,
            bc=bc
        )

        # Update listbox
        self.traj_listbox.insert(tk.END, name)
        self.traj_listbox.itemconfig(tk.END, fg=color)

        # Update displays
        self._update_traj_plot()
        self._update_table_combo()

    def _remove_trajectory(self):
        """Remove selected trajectory"""
        selection = self.traj_listbox.curselection()
        if not selection:
            return

        idx = selection[0]
        name = self.traj_listbox.get(idx)
        del self.trajectories[name]
        self.traj_listbox.delete(idx)

        self._update_traj_plot()
        self._update_table_combo()

    def _clear_trajectories(self):
        """Clear all saved trajectories"""
        self.trajectories.clear()
        self.traj_listbox.delete(0, tk.END)
        self.current_color_idx = 0

        self._update_traj_plot()
        self._update_table_combo()

    def _update_table_combo(self):
        """Update table trajectory selector"""
        values = ['Current'] + list(self.trajectories.keys())
        self.table_combo['values'] = values

    def _update_traj_plot(self):
        """Update the trajectory plot"""
        self.traj_ax.clear()
        self._setup_traj_plot()

        # Plot saved trajectories
        for name, saved in self.trajectories.items():
            ranges = [p.range_m for p in saved.trajectory]
            drops = [p.drop_cm for p in saved.trajectory]
            self.traj_ax.plot(ranges, drops, color=saved.color, linewidth=2,
                            label=name, alpha=0.8)

        # Plot current trajectory
        if self.current_trajectory:
            ranges = [p.range_m for p in self.current_trajectory]
            drops = [p.drop_cm for p in self.current_trajectory]
            self.traj_ax.plot(ranges, drops, color='white', linewidth=2,
                            label='Current', linestyle='--')

        # Zero line
        self.traj_ax.axhline(y=0, color=self.secondary_color, linestyle='-',
                           alpha=0.5, linewidth=1)

        # Mark key distances on current trajectory
        if self.current_trajectory:
            for dist in [50, 100, 150, 200]:
                if dist < len(self.current_trajectory):
                    point = self.current_trajectory[dist]
                    self.traj_ax.plot(point.range_m, point.drop_cm, 'wo', markersize=5)
                    y_offset = 10 if point.drop_cm >= 0 else -15
                    self.traj_ax.annotate(f'{point.drop_cm:.1f}cm\n{point.drop_moa:.1f}MOA',
                                        (point.range_m, point.drop_cm),
                                        textcoords="offset points",
                                        xytext=(0, y_offset),
                                        ha='center', fontsize=7,
                                        color=self.fg_color)

        if self.trajectories or self.current_trajectory:
            self.traj_ax.legend(loc='lower left', facecolor=self.bg_color,
                              labelcolor=self.fg_color, fontsize=8)

        self.traj_ax.set_xlim(0, 210)
        self.traj_fig.tight_layout()
        self.traj_canvas.draw()

    def _update_reticle(self):
        """Update MOA reticle view"""
        self.reticle_ax.clear()
        self.reticle_ax.set_facecolor('#0a0a0a')
        self.reticle_ax.set_aspect('equal')

        # MOA range for display
        moa_range = 35  # +/- 35 MOA to fit all range markers

        # Draw reticle
        self._draw_moa_reticle(moa_range)

        # Plot all trajectory range points offset to the side
        self._plot_all_range_points()

        self.reticle_ax.set_xlim(-moa_range, moa_range)
        self.reticle_ax.set_ylim(-moa_range, moa_range)
        self.reticle_ax.set_xlabel('Windage (MOA)', color=self.fg_color)
        self.reticle_ax.set_ylabel('Elevation (MOA)', color=self.fg_color)
        self.reticle_ax.tick_params(colors=self.fg_color)

        for spine in self.reticle_ax.spines.values():
            spine.set_color(self.fg_color)

        self.reticle_fig.tight_layout()
        self.reticle_canvas.draw()

    def _draw_moa_reticle(self, moa_range: int):
        """Draw Leupold-style MOA circle reticle"""
        # Background circles at MOA intervals
        for moa in range(5, moa_range + 1, 5):
            circle = Circle((0, 0), moa, fill=False, color='#333333',
                           linewidth=0.5, linestyle='-')
            self.reticle_ax.add_patch(circle)
            # Label on left side
            self.reticle_ax.text(-moa - 1, 0, f'{moa}', color='#444444',
                               fontsize=7, ha='right', va='center')

        # Main crosshairs
        self.reticle_ax.axhline(y=0, color='#00ff00', linewidth=1.5, alpha=0.8)
        self.reticle_ax.axvline(x=0, color='#00ff00', linewidth=1.5, alpha=0.8)

        # MOA hash marks on crosshairs
        for moa in range(-moa_range, moa_range + 1, 5):
            if moa != 0:
                # Horizontal hash marks
                self.reticle_ax.plot([moa, moa], [-0.5, 0.5], color='#00ff00',
                                   linewidth=1)
                # Vertical hash marks
                self.reticle_ax.plot([-0.5, 0.5], [moa, moa], color='#00ff00',
                                   linewidth=1)

        # Center dot
        self.reticle_ax.plot(0, 0, 'o', color='#00ff00', markersize=8)

        # Inner circle (fine aiming)
        inner_circle = Circle((0, 0), 2, fill=False, color='#00ff00',
                             linewidth=1, linestyle='-')
        self.reticle_ax.add_patch(inner_circle)

    def _plot_all_range_points(self):
        """Plot all range markers for each trajectory, offset to the side"""
        # Ranges to show
        ranges_to_show = [25, 50, 75, 100, 125, 150, 175, 200]

        # Calculate horizontal offset for each trajectory
        # Current trajectory at offset 0, saved trajectories spread out
        all_trajectories = []

        # Add current trajectory first
        if self.current_trajectory:
            all_trajectories.append(('Current', 'white', self.current_trajectory))

        # Add saved trajectories
        for name, saved in self.trajectories.items():
            short_name = name.split('@')[0].strip()[:12]
            all_trajectories.append((short_name, saved.color, saved.trajectory))

        if not all_trajectories:
            return

        # Spread trajectories horizontally
        num_traj = len(all_trajectories)
        x_spacing = 6  # MOA spacing between trajectory columns
        start_x = -((num_traj - 1) * x_spacing) / 2

        for traj_idx, (name, color, trajectory) in enumerate(all_trajectories):
            x_offset = start_x + (traj_idx * x_spacing)

            # Draw vertical line for this trajectory's column
            self.reticle_ax.axvline(x=x_offset, color=color, linewidth=0.5,
                                   alpha=0.3, linestyle=':')

            # Label at top
            self.reticle_ax.text(x_offset, 33, name, color=color,
                               fontsize=8, ha='center', va='bottom',
                               fontweight='bold')

            # Plot each range point
            for dist in ranges_to_show:
                if dist < len(trajectory):
                    point = trajectory[dist]
                    drop_moa = point.drop_moa

                    # Draw the dot
                    marker = 's' if name == 'Current' else 'o'
                    self.reticle_ax.plot(x_offset, drop_moa, marker,
                                       color=color, markersize=8,
                                       markeredgecolor='white',
                                       markeredgewidth=1)

                    # Range label to the right of dot
                    self.reticle_ax.text(x_offset + 1.5, drop_moa,
                                       f'{dist}m',
                                       color=color, fontsize=7,
                                       ha='left', va='center')

                    # MOA value to the left of dot
                    self.reticle_ax.text(x_offset - 1.5, drop_moa,
                                       f'{drop_moa:.1f}',
                                       color='#888888', fontsize=6,
                                       ha='right', va='center')

    def _update_table(self):
        """Update the drop table"""
        for item in self.table.get_children():
            self.table.delete(item)

        # Get selected trajectory
        selected = self.table_traj_var.get()
        if selected == "Current":
            trajectory = self.current_trajectory
        elif selected in self.trajectories:
            trajectory = self.trajectories[selected].trajectory
        else:
            return

        if not trajectory:
            return

        # Add data at 25m intervals
        for point in trajectory:
            if int(point.range_m) % 25 == 0:
                self.table.insert('', tk.END, values=(
                    f"{point.range_m:.0f}",
                    f"{point.drop_cm:.1f}",
                    f"{point.drop_moa:.1f}",
                    f"{point.velocity_ms:.1f}",
                    f"{point.energy_joules:.0f}",
                    f"{point.time_of_flight_s:.3f}"
                ))


def main():
    """Main entry point"""
    root = tk.Tk()
    app = BallisticCalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

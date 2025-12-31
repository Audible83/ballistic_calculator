"""
Ballistic Calculator Engine
Optimized for subsonic shooting with max range of 200 meters
"""

import math
import json
import os
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

# Standard/default BC value
DEFAULT_BC = 0.3

# Path to profiles file
PROFILES_FILE = os.path.join(os.path.dirname(__file__), 'profiles.json')


@dataclass
class BulletProfile:
    """Bullet profile data"""
    id: str
    name: str
    caliber: str
    weight_grains: float
    bc_g1: float = DEFAULT_BC
    diameter_inches: float = 0.308
    default_velocity: float = 300

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'BulletProfile':
        return cls(**data)


@dataclass
class TrajectoryPoint:
    """Single point on trajectory"""
    range_m: float
    drop_cm: float
    velocity_ms: float
    energy_joules: float
    time_of_flight_s: float
    windage_cm: float
    drop_moa: float = 0.0
    windage_moa: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def cm_to_moa(cm: float, range_m: float) -> float:
    """Convert centimeters to MOA at a given range"""
    if range_m <= 0:
        return 0.0
    return (cm / range_m) * 34.377


def moa_to_cm(moa: float, range_m: float) -> float:
    """Convert MOA to centimeters at a given range"""
    return moa * range_m * 0.02908


class ProfileManager:
    """Manages bullet profiles - load, save, add, delete"""

    def __init__(self, profiles_file: str = PROFILES_FILE):
        self.profiles_file = profiles_file
        self.profiles: Dict[str, BulletProfile] = {}
        self.load_profiles()

    def load_profiles(self):
        """Load profiles from JSON file"""
        try:
            if os.path.exists(self.profiles_file):
                with open(self.profiles_file, 'r') as f:
                    data = json.load(f)
                    for p in data.get('profiles', []):
                        profile = BulletProfile.from_dict(p)
                        self.profiles[profile.id] = profile
        except Exception as e:
            print(f"Error loading profiles: {e}")
            self.profiles = {}

    def save_profiles(self):
        """Save profiles to JSON file"""
        try:
            data = {
                'profiles': [p.to_dict() for p in self.profiles.values()]
            }
            with open(self.profiles_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving profiles: {e}")

    def get_profile(self, profile_id: str) -> Optional[BulletProfile]:
        """Get a profile by ID"""
        return self.profiles.get(profile_id)

    def get_all_profiles(self) -> List[BulletProfile]:
        """Get all profiles"""
        return list(self.profiles.values())

    def add_profile(self, profile: BulletProfile) -> bool:
        """Add a new profile"""
        if profile.id in self.profiles:
            return False
        self.profiles[profile.id] = profile
        self.save_profiles()
        return True

    def update_profile(self, profile: BulletProfile) -> bool:
        """Update an existing profile"""
        if profile.id not in self.profiles:
            return False
        self.profiles[profile.id] = profile
        self.save_profiles()
        return True

    def delete_profile(self, profile_id: str) -> bool:
        """Delete a profile"""
        if profile_id not in self.profiles:
            return False
        del self.profiles[profile_id]
        self.save_profiles()
        return True


class BallisticCalculator:
    """
    Ballistic trajectory calculator using point mass model
    Optimized for subsonic velocities
    """

    GRAVITY = 9.80665
    AIR_DENSITY_SEA_LEVEL = 1.225
    SPEED_OF_SOUND = 343.0

    def __init__(
        self,
        profile: BulletProfile,
        muzzle_velocity_ms: float,
        zero_range_m: float,
        sight_height_cm: float = 4.5,
        bc_override: float = None
    ):
        self.profile = profile
        self.muzzle_velocity = muzzle_velocity_ms
        self.zero_range = zero_range_m
        self.sight_height = sight_height_cm
        self.bc = bc_override if bc_override is not None else profile.bc_g1

    def grains_to_kg(self, grains: float) -> float:
        return grains * 0.0000647989

    def calculate_drag_coefficient(self, velocity: float, bc: float) -> float:
        mach = velocity / self.SPEED_OF_SOUND

        if mach < 0.5:
            cd_g1 = 0.1198
        elif mach < 0.7:
            cd_g1 = 0.1198 + (mach - 0.5) * 0.15
        elif mach < 0.9:
            cd_g1 = 0.1498 + (mach - 0.7) * 0.25
        elif mach < 1.0:
            cd_g1 = 0.1998 + (mach - 0.9) * 0.5
        elif mach < 1.1:
            cd_g1 = 0.2498 + (mach - 1.0) * 1.5
        else:
            cd_g1 = 0.3998 - (mach - 1.1) * 0.1

        return cd_g1 / bc

    def calculate_trajectory(
        self,
        max_range_m: float = 200,
        step_m: float = 1,
        wind_speed_ms: float = 0,
        wind_angle_deg: float = 90,
        temperature_c: float = 15,
        altitude_m: float = 0
    ) -> List[TrajectoryPoint]:
        """Calculate bullet trajectory"""
        temp_k = temperature_c + 273.15
        pressure_ratio = math.exp(-altitude_m / 8500)
        temp_ratio = 288.15 / temp_k
        air_density = self.AIR_DENSITY_SEA_LEVEL * pressure_ratio * temp_ratio

        mass_kg = self.grains_to_kg(self.profile.weight_grains)
        diameter_m = self.profile.diameter_inches * 0.0254
        area = math.pi * (diameter_m / 2) ** 2

        v = self.muzzle_velocity

        launch_angle = self._find_zero_angle(
            mass_kg, area, air_density, wind_speed_ms, wind_angle_deg
        )

        trajectory = []

        x = 0.0
        y = self.sight_height / 100
        z = 0.0
        vx = v * math.cos(math.radians(launch_angle))
        vy = v * math.sin(math.radians(launch_angle))
        vz = 0.0
        t = 0.0

        wind_x = wind_speed_ms * math.cos(math.radians(wind_angle_deg))
        wind_z = wind_speed_ms * math.sin(math.radians(wind_angle_deg))

        dt = 0.0001
        next_range = 0

        while x < max_range_m + step_m and y > -10:
            if x >= next_range:
                velocity = math.sqrt(vx**2 + vy**2 + vz**2)
                energy = 0.5 * mass_kg * velocity**2

                sight_height_m = self.sight_height / 100
                los_drop_per_m = sight_height_m / self.zero_range
                los_height_at_x = sight_height_m - (x * los_drop_per_m)

                drop = (y - los_height_at_x) * 100
                windage = z * 100

                drop_moa = cm_to_moa(drop, x) if x > 0 else 0.0
                windage_moa = cm_to_moa(windage, x) if x > 0 else 0.0

                trajectory.append(TrajectoryPoint(
                    range_m=round(x, 1),
                    drop_cm=round(drop, 2),
                    velocity_ms=round(velocity, 1),
                    energy_joules=round(energy, 0),
                    time_of_flight_s=round(t, 4),
                    windage_cm=round(windage, 2),
                    drop_moa=round(drop_moa, 2),
                    windage_moa=round(windage_moa, 2)
                ))
                next_range += step_m

            vrx = vx - wind_x
            vrz = vz - wind_z
            vr = math.sqrt(vrx**2 + vy**2 + vrz**2)

            cd = self.calculate_drag_coefficient(vr, self.bc)
            drag = 0.5 * air_density * vr**2 * cd * area

            if vr > 0:
                ax = -drag * vrx / (mass_kg * vr)
                ay = -drag * vy / (mass_kg * vr) - self.GRAVITY
                az = -drag * vrz / (mass_kg * vr)
            else:
                ax = 0
                ay = -self.GRAVITY
                az = 0

            vx += ax * dt
            vy += ay * dt
            vz += az * dt

            x += vx * dt
            y += vy * dt
            z += vz * dt
            t += dt

        return trajectory

    def _find_zero_angle(
        self,
        mass_kg: float,
        area: float,
        air_density: float,
        wind_speed_ms: float,
        wind_angle_deg: float
    ) -> float:
        sight_height = self.sight_height / 100

        angle_low = 0.0
        angle_high = 5.0

        for _ in range(50):
            angle = (angle_low + angle_high) / 2
            drop = self._simulate_drop(
                angle, self.zero_range, mass_kg, area, air_density,
                wind_speed_ms, wind_angle_deg, sight_height
            )

            if drop < 0:
                angle_low = angle
            else:
                angle_high = angle

            if abs(drop) < 0.0001:
                break

        return angle

    def _simulate_drop(
        self,
        angle_deg: float,
        target_range: float,
        mass_kg: float,
        area: float,
        air_density: float,
        wind_speed_ms: float,
        wind_angle_deg: float,
        sight_height: float
    ) -> float:
        v = self.muzzle_velocity

        x = 0.0
        y = sight_height
        vx = v * math.cos(math.radians(angle_deg))
        vy = v * math.sin(math.radians(angle_deg))

        wind_x = wind_speed_ms * math.cos(math.radians(wind_angle_deg))
        dt = 0.0001

        while x < target_range:
            vrx = vx - wind_x
            vr = math.sqrt(vrx**2 + vy**2)

            cd = self.calculate_drag_coefficient(vr, self.bc)
            drag = 0.5 * air_density * vr**2 * cd * area

            if vr > 0:
                ax = -drag * vrx / (mass_kg * vr)
                ay = -drag * vy / (mass_kg * vr) - self.GRAVITY
            else:
                ax = 0
                ay = -self.GRAVITY

            vx += ax * dt
            vy += ay * dt
            x += vx * dt
            y += vy * dt

        return y

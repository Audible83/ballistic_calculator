"""
Ballistic Calculator Engine
Optimized for subsonic shooting with max range of 200 meters
"""

import math
from dataclasses import dataclass
from typing import List, Tuple


# Standard/default BC value
DEFAULT_BC = 0.3


@dataclass
class BulletProfile:
    """Bullet profile data"""
    name: str
    caliber: str
    weight_grains: float
    bc_g1: float = DEFAULT_BC  # Ballistic coefficient (G1 model), default 0.3
    diameter_inches: float = 0.308  # Default to .30 cal


@dataclass
class LoadData:
    """Load configuration"""
    bullet: BulletProfile
    muzzle_velocity_ms: float  # meters per second
    zero_range_m: float  # meters
    sight_height_cm: float  # height of sight above bore in cm
    bc_override: float = None  # Optional BC override (if None, uses bullet's BC)


@dataclass
class TrajectoryPoint:
    """Single point on trajectory"""
    range_m: float
    drop_cm: float
    velocity_ms: float
    energy_joules: float
    time_of_flight_s: float
    windage_cm: float  # for crosswind
    drop_moa: float = 0.0  # drop in MOA
    windage_moa: float = 0.0  # windage in MOA


def cm_to_moa(cm: float, range_m: float) -> float:
    """Convert centimeters to MOA at a given range"""
    if range_m <= 0:
        return 0.0
    # 1 MOA = 2.908 cm at 100m
    # MOA = (cm / range_m) * (100 / 2.908)
    return (cm / range_m) * 34.377  # 100/2.908 ≈ 34.377


def moa_to_cm(moa: float, range_m: float) -> float:
    """Convert MOA to centimeters at a given range"""
    # cm = MOA * range_m * 2.908 / 100
    return moa * range_m * 0.02908


# Pre-defined bullet profiles
BULLET_PROFILES = {
    "45-70_405gr": BulletProfile(
        name="45-70 Government 405gr",
        caliber=".45-70",
        weight_grains=405,
        bc_g1=0.281,  # G1 BC for 405gr lead round nose
        diameter_inches=0.458
    ),
    "45acp_230gr": BulletProfile(
        name=".45 ACP 230gr",
        caliber=".45 ACP",
        weight_grains=230,
        bc_g1=0.195,
        diameter_inches=0.452
    ),
    "9mm_147gr": BulletProfile(
        name="9mm 147gr Subsonic",
        caliber="9mm",
        weight_grains=147,
        bc_g1=0.212,
        diameter_inches=0.355
    ),
    "300blk_220gr": BulletProfile(
        name=".300 BLK 220gr Subsonic",
        caliber=".300 BLK",
        weight_grains=220,
        bc_g1=0.608,
        diameter_inches=0.308
    ),
    "308_200gr": BulletProfile(
        name=".308 Win 200gr Subsonic",
        caliber=".308 Win",
        weight_grains=200,
        bc_g1=0.585,
        diameter_inches=0.308
    ),
}


class BallisticCalculator:
    """
    Ballistic trajectory calculator using point mass model
    Optimized for subsonic velocities
    """

    # Constants
    GRAVITY = 9.80665  # m/s^2
    AIR_DENSITY_SEA_LEVEL = 1.225  # kg/m^3
    SPEED_OF_SOUND = 343.0  # m/s at sea level

    def __init__(self, load_data: LoadData):
        self.load = load_data
        self.bullet = load_data.bullet
        # Use BC override if provided, otherwise use bullet's BC
        self.bc = load_data.bc_override if load_data.bc_override is not None else self.bullet.bc_g1

    def grains_to_kg(self, grains: float) -> float:
        """Convert grains to kilograms"""
        return grains * 0.0000647989

    def calculate_drag_coefficient(self, velocity: float, bc: float) -> float:
        """
        Calculate drag coefficient based on velocity and BC
        Uses simplified G1 drag model
        """
        # Reference projectile sectional density
        ref_sd = 1.0  # lb/in^2 for G1

        # Mach number
        mach = velocity / self.SPEED_OF_SOUND

        # G1 drag coefficient varies with Mach number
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

        # Adjust for actual BC
        return cd_g1 / bc

    def calculate_trajectory(
        self,
        max_range_m: float = 200,
        step_m: float = 1,
        wind_speed_ms: float = 0,
        wind_angle_deg: float = 90,  # 90 = full crosswind
        temperature_c: float = 15,
        altitude_m: float = 0
    ) -> List[TrajectoryPoint]:
        """
        Calculate bullet trajectory from muzzle to max range
        Returns list of trajectory points
        """
        # Adjust air density for altitude and temperature
        temp_k = temperature_c + 273.15
        pressure_ratio = math.exp(-altitude_m / 8500)
        temp_ratio = 288.15 / temp_k
        air_density = self.AIR_DENSITY_SEA_LEVEL * pressure_ratio * temp_ratio

        # Bullet properties
        mass_kg = self.grains_to_kg(self.bullet.weight_grains)
        diameter_m = self.bullet.diameter_inches * 0.0254
        area = math.pi * (diameter_m / 2) ** 2

        # Initial conditions
        v = self.muzzle_velocity = self.load.muzzle_velocity_ms

        # Calculate initial angle for zero
        # First pass: find the required launch angle
        launch_angle = self._find_zero_angle(
            mass_kg, area, air_density, wind_speed_ms, wind_angle_deg
        )

        # Now calculate full trajectory with correct angle
        trajectory = []

        # State variables
        x = 0.0  # horizontal distance
        y = self.load.sight_height_cm / 100  # start at bore height (convert to m)
        z = 0.0  # lateral (windage)
        vx = v * math.cos(math.radians(launch_angle))
        vy = v * math.sin(math.radians(launch_angle))
        vz = 0.0
        t = 0.0

        # Wind components
        wind_x = wind_speed_ms * math.cos(math.radians(wind_angle_deg))
        wind_z = wind_speed_ms * math.sin(math.radians(wind_angle_deg))

        dt = 0.0001  # time step (0.1ms for accuracy)

        next_range = 0

        while x < max_range_m + step_m and y > -10:  # Stop if bullet drops 10m below origin
            # Record point at each step interval
            if x >= next_range:
                velocity = math.sqrt(vx**2 + vy**2 + vz**2)
                energy = 0.5 * mass_kg * velocity**2

                # Height relative to line of sight
                # Line of sight goes from sight (at height sight_height_cm) to zero point
                # At zero range, LOS height = sight_height
                # LOS has a slight downward angle to hit zero at zero_range
                sight_height_m = self.load.sight_height_cm / 100

                # Calculate where line of sight is at this distance
                # LOS starts at sight_height and intersects bullet path at zero_range
                los_drop_per_m = sight_height_m / self.load.zero_range_m
                los_height_at_x = sight_height_m - (x * los_drop_per_m)

                # Drop is bullet height minus LOS height (negative means below LOS)
                drop = (y - los_height_at_x) * 100  # Convert to cm
                windage = z * 100  # Convert to cm

                # Calculate MOA values
                drop_moa = cm_to_moa(drop, x) if x > 0 else 0.0
                windage_moa = cm_to_moa(windage, x) if x > 0 else 0.0

                trajectory.append(TrajectoryPoint(
                    range_m=x,
                    drop_cm=drop,
                    velocity_ms=velocity,
                    energy_joules=energy,
                    time_of_flight_s=t,
                    windage_cm=windage,
                    drop_moa=drop_moa,
                    windage_moa=windage_moa
                ))
                next_range += step_m

            # Velocity relative to air (accounting for wind)
            vrx = vx - wind_x
            vrz = vz - wind_z
            vr = math.sqrt(vrx**2 + vy**2 + vrz**2)

            # Drag (using BC from load or bullet)
            cd = self.calculate_drag_coefficient(vr, self.bc)
            drag = 0.5 * air_density * vr**2 * cd * area

            # Drag acceleration components
            if vr > 0:
                ax = -drag * vrx / (mass_kg * vr)
                ay = -drag * vy / (mass_kg * vr) - self.GRAVITY
                az = -drag * vrz / (mass_kg * vr)
            else:
                ax = 0
                ay = -self.GRAVITY
                az = 0

            # Update velocities
            vx += ax * dt
            vy += ay * dt
            vz += az * dt

            # Update positions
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
        """Find launch angle that gives zero drop at zero range"""
        zero_range = self.load.zero_range_m
        sight_height = self.load.sight_height_cm / 100

        # Binary search for correct angle
        angle_low = 0.0
        angle_high = 5.0  # Max 5 degrees for subsonic

        for _ in range(50):  # 50 iterations for precision
            angle = (angle_low + angle_high) / 2
            drop = self._simulate_drop(
                angle, zero_range, mass_kg, area, air_density,
                wind_speed_ms, wind_angle_deg, sight_height
            )

            if drop < 0:  # Shooting low
                angle_low = angle
            else:  # Shooting high
                angle_high = angle

            if abs(drop) < 0.0001:  # Within 0.1mm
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
        """Simulate bullet drop at target range for given angle"""
        v = self.load.muzzle_velocity_ms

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

        return y  # Return height at target range (should be ~sight_height for zero)

    def get_drop_table(
        self,
        max_range_m: float = 200,
        step_m: float = 25,
        **kwargs
    ) -> List[TrajectoryPoint]:
        """Get trajectory at specified intervals"""
        full_trajectory = self.calculate_trajectory(max_range_m, 1, **kwargs)

        table = []
        for point in full_trajectory:
            if point.range_m % step_m == 0:
                table.append(point)

        return table

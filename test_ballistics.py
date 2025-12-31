"""Test script for ballistics engine"""
from ballistics import BallisticCalculator, LoadData, BULLET_PROFILES

print('Ballistics engine OK')

load = LoadData(
    bullet=BULLET_PROFILES['45-70_405gr'],
    muzzle_velocity_ms=300,
    zero_range_m=75,
    sight_height_cm=4.5
)

calc = BallisticCalculator(load)
traj = calc.calculate_trajectory(max_range_m=200)

print(f'Trajectory calculated: {len(traj)} points')
print('Sample data at key ranges:')
print(f'{"Range":>6} {"Drop":>10} {"Velocity":>10} {"Energy":>8}')
print('-' * 38)

for p in traj:
    if int(p.range_m) in [0, 25, 50, 75, 100, 125, 150, 175, 200]:
        print(f'{p.range_m:5.0f}m {p.drop_cm:9.1f}cm {p.velocity_ms:9.1f}m/s {p.energy_joules:7.0f}J')

print('\nTest passed!')

"""
Ballistic Calculator Web Application
Flask-based web interface
"""

from flask import Flask, render_template, request, jsonify
from ballistics import (
    BallisticCalculator, ProfileManager, BulletProfile, DEFAULT_BC
)

app = Flask(__name__)
profile_manager = ProfileManager()


@app.route('/')
def index():
    """Main page"""
    profiles = profile_manager.get_all_profiles()
    return render_template('index.html', profiles=profiles, default_bc=DEFAULT_BC)


@app.route('/api/profiles', methods=['GET'])
def get_profiles():
    """Get all bullet profiles"""
    profiles = [p.to_dict() for p in profile_manager.get_all_profiles()]
    return jsonify(profiles)


@app.route('/api/profiles', methods=['POST'])
def add_profile():
    """Add a new bullet profile"""
    data = request.json

    # Generate ID from name
    profile_id = data.get('name', '').lower().replace(' ', '_').replace('.', '')

    profile = BulletProfile(
        id=profile_id,
        name=data.get('name', 'New Profile'),
        caliber=data.get('caliber', ''),
        weight_grains=float(data.get('weight_grains', 150)),
        bc_g1=float(data.get('bc_g1', DEFAULT_BC)),
        diameter_inches=float(data.get('diameter_inches', 0.308)),
        default_velocity=float(data.get('default_velocity', 300))
    )

    if profile_manager.add_profile(profile):
        return jsonify({'success': True, 'profile': profile.to_dict()})
    else:
        return jsonify({'success': False, 'error': 'Profile ID already exists'}), 400


@app.route('/api/profiles/<profile_id>', methods=['PUT'])
def update_profile(profile_id):
    """Update an existing profile"""
    data = request.json

    profile = BulletProfile(
        id=profile_id,
        name=data.get('name', ''),
        caliber=data.get('caliber', ''),
        weight_grains=float(data.get('weight_grains', 150)),
        bc_g1=float(data.get('bc_g1', DEFAULT_BC)),
        diameter_inches=float(data.get('diameter_inches', 0.308)),
        default_velocity=float(data.get('default_velocity', 300))
    )

    if profile_manager.update_profile(profile):
        return jsonify({'success': True, 'profile': profile.to_dict()})
    else:
        return jsonify({'success': False, 'error': 'Profile not found'}), 404


@app.route('/api/profiles/<profile_id>', methods=['DELETE'])
def delete_profile(profile_id):
    """Delete a profile"""
    if profile_manager.delete_profile(profile_id):
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'error': 'Profile not found'}), 404


@app.route('/api/calculate', methods=['POST'])
def calculate():
    """Calculate trajectory"""
    data = request.json

    profile_id = data.get('profile_id')
    profile = profile_manager.get_profile(profile_id)

    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    try:
        calc = BallisticCalculator(
            profile=profile,
            muzzle_velocity_ms=float(data.get('velocity', 300)),
            zero_range_m=float(data.get('zero_range', 75)),
            sight_height_cm=float(data.get('sight_height', 4.5)),
            bc_override=float(data.get('bc')) if data.get('bc') else None
        )

        trajectory = calc.calculate_trajectory(
            max_range_m=200,
            step_m=1,
            wind_speed_ms=float(data.get('wind', 0)),
            temperature_c=float(data.get('temperature', 15)),
            altitude_m=float(data.get('altitude', 0))
        )

        # Return trajectory data
        traj_data = [p.to_dict() for p in trajectory]

        # Get key points for table (every 25m)
        table_data = [p.to_dict() for p in trajectory if int(p.range_m) % 25 == 0]

        return jsonify({
            'success': True,
            'trajectory': traj_data,
            'table': table_data,
            'profile': profile.to_dict(),
            'settings': {
                'velocity': data.get('velocity'),
                'bc': data.get('bc') or profile.bc_g1,
                'zero_range': data.get('zero_range')
            }
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 400


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

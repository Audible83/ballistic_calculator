# Subsonic Ballistic Calculator

A web-based ballistic trajectory calculator optimized for subsonic ammunition, providing accurate drop calculations up to 200 meters.

## Features

- **Trajectory Calculations**: Point-mass ballistic model with Runge-Kutta numerical integration
- **Environmental Corrections**: Wind speed/angle, temperature, and altitude adjustments
- **Custom Bullet Profiles**: Create, edit, and manage ammunition profiles with ballistic coefficients
- **Trajectory Comparison**: Save and compare up to 8 different trajectories side-by-side
- **Visual Tools**:
  - Interactive trajectory graph (Chart.js)
  - MOA reticle display with range markers
  - Detailed drop tables (25m intervals)

## Pre-loaded Profiles

- 45-70 Government 405gr
- .45 ACP 230gr Subsonic
- 9mm 147gr Subsonic
- .300 BLK 220gr Subsonic
- .308 Win 200gr Subsonic
- 45-70-500

## Installation

### Requirements
- Python 3.8+
- Flask 2.3.0+

### Setup

```bash
# Clone the repository
git clone git@github.com:Audible83/ballistic_calculator.git
cd ballistic_calculator

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

Or on Windows, simply run:
```batch
run_webapp.bat
```

The application will be available at `http://localhost:5000`

## Usage

1. **Select a Profile**: Choose a bullet profile from the dropdown or create a custom one
2. **Set Parameters**:
   - Muzzle velocity (m/s)
   - Ballistic coefficient (G1)
   - Zero range (m)
   - Sight height (cm)
3. **Environmental Conditions** (optional):
   - Wind speed and angle
   - Temperature
4. **Calculate**: Click "Calculate Trajectory" to generate results
5. **Compare**: Save trajectories to compare different loads or conditions

## Technical Details

### Ballistic Model
- Point-mass trajectory simulation
- Runge-Kutta integration (dt = 0.0001s)
- Mach-dependent drag coefficient (0.5 - 1.1+ Mach)
- G1 ballistic coefficient standard

### Output Metrics
- Bullet drop (cm and MOA)
- Remaining velocity (m/s)
- Kinetic energy (Joules)
- Time of flight (seconds)
- Wind drift/windage (cm and MOA)

### Constants
- Gravity: 9.80665 m/s²
- Sea level air density: 1.225 kg/m³
- Speed of sound: 343 m/s
- Subsonic threshold: < 343 m/s

## Project Structure

```
ballistic_calculator/
├── app.py              # Flask API server
├── ballistics.py       # Physics engine
├── profiles.json       # Bullet profile database
├── requirements.txt    # Python dependencies
├── run_webapp.bat      # Windows launcher
└── templates/
    └── index.html      # Web interface
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main application |
| GET | `/api/profiles` | List all profiles |
| POST | `/api/profiles` | Create new profile |
| PUT | `/api/profiles/<id>` | Update profile |
| DELETE | `/api/profiles/<id>` | Delete profile |
| POST | `/api/calculate` | Calculate trajectory |

## License

This project is for personal use.

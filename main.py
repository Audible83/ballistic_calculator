"""
Subsonic Ballistic Calculator
Main entry point for the application

Default configuration:
- 45-70 Government, 405gr bullet
- 300 m/s muzzle velocity
- Zero at 75 meters
- Optimized for subsonic shooting
- Max range: 200 meters
"""

import sys
import os

# Add the project directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import main

if __name__ == "__main__":
    main()

"""Source-checkout launcher for Pixel Water Buddy."""
import sys
from pathlib import Path

# The script shares its name with the package. Prefer src/ in a checkout.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
if __name__ == "water_reminder":
    del sys.modules[__name__]

from water_reminder.app import main

if __name__ == "__main__":
    main()

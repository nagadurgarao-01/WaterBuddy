# 💧 Pixel Water Buddy — Your Personal Desktop Hydration Companion

**Pixel Water Buddy** is a Windows hydration reminder starring WaterBuddy, a translucent cyan droplet carrying a little glass of water.

Instead of plain, disruptive notifications, your buddy walks onto your screen, checks in with you, reacts to your choices with genuine emotion, and keeps track of your daily habits.

---

## 🎮 How It Works

```
           ┌───────────────┐
           │    WAITING    │ ◄─── Silent background timer in Windows System Tray
           └───────┬───────┘
                   │ Timer triggers
                   ▼
           ┌───────────────┐
           │  WALKING IN   │ ◄─── Smooth walk-in from the screen's right edge
           └───────┬───────┘
                   ▼
           ┌───────────────┐
           │   REMINDING   │ ◄─── Character stops & speech bubble appears
           └───────┬───────┘
                   │
           ┌───────┴────────┐
           ▼                ▼
     ┌───────────┐    ┌───────────┐
     │ DRINK NOW │    │ DRINK LATER│
     └─────┬─────┘    └─────┬─────┘
           ▼                ▼
     ┌───────────┐    ┌───────────┐
     │   HAPPY   │    │    SAD    │
     │ 🥂 Toasts │    │ 🥺 Slumps  │
     └─────┬─────┘    └─────┬─────┘
           └────────┬────────┘
                    ▼
             ┌─────────────┐
             │ WALKING OUT │ ◄─── Playful after a drink, sad shuffle after postponing
             └──────┬──────┘
                    ▼
              WAITING AGAIN   (Resets for regular interval or snooze)
```

1. **Arriving 🚶** On each reminder the buddy randomly picks a walk, moonwalk, high-knee march, 3D walk, or 3D run. During the run, the buddy starts small in the distance and curves toward you, growing larger as it reaches the reminder card.
2. **Interactive Reminder 💧**: A clean speech bubble opens with your choices:
   - **💧 I'll drink now**: Confirms your hydration break.
   - **😴 Drink later**: Postpones the reminder (default 10 minutes snooze).
3. **Emotional Reactions**:
   - **"I'll drink now" 😊** WaterBuddy lifts its glass, smiles, and nods. Your count increases by one glass.
   - **"Drink later" 😔** WaterBuddy lowers its glass and looks down.
4. **Leaving ⏰** After a drink, WaterBuddy leaves with a playful exit. After postponement it takes short, slow steps off-screen with the same sad expression and returns after the snooze interval.

---

## 🎨 Visual & Technical Architecture

- **Transparent Floating Desktop Overlay**: Uses PyQt6 `WA_TranslucentBackground`, `FramelessWindowHint`, and `WindowStaysOnTopHint`.
- **Reminder artwork** uses a transparent WaterBuddy atlas for entrances, the toast, and the sad walk. Run `uv run --group artwork python scripts/build_waterbuddy_toast.py` to rebuild the toast atlas, then `uv run --group artwork python scripts/build_reminder_droplet.py` to rebuild the reminder atlas.
- **Draggable Window**: You can click and drag your buddy anywhere on your screen.
- **Sound Effects**: Procedurally synthesized 8-bit chimes via standard Windows audio (`winsound`), completely zero-latency and toggleable.
- **Windows System Tray & Auto-Start**:
  - Tray icon displaying progress tooltip (`Today: 4/8 glasses 💧`).
  - Context menu with instant testing (`🎬 Test Reminder Animation`), quick drink logging, pause options, and settings.
  - Optional Windows startup auto-launch via Windows User Registry.
- **Habit Tracking & 7-Day History**: Persistent JSON storage (`settings.json` and `stats.json` in `%APPDATA%\PixelWaterBuddy`) tracking streaks and past week history.

---

## 🚀 Running the Application

### Prerequisites
- Windows 10 / 11
- Python 3.12+ (or [uv](https://docs.astral.sh/uv/))

### Quick Start
Using `uv`:
```bash
uv run water-reminder
```
Or directly with Python:
```bash
python water_reminder.py
```

While the buddy is off-screen, right-click its tray icon and choose **Preview 3D Run** or **Preview 3D Walk**. Choose **I'll drink now** for the toast and matching exit, or **Drink later** for the sad shuffle. These previews count drinks and schedule snoozes just like regular reminders.

Choose **Play WaterBuddy Toast** in the tray menu for the translucent droplet's standalone animated toast. It plays automatically from entrance to exit and does not log a drink.

### Running the Test Suite
```bash
uv run python tests/test_state_machine.py
```

---

## ⚙️ Configuration & Customization

Open settings at any time by double-clicking the system tray icon or right-clicking and selecting **📊 Settings & Habits...**:
- **Reminder Frequency**: 15m, 30m, 45m, 60m, 90m, 120m, or custom minutes.
- **Snooze Duration**: 5m, 10m, 15m.
- **Daily Target**: Default 8 glasses (customizable).
- **Audio Toggle**: Enable or disable 8-bit sound effects.
- **Windows Auto-Start**: Toggle launching Pixel Water Buddy when Windows starts.
- **Walk Speed**: Adjust companion movement speed.

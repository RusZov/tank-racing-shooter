# Tank Racing Combat

A 2D top-down tank racing game with combat built in Python using Pygame.

## Description

Race your tank around the track while destroying enemy tanks. Be the first to reach the finish line after eliminating all opponents!

## Features

- **Player Tank**: Green tank with independent turret rotation
- **Enemy Tanks**: 3 AI-controlled red tanks that follow waypoints and shoot at you
- **Combat System**: Health bars, reload mechanics, collision detection
- **Track**: Oval racing track with walls and obstacles
- **Camera**: Smooth camera following the player
- **Minimap**: Real-time minimap showing all tanks and finish line
- **UI**: Health display, kill counter, reload indicator, control hints

## Requirements

- Python 3.10+
- Pygame

## Installation

1. Install dependencies:
```bash
pip install pygame
```

2. Run the game:
```bash
python game.py
```

## Controls

| Key/Action | Description |
|------------|-------------|
| **W** / **↑** | Move forward |
| **S** / **↓** | Move backward |
| **A** / **←** | Rotate hull left |
| **D** / **→** | Rotate hull right |
| **Mouse** | Aim turret |
| **Left Mouse Button** | Fire |
| **R** | Restart (after game over/victory) |

## Gameplay

1. **Objective**: Destroy all 3 enemy tanks and reach the finish line
2. **Health**: You have 100 HP, enemies have 60 HP each (dies in 2-3 hits)
3. **Reload**: 0.5 second cooldown between shots
4. **Win Condition**: Kill all enemies AND cross the finish line
5. **Lose Condition**: Your HP reaches 0

## Game Elements

- **Green Tank**: Player
- **Red Tanks**: Enemies
- **Gray Walls**: Track boundaries (cannot pass through)
- **Brown Obstacles**: Static obstacles to avoid
- **Green Checkered Area**: Finish line
- **Yellow Circles**: Bullets

## Technical Details

- 60 FPS target
- Map size: 2000x1500 pixels
- Screen size: 1200x800 pixels
- Camera smoothly follows player
- All collisions handled (tank vs wall, tank vs obstacle, tank vs tank, bullet vs everything)

## License

MIT License 

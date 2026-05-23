"""
Tank Racing Combat - 2D top-down tank racing game with combat
==============================================================
Controls:
- W/A/S/D or Arrow Keys - Move forward/backward/rotate hull
- Mouse - Aim turret
- Left Mouse Button - Fire
- R - Restart after game over/victory

Features:
- Player tank with independent turret rotation
- AI enemy tanks that follow waypoints and shoot at player
- Collision detection (tanks vs walls, bullets vs tanks/walls)
- Health system, reload mechanic
- Track with obstacles and finish line
- Camera following the player
"""

import pygame
import math
from typing import List, Tuple, Optional
from dataclasses import dataclass

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# ============================================================================
# CONFIGURATION
# ============================================================================

@dataclass
class GameConfig:
    """Game configuration settings"""
    SCREEN_WIDTH: int = 1200
    SCREEN_HEIGHT: int = 800
    FPS: int = 60
    
    # Tank settings
    PLAYER_SPEED: float = 3.0
    PLAYER_ROTATION_SPEED: float = 3.0
    TURRET_ROTATION_SPEED: float = 5.0
    PLAYER_MAX_HP: int = 100
    PLAYER_SIZE: int = 40
    PLAYER_COLOR: Tuple[int, int, int] = (50, 200, 50)
    
    # Enemy settings
    ENEMY_SPEED: float = 2.5
    ENEMY_ROTATION_SPEED: float = 2.0
    ENEMY_MAX_HP: int = 60  # Dies in 2-3 hits
    ENEMY_SIZE: int = 40
    ENEMY_COLOR: Tuple[int, int, int] = (200, 50, 50)
    ENEMY_RELOAD_TIME: float = 1.5  # seconds
    ENEMY_SHOOT_ANGLE: float = 20.0  # degrees tolerance to shoot
    
    # Bullet settings
    BULLET_SPEED: float = 8.0
    BULLET_RADIUS: int = 5
    BULLET_DAMAGE: int = 30
    BULLET_LIFETIME: float = 3.0  # seconds
    RELOAD_TIME: float = 0.5  # seconds for player
    
    # Colors
    WALL_COLOR: Tuple[int, int, int] = (100, 100, 100)
    OBSTACLE_COLOR: Tuple[int, int, int] = (139, 90, 43)
    FINISH_COLOR: Tuple[int, int, int] = (50, 255, 50)
    BG_COLOR: Tuple[int, int, int] = (30, 30, 30)
    UI_COLOR: Tuple[int, int, int] = (255, 255, 255)
    
    # Map settings
    MAP_WIDTH: int = 2000
    MAP_HEIGHT: int = 1500

config = GameConfig()

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def angle_between(v1: pygame.math.Vector2, v2: pygame.math.Vector2) -> float:
    """Calculate angle between two vectors in degrees"""
    return math.degrees(math.atan2(v2.y - v1.y, v2.x - v1.x))

def normalize_angle(angle: float) -> float:
    """Normalize angle to [-180, 180] range"""
    while angle > 180:
        angle -= 360
    while angle < -180:
        angle += 360
    return angle

def distance(p1: pygame.math.Vector2, p2: pygame.math.Vector2) -> float:
    """Calculate distance between two points"""
    return math.sqrt((p2.x - p1.x)**2 + (p2.y - p1.y)**2)

# ============================================================================
# CLASSES
# ============================================================================

class Bullet:
    """Bullet class representing projectiles"""
    
    def __init__(self, position: pygame.math.Vector2, direction: pygame.math.Vector2, 
                 owner: str = "player"):
        self.position = pygame.math.Vector2(position)
        self.direction = pygame.math.Vector2(direction).normalize()
        self.speed = config.BULLET_SPEED
        self.radius = config.BULLET_RADIUS
        self.damage = config.BULLET_DAMAGE
        self.lifetime = config.BULLET_LIFETIME
        self.owner = owner  # "player" or "enemy"
        self.alive = True
        
    def update(self, dt: float):
        """Update bullet position and lifetime"""
        self.position += self.direction * self.speed * (dt * 60)
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            
    def draw(self, screen: pygame.Surface, camera_offset: pygame.math.Vector2):
        """Draw the bullet"""
        draw_pos = self.position - camera_offset
        pygame.draw.circle(screen, (255, 255, 0), (int(draw_pos.x), int(draw_pos.y)), self.radius)
        
    def get_rect(self) -> pygame.Rect:
        """Get collision rectangle"""
        return pygame.Rect(self.position.x - self.radius, self.position.y - self.radius,
                          self.radius * 2, self.radius * 2)


class Tank:
    """Base tank class with common functionality"""
    
    def __init__(self, position: pygame.math.Vector2, color: Tuple[int, int, int], 
                 max_hp: int, size: int):
        self.position = pygame.math.Vector2(position)
        self.color = color
        self.max_hp = max_hp
        self.hp = max_hp
        self.size = size
        self.hull_angle = 0.0  # Body rotation angle
        self.turret_angle = 0.0  # Turret rotation angle (relative to hull)
        self.velocity = pygame.math.Vector2(0, 0)
        self.reload_time = 0.0
        self.alive = True
        self.invincible_timer = 0.0  # Brief invincibility after spawn
        
    def get_forward_vector(self) -> pygame.math.Vector2:
        """Get forward direction vector based on hull angle"""
        rad = math.radians(self.hull_angle)
        return pygame.math.Vector2(math.cos(rad), math.sin(rad))
    
    def get_turret_direction(self) -> pygame.math.Vector2:
        """Get turret direction vector"""
        total_angle = self.hull_angle + self.turret_angle
        rad = math.radians(total_angle)
        return pygame.math.Vector2(math.cos(rad), math.sin(rad))
    
    def get_rect(self) -> pygame.Rect:
        """Get collision rectangle"""
        return pygame.Rect(self.position.x - self.size//2, self.position.y - self.size//2,
                          self.size, self.size)
    
    def take_damage(self, damage: int):
        """Take damage"""
        if self.invincible_timer <= 0:
            self.hp -= damage
            self.invincible_timer = 0.3  # Brief invincibility
            if self.hp <= 0:
                self.hp = 0
                self.alive = False
                
    def can_shoot(self) -> bool:
        """Check if tank can shoot"""
        return self.reload_time <= 0 and self.alive
    
    def shoot(self) -> Optional[Bullet]:
        """Fire a bullet"""
        if not self.can_shoot():
            return None
        self.reload_time = self.get_reload_time()
        turret_dir = self.get_turret_direction()
        bullet_pos = self.position + turret_dir * (self.size // 2 + 10)
        return Bullet(bullet_pos, turret_dir, owner="enemy" if isinstance(self, EnemyTank) else "player")
    
    def get_reload_time(self) -> float:
        """Get reload time (override in subclasses)"""
        return config.RELOAD_TIME
    
    def update(self, dt: float):
        """Update tank state"""
        if self.reload_time > 0:
            self.reload_time -= dt
        if self.invincible_timer > 0:
            self.invincible_timer -= dt
            
    def draw(self, screen: pygame.Surface, camera_offset: pygame.math.Vector2):
        """Draw the tank"""
        if not self.alive:
            return
            
        draw_pos = self.position - camera_offset
        
        # Draw hull (rotated rectangle)
        hull_surf = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        hull_rect = hull_surf.get_rect(center=(self.size//2, self.size//2))
        pygame.draw.rect(hull_surf, self.color, hull_rect, border_radius=5)
        
        # Rotate hull
        rotated_hull = pygame.transform.rotate(hull_surf, -self.hull_angle)
        rotated_rect = rotated_hull.get_rect(center=draw_pos)
        screen.blit(rotated_hull, rotated_rect)
        
        # Draw turret (circle with barrel)
        total_angle = self.hull_angle + self.turret_angle
        turret_center = draw_pos
        turret_radius = self.size // 3
        
        # Turret base
        pygame.draw.circle(screen, (50, 50, 50), (int(turret_center.x), int(turret_center.y)), turret_radius)
        
        # Barrel
        barrel_end = turret_center + self.get_turret_direction() * (self.size // 2)
        pygame.draw.line(screen, (30, 30, 30), turret_center, barrel_end, 6)
        
        # Health bar
        if self.hp < self.max_hp:
            hp_bar_width = self.size
            hp_bar_height = 5
            hp_ratio = self.hp / self.max_hp
            hp_x = draw_pos.x - self.size // 2
            hp_y = draw_pos.y - self.size // 2 - 10
            
            # Background
            pygame.draw.rect(screen, (100, 0, 0), (hp_x, hp_y, hp_bar_width, hp_bar_height))
            # Health
            pygame.draw.rect(screen, (0, 255, 0), (hp_x, hp_y, int(hp_bar_width * hp_ratio), hp_bar_height))


class PlayerTank(Tank):
    """Player-controlled tank"""
    
    def __init__(self, position: pygame.math.Vector2):
        super().__init__(position, config.PLAYER_COLOR, config.PLAYER_MAX_HP, config.PLAYER_SIZE)
        self.speed = config.PLAYER_SPEED
        self.rotation_speed = config.PLAYER_ROTATION_SPEED
        self.turret_speed = config.TURRET_ROTATION_SPEED
        
    def get_reload_time(self) -> float:
        return config.RELOAD_TIME
    
    def handle_input(self, keys: pygame.key.ScancodeWrapper, mouse_pos: Tuple[int, int],
                     camera_offset: pygame.math.Vector2):
        """Handle player input"""
        if not self.alive:
            return
            
        # Movement
        forward = self.get_forward_vector()
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.position += forward * self.speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.position -= forward * self.speed * 0.5
            
        # Rotation
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.hull_angle -= self.rotation_speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.hull_angle += self.rotation_speed
            
        # Turret aiming
        world_mouse_pos = pygame.math.Vector2(mouse_pos) + camera_offset
        to_mouse = world_mouse_pos - self.position
        target_angle = math.degrees(math.atan2(to_mouse.y, to_mouse.x))
        
        # Smooth turret rotation towards mouse
        current_total = self.hull_angle + self.turret_angle
        angle_diff = normalize_angle(target_angle - current_total)
        
        if abs(angle_diff) > 1:
            self.turret_angle += angle_diff * self.turret_speed / 10
            # Keep turret angle reasonable
            self.turret_angle = max(-90, min(90, self.turret_angle))
            
    def update(self, dt: float):
        super().update(dt)


class EnemyTank(Tank):
    """AI-controlled enemy tank"""
    
    def __init__(self, position: pygame.math.Vector2, waypoints: List[pygame.math.Vector2]):
        super().__init__(position, config.ENEMY_COLOR, config.ENEMY_MAX_HP, config.ENEMY_SIZE)
        self.waypoints = waypoints
        self.current_waypoint = 0
        self.speed = config.ENEMY_SPEED
        self.rotation_speed = config.ENEMY_ROTATION_SPEED
        self.detection_range = 400
        self.shoot_cooldown = 0.0
        
    def get_reload_time(self) -> float:
        return config.ENEMY_RELOAD_TIME
    
    def update_ai(self, dt: float, player: PlayerTank, all_tanks: List['Tank']):
        """Update AI behavior"""
        if not self.alive:
            return
            
        # Follow waypoints
        if self.current_waypoint < len(self.waypoints):
            target = self.waypoints[self.current_waypoint]
            to_target = target - self.position
            
            if to_target.length() < 30:
                # Reached waypoint, move to next
                self.current_waypoint = (self.current_waypoint + 1) % len(self.waypoints)
            else:
                # Move towards waypoint
                target_angle = math.degrees(math.atan2(to_target.y, to_target.x))
                angle_diff = normalize_angle(target_angle - self.hull_angle)
                
                if abs(angle_diff) > 5:
                    if angle_diff > 0:
                        self.hull_angle += self.rotation_speed
                    else:
                        self.hull_angle -= self.rotation_speed
                else:
                    forward = self.get_forward_vector()
                    self.position += forward * self.speed
                    
        # Avoid collisions with other tanks
        for tank in all_tanks:
            if tank is not self and tank.alive:
                dist = distance(self.position, tank.position)
                if dist < self.size + 10:
                    # Push away
                    push_dir = (self.position - tank.position).normalize()
                    self.position += push_dir * 2
                    
        # Check if player is in range and line of sight
        to_player = player.position - self.position
        dist_to_player = to_player.length()
        
        if dist_to_player < self.detection_range and player.alive:
            # Calculate angle to player
            player_angle = math.degrees(math.atan2(to_player.y, to_player.x))
            current_total = self.hull_angle + self.turret_angle
            angle_diff = abs(normalize_angle(player_angle - current_total))
            
            # Rotate turret towards player
            angle_to_player = normalize_angle(player_angle - self.hull_angle)
            if abs(angle_to_player) > 1:
                if angle_to_player > 0:
                    self.turret_angle += min(3, angle_to_player)
                else:
                    self.turret_angle -= min(3, abs(angle_to_player))
                self.turret_angle = max(-90, min(90, self.turret_angle))
            
            # Shoot if angle is good and cooldown is ready
            if angle_diff < config.ENEMY_SHOOT_ANGLE and self.can_shoot():
                # Simple line of sight check
                if self._has_line_of_sight(player.position, all_tanks):
                    return self.shoot()
                    
        return None
        
    def _has_line_of_sight(self, target: pygame.math.Vector2, all_tanks: List['Tank']) -> bool:
        """Check if there's a clear line of sight to target"""
        direction = (target - self.position).normalize()
        dist = distance(self.position, target)
        
        # Check along the line for obstacles
        for i in range(int(dist // 10)):
            check_pos = self.position + direction * (i * 10)
            for tank in all_tanks:
                if tank.alive and tank is not self:
                    if distance(check_pos, tank.position) < tank.size // 2 + 5:
                        return False
        return True


class Obstacle:
    """Static obstacle on the map"""
    
    def __init__(self, x: int, y: int, width: int, height: int, color: Tuple[int, int, int]):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        
    def draw(self, screen: pygame.Surface, camera_offset: pygame.math.Vector2):
        """Draw the obstacle"""
        draw_rect = self.rect.copy()
        draw_rect.x -= camera_offset.x
        draw_rect.y -= camera_offset.y
        pygame.draw.rect(screen, self.color, draw_rect, border_radius=3)
        
    def get_rect(self) -> pygame.Rect:
        return self.rect


class FinishLine:
    """Finish line area"""
    
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        
    def draw(self, screen: pygame.Surface, camera_offset: pygame.math.Vector2):
        """Draw the finish line"""
        draw_rect = self.rect.copy()
        draw_rect.x -= camera_offset.x
        draw_rect.y -= camera_offset.y
        
        # Draw checkered pattern
        check_size = 20
        for row in range(self.rect.height // check_size + 1):
            for col in range(self.rect.width // check_size + 1):
                color = config.FINISH_COLOR if (row + col) % 2 == 0 else (255, 255, 255)
                rect = pygame.Rect(draw_rect.x + col * check_size, 
                                  draw_rect.y + row * check_size,
                                  check_size, check_size)
                pygame.draw.rect(screen, color, rect)
                
    def get_rect(self) -> pygame.Rect:
        return self.rect


class Wall:
    """Boundary wall"""
    
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        
    def draw(self, screen: pygame.Surface, camera_offset: pygame.math.Vector2):
        """Draw the wall"""
        draw_rect = self.rect.copy()
        draw_rect.x -= camera_offset.x
        draw_rect.y -= camera_offset.y
        pygame.draw.rect(screen, config.WALL_COLOR, draw_rect)
        
    def get_rect(self) -> pygame.Rect:
        return self.rect


class Game:
    """Main game class managing the game loop"""
    
    def __init__(self):
        self.screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        pygame.display.set_caption("Tank Racing Combat")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 72)
        
        self.reset_game()
        
    def reset_game(self):
        """Reset/initialize game state"""
        # Create track boundaries (simple rectangular track)
        self.walls: List[Wall] = []
        outer_wall = Wall(50, 50, config.MAP_WIDTH - 100, config.MAP_HEIGHT - 100)
        inner_wall = Wall(300, 300, config.MAP_WIDTH - 600, config.MAP_HEIGHT - 600)
        self.walls = [outer_wall, inner_wall]
        
        # Add some obstacles
        self.obstacles: List[Obstacle] = [
            Obstacle(500, 200, 80, 80, config.OBSTACLE_COLOR),
            Obstacle(900, 400, 100, 60, config.OBSTACLE_COLOR),
            Obstacle(1200, 600, 70, 100, config.OBSTACLE_COLOR),
            Obstacle(600, 800, 90, 90, config.OBSTACLE_COLOR),
            Obstacle(1400, 300, 60, 120, config.OBSTACLE_COLOR),
        ]
        
        # Finish line
        self.finish_line = FinishLine(200, 600, 50, 200)
        
        # Waypoints for enemy tanks (circular path)
        center_x, center_y = config.MAP_WIDTH // 2, config.MAP_HEIGHT // 2
        radius_x, radius_y = 500, 350
        self.waypoints = [
            pygame.math.Vector2(center_x + radius_x, center_y),
            pygame.math.Vector2(center_x, center_y - radius_y),
            pygame.math.Vector2(center_x - radius_x, center_y),
            pygame.math.Vector2(center_x, center_y + radius_y),
        ]
        
        # Create player
        self.player = PlayerTank(pygame.math.Vector2(150, 700))
        
        # Create enemy tanks at different starting positions
        self.enemies: List[EnemyTank] = [
            EnemyTank(pygame.math.Vector2(1000, 200), self.waypoints),
            EnemyTank(pygame.math.Vector2(800, 900), self.waypoints),
            EnemyTank(pygame.math.Vector2(1500, 500), self.waypoints),
        ]
        
        # Bullets
        self.bullets: List[Bullet] = []
        
        # Game state
        self.camera_offset = pygame.math.Vector2(0, 0)
        self.kills = 0
        self.game_over = False
        self.victory = False
        self.race_finished = False
        
    def update_camera(self):
        """Update camera to follow player"""
        target_x = self.player.position.x - config.SCREEN_WIDTH // 2
        target_y = self.player.position.y - config.SCREEN_HEIGHT // 2
        
        # Clamp camera to map bounds
        target_x = max(0, min(target_x, config.MAP_WIDTH - config.SCREEN_WIDTH))
        target_y = max(0, min(target_y, config.MAP_HEIGHT - config.SCREEN_HEIGHT))
        
        # Smooth camera movement
        self.camera_offset.x += (target_x - self.camera_offset.x) * 0.1
        self.camera_offset.y += (target_y - self.camera_offset.y) * 0.1
        
    def check_collisions(self):
        """Check and handle collisions"""
        all_tanks = [self.player] + self.enemies
        
        # Tank vs Walls
        for tank in all_tanks:
            if not tank.alive:
                continue
            tank_rect = tank.get_rect()
            for wall in self.walls:
                if tank_rect.colliderect(wall.get_rect()):
                    # Push tank back
                    tank_center = tank.position
                    wall_center = pygame.math.Vector2(wall.rect.center)
                    push_dir = (tank_center - wall_center).normalize()
                    tank.position += push_dir * 3
                    
        # Tank vs Obstacles
        for tank in all_tanks:
            if not tank.alive:
                continue
            tank_rect = tank.get_rect()
            for obstacle in self.obstacles:
                if tank_rect.colliderect(obstacle.get_rect()):
                    tank_center = tank.position
                    obs_center = pygame.math.Vector2(obstacle.rect.center)
                    push_dir = (tank_center - obs_center).normalize()
                    tank.position += push_dir * 3
                    
        # Tank vs Tank
        for i, tank1 in enumerate(all_tanks):
            if not tank1.alive:
                continue
            for tank2 in all_tanks[i+1:]:
                if not tank2.alive:
                    continue
                if distance(tank1.position, tank2.position) < (tank1.size + tank2.size) // 2:
                    push_dir = (tank1.position - tank2.position).normalize()
                    tank1.position += push_dir * 2
                    tank2.position -= push_dir * 2
                    
        # Bullet vs Tanks/Walls/Obstacles
        for bullet in self.bullets[:]:
            if not bullet.alive:
                continue
                
            bullet_rect = bullet.get_rect()
            
            # Check walls
            for wall in self.walls:
                if bullet_rect.colliderect(wall.get_rect()):
                    bullet.alive = False
                    break
                    
            if not bullet.alive:
                continue
                
            # Check obstacles
            for obstacle in self.obstacles:
                if bullet_rect.colliderect(obstacle.get_rect()):
                    bullet.alive = False
                    break
                    
            if not bullet.alive:
                continue
                
            # Check tanks
            for tank in all_tanks:
                if not tank.alive:
                    continue
                # Don't hit yourself
                if bullet.owner == "player" and tank is self.player:
                    continue
                if bullet.owner == "enemy" and isinstance(tank, EnemyTank):
                    continue
                    
                if bullet_rect.colliderect(tank.get_rect()):
                    tank.take_damage(bullet.damage)
                    bullet.alive = False
                    
                    if not tank.alive:
                        if isinstance(tank, EnemyTank):
                            self.kills += 1
                    break
                    
        # Check finish line
        if not self.race_finished and self.player.alive:
            if self.player.get_rect().colliderect(self.finish_line.get_rect()):
                if self.kills >= len(self.enemies):
                    self.race_finished = True
                    self.victory = True
                    self.game_over = True
                    
    def update(self, dt: float):
        """Update game state"""
        if self.game_over:
            return
            
        # Update player
        keys = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()
        self.player.handle_input(keys, mouse_pos, self.camera_offset)
        self.player.update(dt)
        
        # Update enemies
        for enemy in self.enemies:
            bullet = enemy.update_ai(dt, self.player, [self.player] + self.enemies)
            if bullet:
                self.bullets.append(bullet)
            enemy.update(dt)
            
        # Update bullets
        for bullet in self.bullets:
            bullet.update(dt)
            
        # Remove dead bullets
        self.bullets = [b for b in self.bullets if b.alive]
        
        # Update camera
        self.update_camera()
        
        # Check collisions
        self.check_collisions()
        
        # Check game over (player death)
        if not self.player.alive:
            self.game_over = True
            self.victory = False
            
        # Check victory condition (all enemies dead AND reached finish)
        if self.kills >= len(self.enemies) and self.race_finished:
            self.game_over = True
            self.victory = True
            
    def draw(self):
        """Draw everything"""
        self.screen.fill(config.BG_COLOR)
        
        # Draw walls
        for wall in self.walls:
            wall.draw(self.screen, self.camera_offset)
            
        # Draw obstacles
        for obstacle in self.obstacles:
            obstacle.draw(self.screen, self.camera_offset)
            
        # Draw finish line
        self.finish_line.draw(self.screen, self.camera_offset)
        
        # Draw tanks
        for enemy in self.enemies:
            enemy.draw(self.screen, self.camera_offset)
        self.player.draw(self.screen, self.camera_offset)
        
        # Draw bullets
        for bullet in self.bullets:
            bullet.draw(self.screen, self.camera_offset)
            
        # Draw UI
        self.draw_ui()
        
        # Draw game over message
        if self.game_over:
            self.draw_game_over()
            
        pygame.display.flip()
        
    def draw_ui(self):
        """Draw user interface"""
        # Health bar
        hp_text = f"HP: {self.player.hp}/{self.player.max_hp}"
        hp_surface = self.font.render(hp_text, True, config.UI_COLOR)
        self.screen.blit(hp_surface, (10, 10))
        
        # Kill count
        kills_text = f"Enemies Destroyed: {self.kills}/{len(self.enemies)}"
        kills_surface = self.font.render(kills_text, True, config.UI_COLOR)
        self.screen.blit(kills_surface, (10, 50))
        
        # Reload indicator
        if self.player.reload_time > 0:
            reload_text = "RELOADING..."
            reload_surface = self.font.render(reload_text, True, (255, 200, 0))
            self.screen.blit(reload_surface, (10, 90))
        else:
            ready_text = "READY"
            ready_surface = self.font.render(ready_text, True, (0, 255, 0))
            self.screen.blit(ready_surface, (10, 90))
            
        # Controls hint
        controls = [
            "WASD/Arrows: Move",
            "Mouse: Aim",
            "LMB: Fire",
            "R: Restart"
        ]
        for i, text in enumerate(controls):
            ctrl_surface = self.font.render(text, True, (150, 150, 150))
            self.screen.blit(ctrl_surface, (config.SCREEN_WIDTH - 200, 10 + i * 35))
            
        # Minimap indicator (simple)
        minimap_x = config.SCREEN_WIDTH - 150
        minimap_y = config.SCREEN_HEIGHT - 150
        minimap_scale = 0.1
        
        pygame.draw.rect(self.screen, (50, 50, 50), 
                        (minimap_x, minimap_y, 140, 100))
        
        # Player dot
        player_minimap_x = minimap_x + self.player.position.x * minimap_scale
        player_minimap_y = minimap_y + self.player.position.y * minimap_scale
        pygame.draw.circle(self.screen, (0, 255, 0), 
                          (int(player_minimap_x), int(player_minimap_y)), 4)
                          
        # Enemy dots
        for enemy in self.enemies:
            if enemy.alive:
                enemy_minimap_x = minimap_x + enemy.position.x * minimap_scale
                enemy_minimap_y = minimap_y + enemy.position.y * minimap_scale
                pygame.draw.circle(self.screen, (255, 0, 0), 
                                  (int(enemy_minimap_x), int(enemy_minimap_y)), 4)
                                  
        # Finish line on minimap
        finish_minimap_x = minimap_x + self.finish_line.rect.x * minimap_scale
        finish_minimap_y = minimap_y + self.finish_line.rect.y * minimap_scale
        pygame.draw.rect(self.screen, (0, 255, 0),
                        (finish_minimap_x, finish_minimap_y, 
                         self.finish_line.rect.width * minimap_scale,
                         self.finish_line.rect.height * minimap_scale))
                         
    def draw_game_over(self):
        """Draw game over/victory screen"""
        overlay = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        if self.victory:
            text = "VICTORY!"
            color = (0, 255, 0)
        else:
            text = "GAME OVER"
            color = (255, 0, 0)
            
        text_surface = self.big_font.render(text, True, color)
        text_rect = text_surface.get_rect(center=(config.SCREEN_WIDTH // 2, 
                                                  config.SCREEN_HEIGHT // 2 - 50))
        self.screen.blit(text_surface, text_rect)
        
        restart_text = self.font.render("Press R to Restart", True, config.UI_COLOR)
        restart_rect = restart_text.get_rect(center=(config.SCREEN_WIDTH // 2, 
                                                      config.SCREEN_HEIGHT // 2 + 30))
        self.screen.blit(restart_text, restart_rect)
        
    def run(self):
        """Main game loop"""
        running = True
        
        while running:
            dt = self.clock.tick(config.FPS) / 1000.0
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r and self.game_over:
                        self.reset_game()
                        
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1 and self.player.can_shoot() and not self.game_over:
                        bullet = self.player.shoot()
                        if bullet:
                            self.bullets.append(bullet)
                            
            # Update
            self.update(dt)
            
            # Draw
            self.draw()
            
        pygame.quit()


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    game = Game()
    game.run()

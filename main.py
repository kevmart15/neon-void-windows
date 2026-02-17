"""
Neon Void - Windows Version
A stylish neon-themed arcade space shooter
Cross-platform (Windows, Mac, Linux)
"""

from ursina import *
import random

app = Ursina()

# Neon-themed constants
FORWARD_SPEED = 80
LATERAL_SPEED = 35
SHOOT_COOLDOWN = 0.12
NEON_PULSE_SPEED = 2

# Game state
class GameState:
    score = 0
    multiplier = 1
    combo = 0
    health = 100
    game_over = False
    shoot_timer = 0
    spawn_timer = 0
    time_elapsed = 0

game_state = GameState()

# Player with neon glow
player = Entity(
    model='cube',
    color=color.rgb(0, 200, 255),
    scale=(0.5, 0.3, 1),
    position=(0, 0, 0),
    collider='box'
)

# Add glow effect
player_glow = Entity(
    model='cube',
    color=color.rgb(0, 255, 255),
    scale=(0.7, 0.5, 1.3),
    position=(0, 0, 0),
    alpha=0.3,
    unlit=True
)

camera.parent = player
camera.position = (0, 3, -7)
camera.rotation_x = -15

# Lists
obstacles = []
enemies = []
lasers = []
particles = []

# Particle effect for neon trails
class NeonParticle(Entity):
    def __init__(self, pos, col):
        super().__init__(
            model='cube',
            color=col,
            position=pos,
            scale=0.3,
            unlit=True
        )
        self.lifetime = 0.5
        particles.append(self)

    def update(self):
        self.lifetime -= time.dt
        self.alpha = self.lifetime / 0.5
        self.scale *= 0.95

        if self.lifetime <= 0:
            destroy(self)
            if self in particles:
                particles.remove(self)

# Neon obstacle
class NeonObstacle(Entity):
    def __init__(self):
        neon_colors = [
            color.rgb(255, 0, 255),  # Magenta
            color.rgb(0, 255, 255),  # Cyan
            color.rgb(255, 255, 0),  # Yellow
            color.rgb(255, 100, 255) # Pink
        ]

        self.neon_color = random.choice(neon_colors)

        super().__init__(
            model='cube',
            color=self.neon_color,
            scale=random.uniform(1.2, 2.5),
            position=(
                random.uniform(-16, 16),
                random.uniform(-10, 10),
                150
            ),
            collider='box',
            unlit=True
        )

        self.pulse = random.uniform(0, 3.14)
        self.rotation_speed = Vec3(
            random.uniform(-80, 80),
            random.uniform(-80, 80),
            random.uniform(-80, 80)
        )
        obstacles.append(self)

    def update(self):
        self.z -= FORWARD_SPEED * time.dt
        self.rotation += self.rotation_speed * time.dt

        # Neon pulse effect
        self.pulse += NEON_PULSE_SPEED * time.dt
        self.alpha = 0.7 + 0.3 * math.sin(self.pulse)

        # Leave trail
        if random.random() < 0.3:
            NeonParticle(self.position, self.neon_color)

        if self.intersects(player).hit and not game_state.game_over:
            game_state.health -= 15
            game_state.combo = 0
            game_state.multiplier = 1
            update_ui()
            destroy(self)
            obstacles.remove(self)
            if game_state.health <= 0:
                end_game()

        if self.z < -30:
            destroy(self)
            if self in obstacles:
                obstacles.remove(self)

# Neon enemy
class NeonEnemy(Entity):
    def __init__(self, enemy_type=0):
        self.enemy_type = enemy_type

        if enemy_type == 0:
            col = color.rgb(255, 50, 100)
            scale = 1
            self.hp = 1
            self.points = 100
        else:
            col = color.rgb(200, 50, 200)
            scale = 1.5
            self.hp = 2
            self.points = 250

        super().__init__(
            model='cube',
            color=col,
            scale=scale,
            position=(
                random.uniform(-16, 16),
                random.uniform(-10, 10),
                150
            ),
            collider='box',
            unlit=True
        )

        self.pulse = random.uniform(0, 3.14)
        enemies.append(self)

    def update(self):
        self.z -= FORWARD_SPEED * time.dt
        self.rotation_y += 150 * time.dt

        # Pulse
        self.pulse += NEON_PULSE_SPEED * time.dt
        self.alpha = 0.8 + 0.2 * math.sin(self.pulse)

        # Trail
        if random.random() < 0.2:
            NeonParticle(self.position, self.color)

        if self.intersects(player).hit and not game_state.game_over:
            game_state.health -= 25
            game_state.combo = 0
            game_state.multiplier = 1
            destroy(self)
            enemies.remove(self)
            update_ui()
            if game_state.health <= 0:
                end_game()

        if self.z < -30:
            destroy(self)
            if self in enemies:
                enemies.remove(self)

    def take_damage(self):
        self.hp -= 1
        if self.hp <= 0:
            game_state.score += self.points * game_state.multiplier
            game_state.combo += 1

            # Increase multiplier every 5 combo
            if game_state.combo % 5 == 0:
                game_state.multiplier = min(8, game_state.multiplier + 1)

            update_ui()
            destroy(self)
            if self in enemies:
                enemies.remove(self)
            return True
        return False

# Neon laser
class NeonLaser(Entity):
    def __init__(self, pos):
        super().__init__(
            model='cube',
            color=color.rgb(0, 255, 150),
            scale=(0.15, 0.15, 1.2),
            position=pos,
            collider='box',
            unlit=True
        )
        lasers.append(self)

    def update(self):
        self.z += 250 * time.dt

        # Trail
        if random.random() < 0.5:
            NeonParticle(self.position, color.rgb(0, 255, 150))

        for enemy in enemies[:]:
            if self.intersects(enemy).hit:
                enemy.take_damage()
                destroy(self)
                if self in lasers:
                    lasers.remove(self)
                return

        for obstacle in obstacles[:]:
            if self.intersects(obstacle).hit:
                game_state.score += 20 * game_state.multiplier
                update_ui()
                destroy(obstacle)
                obstacles.remove(obstacle)
                destroy(self)
                if self in lasers:
                    lasers.remove(self)
                return

        if self.z > 200:
            destroy(self)
            if self in lasers:
                lasers.remove(self)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.rgb(0, 255, 255))
combo_text = Text(text='Combo: x1', position=(-0.85, 0.40), scale=2, color=color.rgb(255, 100, 255))
health_text = Text(text='Health: 100', position=(-0.85, 0.35), scale=2, color=color.rgb(0, 255, 100))
time_text = Text(text='Time: 0s', position=(0.65, 0.45), scale=2, color=color.rgb(255, 255, 100))
game_over_text = Text(text='', position=(0, 0), scale=3, origin=(0, 0), color=color.rgb(255, 0, 255), visible=False)

def update_ui():
    score_text.text = f'Score: {game_state.score}'
    combo_text.text = f'Combo: x{game_state.multiplier} ({game_state.combo})'
    health_text.text = f'Health: {max(0, game_state.health)}'
    time_text.text = f'Time: {int(game_state.time_elapsed)}s'

def end_game():
    game_state.game_over = True
    game_over_text.text = f'GAME OVER\\nFinal Score: {game_state.score}\\nTime: {int(game_state.time_elapsed)}s\\nPress R to Restart'
    game_over_text.visible = True

def restart_game():
    global game_state
    for obj in obstacles[:] + enemies[:] + lasers[:] + particles[:]:
        destroy(obj)
    obstacles.clear()
    enemies.clear()
    lasers.clear()
    particles.clear()
    game_state = GameState()
    player.position = (0, 0, 0)
    game_over_text.visible = False
    update_ui()

def update():
    if game_state.game_over:
        return

    game_state.time_elapsed += time.dt

    # Player movement
    move_x = (held_keys['d'] - held_keys['a']) * LATERAL_SPEED * time.dt
    move_y = (held_keys['w'] - held_keys['s']) * LATERAL_SPEED * time.dt
    player.x = clamp(player.x + move_x, -18, 18)
    player.y = clamp(player.y + move_y, -12, 12)

    # Glow follows player
    player_glow.position = player.position

    # Player trail
    if random.random() < 0.3:
        NeonParticle(player.position, color.rgb(0, 200, 255))

    # Shooting
    game_state.shoot_timer -= time.dt
    if held_keys['space'] and game_state.shoot_timer <= 0:
        NeonLaser(player.position + (0, 0, 2))
        game_state.shoot_timer = SHOOT_COOLDOWN

    # Spawn objects
    game_state.spawn_timer -= time.dt
    if game_state.spawn_timer <= 0:
        rand = random.random()
        if rand < 0.5:
            NeonObstacle()
        elif rand < 0.8:
            NeonEnemy(0)
        else:
            NeonEnemy(1)
        game_state.spawn_timer = random.uniform(0.3, 0.9)

def input(key):
    if key == 'r' and game_state.game_over:
        restart_game()
    elif key == 'escape':
        application.quit()

# Neon grid floor
for i in range(-10, 11):
    Entity(
        model='cube',
        color=color.rgb(50, 0, 100),
        scale=(0.1, 0.1, 500),
        position=(i * 3, -15, 100),
        unlit=True,
        alpha=0.3
    )

# Dark void sky
Sky(color=color.rgb(5, 0, 10))

# Neon stars
for _ in range(150):
    neon_star_colors = [color.rgb(255, 0, 255), color.rgb(0, 255, 255), color.rgb(255, 255, 0)]
    Entity(
        model='sphere',
        color=random.choice(neon_star_colors),
        scale=random.uniform(0.2, 0.5),
        position=(
            random.uniform(-200, 200),
            random.uniform(-200, 200),
            random.uniform(20, 200)
        ),
        unlit=True
    )

Text(
    text='WASD: Move | SPACE: Shoot | Build combos for multipliers!',
    position=(0, -0.45),
    origin=(0, 0),
    scale=1.4,
    color=color.rgb(255, 100, 255)
)

app.run()

"""
Enhanced Snake Game
-------------------
Controls : Arrow keys or WASD to move
           P to pause / resume
           R to restart after game over
           Q to quit

Features  : Neon visual redesign with glow effects
            Level progression (speed + obstacles increase)
            Three power-ups  – Speed Boost (cyan), Shield (gold), Double Points (magenta)
            Obstacle walls that appear from level 2 onward
            Particle burst when food is eaten
            Smooth score animations
            High-score persistence (saved to snake_score.txt)
            Clean OOP structure
"""

import turtle
import time
import random
import math
import os

# ──────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────
WIDTH, HEIGHT = 620, 660
PLAY_W, PLAY_H = 580, 560  # actual play-field inside the border
GRID = 20
HALF_W = PLAY_W // 2
HALF_H = PLAY_H // 2
SCORE_FILE = "snake_score.txt"

COLORS = {
    "bg": "#0a0a0f",
    "border": "#1a1a2e",
    "grid": "#0d0d1a",
    "head": "#00ff88",
    "head_glow": "#004422",
    "body": "#00cc66",
    "body_dark": "#007744",
    "food": "#ff3366",
    "food_glow": "#440011",
    "obstacle": "#445566",
    "obstacle_lit": "#6699bb",
    "text_main": "#e0e0ff",
    "text_dim": "#556677",
    "powerup_speed": "#00ffff",
    "powerup_shield": "#ffdd00",
    "powerup_double": "#ff44ff",
    "particle": "#ffffff",
    "hud_bg": "#111122",
    "level_flash": "#ffaa00",
}

POWERUP_DURATION = 8.0  # seconds each power-up lasts


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────
def load_high_score():
    try:
        with open(SCORE_FILE) as f:
            return int(f.read().strip())
    except Exception:
        return 0


def save_high_score(score):
    try:
        with open(SCORE_FILE, "w") as f:
            f.write(str(score))
    except Exception:
        pass


def grid_snap(val):
    """Snap a value to the nearest grid position."""
    return round(val / GRID) * GRID


def random_grid_pos():
    """Return a random (x, y) aligned to the grid inside the play field."""
    x = random.randint(-HALF_W // GRID + 1, HALF_W // GRID - 1) * GRID
    y = random.randint(-HALF_H // GRID + 1, HALF_H // GRID - 1) * GRID
    return x, y


# ──────────────────────────────────────────────
# PARTICLE
# ──────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        self.t = turtle.Turtle()
        self.t.speed(0)
        self.t.shape("circle")
        self.t.shapesize(0.3, 0.3)
        self.t.color(color)
        self.t.penup()
        self.t.goto(x, y)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 8)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = random.uniform(0.3, 0.8)
        self.born = time.time()

    def update(self):
        elapsed = time.time() - self.born
        if elapsed >= self.life:
            self.t.hideturtle()
            return False
        self.t.goto(self.t.xcor() + self.vx, self.t.ycor() + self.vy)
        self.vx *= 0.85
        self.vy *= 0.85
        return True

    def destroy(self):
        self.t.hideturtle()
        self.t.clear()


# ──────────────────────────────────────────────
# POWER-UP
# ──────────────────────────────────────────────
class PowerUp:
    KINDS = ["speed", "shield", "double"]
    KIND_COLOR = {
        "speed": COLORS["powerup_speed"],
        "shield": COLORS["powerup_shield"],
        "double": COLORS["powerup_double"],
    }
    KIND_SYMBOL = {
        "speed": "⚡",
        "shield": "🛡",
        "double": "✦",
    }

    def __init__(self, x, y):
        self.kind = random.choice(self.KINDS)
        self.x, self.y = x, y
        self.active = True
        self._pulse = 0

        self.t = turtle.Turtle()
        self.t.speed(0)
        self.t.shape("circle")
        self.t.shapesize(0.9, 0.9)
        self.t.color(self.KIND_COLOR[self.kind])
        self.t.penup()
        self.t.goto(x, y)

    def pulse(self):
        """Animate a pulsing size effect."""
        self._pulse = (self._pulse + 0.2) % (2 * math.pi)
        s = 0.7 + 0.25 * math.sin(self._pulse)
        self.t.shapesize(s, s)

    def destroy(self):
        self.active = False
        self.t.hideturtle()
        self.t.clear()


# ──────────────────────────────────────────────
# HUD
# ──────────────────────────────────────────────
class HUD:
    def __init__(self):
        self._score_display = 0
        self._score_target = 0

        self.pen = turtle.Turtle()
        self.pen.speed(0)
        self.pen.hideturtle()
        self.pen.penup()
        self.pen.color(COLORS["text_main"])

        self.alert_pen = turtle.Turtle()
        self.alert_pen.speed(0)
        self.alert_pen.hideturtle()
        self.alert_pen.penup()
        self.alert_pen.color(COLORS["level_flash"])

        self._alert_until = 0
        self._alert_text = ""

    def update_score(self, score, high_score, level, powerup_label, powerup_remaining):
        # Smoothly tick displayed score toward target
        if self._score_display < score:
            self._score_display = min(
                self._score_display + max(1, (score - self._score_display) // 4), score
            )

        self.pen.clear()
        # Top bar
        self.pen.goto(-PLAY_W // 2, PLAY_H // 2 + 12)
        self.pen.write(
            f"SCORE  {self._score_display:>6}     BEST  {high_score:>6}     LVL {level}",
            font=("Courier", 13, "bold"),
        )
        # Power-up indicator
        if powerup_label and powerup_remaining > 0:
            self.pen.goto(-PLAY_W // 2, PLAY_H // 2 + 30)
            self.pen.write(
                f"  {powerup_label}  {powerup_remaining:.1f}s",
                font=("Courier", 11, "normal"),
            )

    def flash_alert(self, text, duration=2.0):
        self._alert_text = text
        self._alert_until = time.time() + duration

    def draw_alert(self):
        self.alert_pen.clear()
        if time.time() < self._alert_until:
            self.alert_pen.goto(0, 0)
            self.alert_pen.write(
                self._alert_text, align="center", font=("Courier", 28, "bold")
            )

    def reset_score_display(self):
        self._score_display = 0

    def clear_all(self):
        self.pen.clear()
        self.alert_pen.clear()


# ──────────────────────────────────────────────
# RENDERER  (background, border, grid)
# ──────────────────────────────────────────────
class Renderer:
    def __init__(self):
        self.bg_pen = turtle.Turtle()
        self.bg_pen.speed(0)
        self.bg_pen.hideturtle()
        self.bg_pen.penup()
        self._draw_static()

    def _draw_rect(self, pen, x, y, w, h, fill):
        pen.goto(x, y)
        pen.fillcolor(fill)
        pen.begin_fill()
        pen.pendown()
        for _ in range(2):
            pen.forward(w)
            pen.left(90)
            pen.forward(h)
            pen.left(90)
        pen.end_fill()
        pen.penup()

    def _draw_static(self):
        t = self.bg_pen
        t.speed(0)

        # Background
        t.color(COLORS["bg"])
        t.goto(-WIDTH // 2, -HEIGHT // 2)
        t.fillcolor(COLORS["bg"])
        t.begin_fill()
        t.pendown()
        for _ in range(2):
            t.forward(WIDTH)
            t.left(90)
            t.forward(HEIGHT)
            t.left(90)
        t.end_fill()
        t.penup()

        # Grid lines (subtle)
        t.pencolor(COLORS["grid"])
        t.pensize(1)
        for gx in range(-HALF_W, HALF_W + 1, GRID):
            t.goto(gx, -HALF_H)
            t.pendown()
            t.goto(gx, HALF_H)
            t.penup()
        for gy in range(-HALF_H, HALF_H + 1, GRID):
            t.goto(-HALF_W, gy)
            t.pendown()
            t.goto(HALF_W, gy)
            t.penup()

        # Play-field border (double-line neon effect)
        for offset, col, sz in [(4, COLORS["head_glow"], 3), (2, COLORS["head"], 2)]:
            t.pencolor(col)
            t.pensize(sz)
            t.goto(-HALF_W - offset, -HALF_H - offset)
            t.pendown()
            for side in [PLAY_W + offset * 2, PLAY_H + offset * 2] * 2:
                t.forward(side)
                t.left(90)
            t.penup()


# ──────────────────────────────────────────────
# OBSTACLE
# ──────────────────────────────────────────────
class Obstacle:
    def __init__(self, positions):
        """positions: list of (x, y) grid cells."""
        self.cells = list(positions)
        self.turtles = []
        for x, y in self.cells:
            t = turtle.Turtle()
            t.speed(0)
            t.shape("square")
            t.shapesize(0.95, 0.95)
            t.penup()
            t.goto(x, y)
            # Two-tone neon brick look
            t.color(COLORS["obstacle_lit"], COLORS["obstacle"])
            t.stamp()
            t.hideturtle()
            self.turtles.append(t)

    def collides(self, x, y):
        return (x, y) in self.cells

    def destroy(self):
        for t in self.turtles:
            t.clearstamps()


# ──────────────────────────────────────────────
# SNAKE GAME
# ──────────────────────────────────────────────
class SnakeGame:
    BASE_DELAY = 0.12

    def __init__(self):
        self._setup_screen()
        self.renderer = Renderer()
        self.hud = HUD()
        self.high_score = load_high_score()
        self._build_turtles()
        self._reset_state()
        self._bind_keys()

    # ── Screen setup ──────────────────────────
    def _setup_screen(self):
        self.wn = turtle.Screen()
        self.wn.title("🐍  NEON SNAKE")
        self.wn.bgcolor(COLORS["bg"])
        self.wn.setup(width=WIDTH, height=HEIGHT)
        self.wn.tracer(0)

    # ── Turtle creation ───────────────────────
    def _build_turtles(self):
        self.head = turtle.Turtle()
        self.head.speed(0)
        self.head.shape("square")
        self.head.shapesize(0.95, 0.95)
        self.head.color(COLORS["head"])
        self.head.penup()

        self.food = turtle.Turtle()
        self.food.speed(0)
        self.food.shape("circle")
        self.food.shapesize(0.85, 0.85)
        self.food.color(COLORS["food"])
        self.food.penup()

        self.segments: list[turtle.Turtle] = []

    # ── State reset ───────────────────────────
    def _reset_state(self, keep_level=False):
        self.head.goto(0, 0)
        self.head.direction = "stop"

        for seg in self.segments:
            seg.hideturtle()
        self.segments.clear()

        self.score = 0
        self.delay = self.BASE_DELAY
        self.paused = False
        self.game_over_flag = False
        self.hud.reset_score_display()

        if not keep_level:
            self.level = 1
            self.level_threshold = 50  # score needed to advance

        self._place_food()

        # Obstacles
        self._clear_obstacles()
        if self.level >= 2:
            self._spawn_obstacles()

        # Power-up state
        self.powerup: PowerUp | None = None
        self.powerup_spawn_timer = time.time() + random.uniform(8, 15)
        self.active_powerup_kind = None
        self.active_powerup_until = 0.0

        # Particles
        self.particles: list[Particle] = []

        self._update_hud()

    def _clear_obstacles(self):
        for obs in getattr(self, "obstacles", []):
            obs.destroy()
        self.obstacles: list[Obstacle] = []

    # ── Obstacle generation ───────────────────
    def _spawn_obstacles(self):
        count = min(self.level - 1, 5)  # up to 5 obstacle clusters
        occupied = {(0, 0)}  # keep centre free

        for _ in range(count):
            for _attempt in range(50):
                cx, cy = random_grid_pos()
                if (cx, cy) in occupied:
                    continue
                # Random L / I / dot shape
                shape = random.choice(["dot", "h_bar", "v_bar", "L"])
                cells = [(cx, cy)]
                if shape == "h_bar":
                    cells = [(cx + i * GRID, cy) for i in range(-2, 3)]
                elif shape == "v_bar":
                    cells = [(cx, cy + i * GRID) for i in range(-2, 3)]
                elif shape == "L":
                    cells = [(cx + i * GRID, cy) for i in range(3)] + [
                        (cx, cy + i * GRID) for i in range(1, 3)
                    ]

                cells = [
                    (x, y)
                    for x, y in cells
                    if -HALF_W < x < HALF_W and -HALF_H < y < HALF_H
                ]
                if any(c in occupied for c in cells):
                    continue
                occupied.update(cells)
                self.obstacles.append(Obstacle(cells))
                break

    # ── Food placement ────────────────────────
    def _place_food(self):
        snake_cells = {(self.head.xcor(), self.head.ycor())} | {
            (s.xcor(), s.ycor()) for s in self.segments
        }
        obs_cells = {c for obs in getattr(self, "obstacles", []) for c in obs.cells}
        for _ in range(200):
            x, y = random_grid_pos()
            if (x, y) not in snake_cells and (x, y) not in obs_cells:
                self.food.goto(x, y)
                self.food.showturtle()
                return

    # ── Power-up placement ────────────────────
    def _spawn_powerup(self):
        if self.powerup:
            return
        snake_cells = {(self.head.xcor(), self.head.ycor())} | {
            (s.xcor(), s.ycor()) for s in self.segments
        }
        obs_cells = {c for obs in self.obstacles for c in obs.cells}
        food_cell = (self.food.xcor(), self.food.ycor())
        for _ in range(200):
            x, y = random_grid_pos()
            if (
                (x, y) not in snake_cells
                and (x, y) not in obs_cells
                and (x, y) != food_cell
            ):
                self.powerup = PowerUp(x, y)
                return

    def _collect_powerup(self):
        kind = self.powerup.kind
        self.powerup.destroy()
        self.powerup = None

        self.active_powerup_kind = kind
        self.active_powerup_until = time.time() + POWERUP_DURATION

        label_map = {
            "speed": "⚡ SPEED BOOST",
            "shield": "🛡 SHIELD",
            "double": "✦ DOUBLE POINTS",
        }
        self.hud.flash_alert(label_map[kind], 2.0)
        self._burst_particles(
            self.head.xcor(), self.head.ycor(), PowerUp.KIND_COLOR[kind], 20
        )

    def _powerup_active(self, kind):
        return (
            self.active_powerup_kind == kind and time.time() < self.active_powerup_until
        )

    # ── Key bindings ──────────────────────────
    def _bind_keys(self):
        wn = self.wn
        wn.listen()
        dirs = [
            ("Up", "up", "w"),
            ("Down", "down", "s"),
            ("Left", "left", "a"),
            ("Right", "right", "d"),
        ]
        for arrow, direction, letter in dirs:
            wn.onkeypress(lambda d=direction: self._set_direction(d), arrow)
            wn.onkeypress(lambda d=direction: self._set_direction(d), letter.upper())
        wn.onkeypress(self._toggle_pause, "p")
        wn.onkeypress(self._toggle_pause, "P")
        wn.onkeypress(self._restart, "r")
        wn.onkeypress(self._restart, "R")
        wn.onkeypress(self._quit, "q")
        wn.onkeypress(self._quit, "Q")

    def _set_direction(self, d):
        opposites = {"up": "down", "down": "up", "left": "right", "right": "left"}
        if self.game_over_flag or self.paused:
            return
        if self.head.direction == "stop" or d != opposites.get(self.head.direction):
            self.head.direction = d

    def _toggle_pause(self):
        if self.game_over_flag:
            return
        self.paused = not self.paused
        if self.paused:
            self.hud.flash_alert("⏸  PAUSED", 9999)
        else:
            self.hud.flash_alert("", 0)

    def _restart(self):
        if self.game_over_flag:
            self._reset_state()

    def _quit(self):
        save_high_score(self.high_score)
        self.wn.bye()

    # ── Movement ──────────────────────────────
    def _move_head(self):
        d = self.head.direction
        if d == "stop":
            return
        dx = {"right": GRID, "left": -GRID}.get(d, 0)
        dy = {"up": GRID, "down": -GRID}.get(d, 0)
        self.head.setx(self.head.xcor() + dx)
        self.head.sety(self.head.ycor() + dy)

    # ── Segments ──────────────────────────────
    def _grow(self):
        seg = turtle.Turtle()
        seg.speed(0)
        seg.shape("square")
        seg.shapesize(0.85, 0.85)
        # Gradient: newer segments brighter
        shade = max(0, 1 - len(self.segments) * 0.04)
        r = int(0x00 + shade * 0x00)
        g = int(0x77 + shade * 0x55)
        b = int(0x44 + shade * 0x22)
        seg.color(f"#{r:02x}{g:02x}{b:02x}")
        seg.penup()
        self.segments.append(seg)

    def _update_segments(self):
        for i in range(len(self.segments) - 1, 0, -1):
            self.segments[i].goto(
                self.segments[i - 1].xcor(), self.segments[i - 1].ycor()
            )
        if self.segments:
            self.segments[0].goto(self.head.xcor(), self.head.ycor())

    # ── Collisions ────────────────────────────
    def _wall_hit(self):
        return abs(self.head.xcor()) >= HALF_W or abs(self.head.ycor()) >= HALF_H

    def _self_hit(self):
        return any(seg.distance(self.head) < 15 for seg in self.segments[2:])

    def _obstacle_hit(self):
        hx, hy = self.head.xcor(), self.head.ycor()
        return any(obs.collides(hx, hy) for obs in self.obstacles)

    # ── Particles ─────────────────────────────
    def _burst_particles(self, x, y, color, n=12):
        for _ in range(n):
            self.particles.append(Particle(x, y, color))

    def _update_particles(self):
        self.particles = [p for p in self.particles if p.update()]

    # ── Level progression ─────────────────────
    def _check_level_up(self):
        if self.score >= self.level_threshold:
            self.level += 1
            self.level_threshold += 50 + self.level * 20
            self.delay = max(0.04, self.BASE_DELAY - (self.level - 1) * 0.008)
            self._clear_obstacles()
            if self.level >= 2:
                self._spawn_obstacles()
            self.hud.flash_alert(f"  LEVEL {self.level}  ", 2.5)

    # ── HUD update ────────────────────────────
    def _update_hud(self):
        remaining = 0.0
        label = None
        if self.active_powerup_kind and time.time() < self.active_powerup_until:
            remaining = self.active_powerup_until - time.time()
            label_map = {
                "speed": "⚡ SPEED",
                "shield": "🛡 SHIELD",
                "double": "✦ 2X PTS",
            }
            label = label_map[self.active_powerup_kind]
        self.hud.update_score(self.score, self.high_score, self.level, label, remaining)
        self.hud.draw_alert()

    # ── Death ─────────────────────────────────
    def _die(self):
        if self._powerup_active("shield"):
            # Shield absorbs one hit
            self.active_powerup_kind = None
            self.active_powerup_until = 0.0
            self.hud.flash_alert("🛡 SHIELD ABSORBED HIT!", 2.0)
            # Bounce head back to centre to avoid immediate re-collision
            self.head.goto(0, 0)
            self.head.direction = "stop"
            return

        self._burst_particles(self.head.xcor(), self.head.ycor(), COLORS["food"], 30)
        self.game_over_flag = True

        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)
            self.hud.flash_alert("  NEW BEST!  PRESS R  ", 9999)
        else:
            self.hud.flash_alert("  GAME OVER  PRESS R  ", 9999)

    # ── Main loop ─────────────────────────────
    def run(self):
        while True:
            self.wn.update()

            if self.paused or self.game_over_flag:
                self._update_particles()
                self._update_hud()
                time.sleep(0.03)
                continue

            # ── Segment update (before moving head)
            self._update_segments()
            self._move_head()

            # ── Power-up expiry
            if self.active_powerup_kind and time.time() >= self.active_powerup_until:
                self.active_powerup_kind = None

            # ── Wall / obstacle / self collision
            if self._wall_hit() or self._obstacle_hit() or self._self_hit():
                self._die()
                self._update_hud()
                time.sleep(0.03)
                continue

            # ── Eat food
            if self.head.distance(self.food) < 15:
                pts = 20 if self._powerup_active("double") else 10
                self.score += pts
                if self.score > self.high_score:
                    self.high_score = self.score
                self._grow()
                self._place_food()
                self._burst_particles(
                    self.head.xcor(), self.head.ycor(), COLORS["food"], 14
                )
                self._check_level_up()

            # ── Collect power-up
            if self.powerup and self.head.distance(self.powerup.t) < 15:
                self._collect_powerup()

            # ── Spawn power-ups periodically
            if time.time() >= self.powerup_spawn_timer and not self.powerup:
                self._spawn_powerup()
                self.powerup_spawn_timer = time.time() + random.uniform(10, 20)

            # ── Animate power-up pulse
            if self.powerup:
                self.powerup.pulse()

            # ── Particles
            self._update_particles()

            # ── HUD
            self._update_hud()

            # ── Frame delay (speed boost halves it)
            fd = self.delay * 0.5 if self._powerup_active("speed") else self.delay
            time.sleep(fd)

        self.wn.mainloop()


# ──────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────
if __name__ == "__main__":
    game = SnakeGame()
    game.run()

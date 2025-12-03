import pygame
import random
import math
import json
import os
import array # Added for sound generation

# --- KONFIGURASI AWAL ---
pygame.mixer.pre_init(44100, -16, 1, 512) # Pre-init mixer for lower latency
pygame.init()

# Ukuran Layar
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Neon Geometry Survival - Armory Update")
clock = pygame.time.Clock()

# Warna Neon
BLACK = (10, 10, 15)
WHITE = (255, 255, 255)
NEON_CYAN = (0, 255, 255)
NEON_RED = (255, 50, 80)
NEON_GREEN = (50, 255, 80)
NEON_PURPLE = (200, 50, 255)
NEON_YELLOW = (255, 255, 0)
NEON_ORANGE = (255, 165, 0)
NEON_PINK = (255, 0, 150)
NEON_BLUE = (50, 100, 255) # Shield Color
BOSS_COLOR = (255, 20, 20)
GRAY = (80, 80, 80)

# --- SOUND SYSTEM ---
class SoundGen:
    def __init__(self):
        self.sounds = {}
        try:
            self.generate_sounds()
        except Exception as e:
            print(f"Sound generation failed: {e}")

    def generate_sounds(self):
        # Helper to create sound from waveform data
        def make_sound(wave_type, frequency, duration, volume=0.5):
            sample_rate = 44100
            n_samples = int(sample_rate * duration)
            buf = array.array('h', [0] * n_samples)
            
            for i in range(n_samples):
                t = float(i) / sample_rate
                val = 0
                
                if wave_type == 'square':
                    val = 1.0 if int(t * frequency * 2) % 2 == 0 else -1.0
                elif wave_type == 'saw':
                    val = 2.0 * (t * frequency - math.floor(t * frequency + 0.5))
                elif wave_type == 'noise':
                    val = random.uniform(-1, 1)
                elif wave_type == 'slide':
                    # Sliding pitch for reload
                    freq = frequency + (i / n_samples) * frequency 
                    val = 1.0 if int(t * freq * 2) % 2 == 0 else -1.0
                elif wave_type == 'whoosh': # Dash sound
                    val = random.uniform(-1, 1)
                    if i < n_samples * 0.2:
                        envelope = i / (n_samples * 0.2)
                    else:
                        envelope = 1.0 - ((i - n_samples * 0.2) / (n_samples * 0.8))
                    buf[i] = int(val * 32767 * volume * envelope)
                    continue

                envelope = 1.0 - (i / n_samples)
                buf[i] = int(val * 32767 * volume * envelope)
                
            return pygame.mixer.Sound(buffer=buf)

        self.sounds['shoot'] = make_sound('square', 440, 0.1, 0.15)
        self.sounds['hit'] = make_sound('noise', 100, 0.2, 0.2)
        self.sounds['reload'] = make_sound('slide', 300, 0.5, 0.15)
        self.sounds['click'] = make_sound('square', 880, 0.05, 0.1)
        self.sounds['buy'] = make_sound('square', 1200, 0.1, 0.2)
        self.sounds['dash'] = make_sound('whoosh', 0, 0.3, 0.25)
        self.sounds['trap'] = make_sound('saw', 100, 0.5, 0.3) # Trap sound

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()

# Initialize Sound Manager globally
sound_manager = SoundGen()

# --- SAVE SYSTEM ---
SAVE_FILE = "neon_save_v2.json"

DEFAULT_DATA = {
    "high_score": 0, 
    "money": 0,
    "tutorial_seen": False,
    "hp_level": 0,
    "armor_level": 0,
    "weapon_upgrades": {
        "SNIPER": {"dmg": 0, "ammo": 0, "reload": 0},
        "SHOTGUN": {"dmg": 0, "ammo": 0, "reload": 0},
        "MACHINE GUN": {"dmg": 0, "ammo": 0, "reload": 0},
        "LASER": {"dmg": 0, "ammo": 0, "reload": 0},
        "BOMB": {"dmg": 0, "ammo": 0, "reload": 0},
    }
}

def load_data():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                data = json.load(f)
                for key, val in DEFAULT_DATA.items():
                    if key not in data:
                        data[key] = val
                if "weapon_upgrades" not in data:
                    data["weapon_upgrades"] = DEFAULT_DATA["weapon_upgrades"].copy()
                if "NORMAL" in data["weapon_upgrades"]:
                    data["weapon_upgrades"]["SNIPER"] = data["weapon_upgrades"].pop("NORMAL")
                return data
        except:
            return DEFAULT_DATA.copy()
    else:
        return DEFAULT_DATA.copy()

def save_data(data):
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f)

# --- FUNGSI BANTUAN ---

def draw_neon_rect(surface, color, rect, width=2, glow_radius=10):
    glow_surf = pygame.Surface((rect.width + glow_radius*2, rect.height + glow_radius*2), pygame.SRCALPHA)
    pygame.draw.rect(glow_surf, (*color, 50), (glow_radius, glow_radius, rect.width, rect.height), border_radius=5)
    pygame.draw.rect(glow_surf, (*color, 100), (glow_radius-2, glow_radius-2, rect.width+4, rect.height+4), width+2, border_radius=5)
    surface.blit(glow_surf, (rect.x - glow_radius, rect.y - glow_radius))
    pygame.draw.rect(surface, color, rect, width, border_radius=5)

def draw_neon_circle(surface, color, center, radius, width=0):
    pygame.draw.circle(surface, (*color, 50), center, radius + 5)
    pygame.draw.circle(surface, (*color, 100), center, radius + 2)
    pygame.draw.circle(surface, color, center, radius, width)

def draw_text_centered(surf, text, font, color, center_x, center_y):
    render = font.render(text, True, color)
    rect = render.get_rect(center=(center_x, center_y))
    surf.blit(render, rect)

# --- UI ELEMENTS ---

class Button:
    def __init__(self, x, y, w, h, text, color, action_code):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.action_code = action_code
        self.hovered = False
        self.font = pygame.font.SysFont("Verdana", 16, bold=True)
        self.active = True 

    def draw(self, surf):
        draw_color = self.color if self.active else GRAY
        if self.active and self.hovered: 
            draw_color = WHITE
            
        glow = 15 if (self.hovered and self.active) else 5
        draw_neon_rect(surf, draw_color, self.rect, width=3, glow_radius=glow)
        
        text_surf = self.font.render(self.text, True, draw_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surf.blit(text_surf, text_rect)

    def check_hover(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

# --- KELAS-KELAS GAME ---

class Particle:
    def __init__(self, x, y, color, size=None, speed_factor=1.0):
        self.x = x
        self.y = y
        self.color = color
        angle = random.uniform(0, 6.28)
        speed = random.uniform(2, 6) * speed_factor
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = random.randint(20, 40)
        self.size = size if size else random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.size = max(0, self.size - 0.1)

    def draw(self, surf, offset_x, offset_y):
        if self.life > 0:
            pos = (int(self.x + offset_x), int(self.y + offset_y))
            pygame.draw.circle(surf, self.color, pos, int(self.size))

class Bullet:
    def __init__(self, x, y, angle, speed, damage, color, size, life, weapon_type, is_enemy=False, radius=0):
        self.x = x
        self.y = y
        self.speed = speed
        self.damage = damage
        self.color = color
        self.size = size
        self.vx = math.cos(angle) * self.speed
        self.vy = math.sin(angle) * self.speed
        self.life = life
        self.weapon_type = weapon_type
        self.is_enemy = is_enemy
        self.radius = radius 
        
        self.penetrate = False
        self.explode = False
        
        if weapon_type == "LASER":
            self.penetrate = True
            self.vx *= 3 
            self.vy *= 3
            self.rect = pygame.Rect(x, y, size*10, size*2)
        elif weapon_type == "BOMB":
            self.explode = True
            self.rect = pygame.Rect(x, y, size*2, size*2)
        else:
            self.rect = pygame.Rect(x, y, size*2, size*2)
        
        self.hit_list = []
        self.angle = angle 

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rect.center = (self.x, self.y)
        self.life -= 1

    def draw(self, surf, offset_x, offset_y):
        start_pos = (self.x + offset_x, self.y + offset_y)
        
        if self.weapon_type == "LASER":
            beam_length = 80
            end_x = start_pos[0] + math.cos(self.angle) * beam_length
            end_y = start_pos[1] + math.sin(self.angle) * beam_length
            end_pos = (end_x, end_y)
            pygame.draw.line(surf, (*self.color, 100), start_pos, end_pos, self.size + 4)
            pygame.draw.line(surf, WHITE, start_pos, end_pos, self.size)
        elif self.weapon_type == "BOMB":
            pulse = (math.sin(pygame.time.get_ticks() * 0.02) + 1) * 2
            draw_neon_circle(surf, self.color, start_pos, self.size + pulse)
        else:
            draw_neon_circle(surf, self.color, start_pos, self.size)

class Trap:
    def __init__(self, x, y, size):
        self.rect = pygame.Rect(x, y, size, size)
        self.color = NEON_RED
        self.active = False
        self.timer = 0
        self.activation_time = 120 # 2 seconds warning
        self.damage = 20

    def update(self):
        self.timer += 1
        if self.timer > self.activation_time:
            self.active = True
            # Flicker when active
            if (self.timer // 10) % 2 == 0:
                self.color = NEON_ORANGE
            else:
                self.color = NEON_RED
        else:
            # Warning phase (Pulse)
            alpha = int(100 + math.sin(self.timer * 0.2) * 100)
            self.color = (*NEON_RED[:3], alpha) # NOTE: Logic di draw handle alpha

    def draw(self, surf, offset_x, offset_y):
        r = pygame.Rect(self.rect.x + offset_x, self.rect.y + offset_y, self.rect.width, self.rect.height)
        
        if self.active:
            # Full solid red
            pygame.draw.rect(surf, self.color, r)
            pygame.draw.rect(surf, WHITE, r, 2)
        else:
            # Transparent warning
            # Because Pygame draw.rect doesn't support alpha directly on main surf easily without blit
            s = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
            alpha = int(100 + math.sin(self.timer * 0.1) * 50)
            s.fill((*NEON_RED, alpha))
            surf.blit(s, (r.x, r.y))
            pygame.draw.rect(surf, (*NEON_RED, 100), r, 1)

class Player(pygame.sprite.Sprite):
    def __init__(self, stats):
        super().__init__()
        self.original_image = pygame.Surface((50, 40), pygame.SRCALPHA)
        pts = [(5, 5), (35, 20), (5, 35)] 
        pygame.draw.polygon(self.original_image, NEON_CYAN, pts, 2)
        pygame.draw.polygon(self.original_image, (*NEON_CYAN, 50), pts, 0)
        pygame.draw.rect(self.original_image, NEON_CYAN, (30, 18, 15, 4))
        pygame.draw.rect(self.original_image, WHITE, (42, 16, 4, 8))
        pygame.draw.circle(self.original_image, (*NEON_CYAN, 150), (5, 20), 4)

        self.image = self.original_image
        self.rect = self.image.get_rect(center=(WIDTH//2, HEIGHT//2))
        self.pos = pygame.math.Vector2(WIDTH//2, HEIGHT//2)
        self.velocity = pygame.math.Vector2(0, 0)
        self.friction = 0.9
        self.speed = 0.8
        self.angle = 0
        self.shoot_cooldown = 0
        self.alive = True
        
        self.dash_active_time = 0 
        self.dash_cooldown_timer = 0 
        
        self.max_hp = 100 + (stats['hp_level'] * 20)
        self.hp = self.max_hp
        self.armor_mult = max(0.5, 1.0 - (stats['armor_level'] * 0.05))
        
        self.invulnerable_timer = 0
        self.current_weapon_index = 0
        self.weapons = []
        
        w_upgrades = stats['weapon_upgrades']
        
        # SNIPER
        lvl_dmg = w_upgrades["SNIPER"]['dmg']
        lvl_speed = w_upgrades["SNIPER"]['ammo'] 
        lvl_reload = w_upgrades["SNIPER"]['reload']
        speed = 20 + (lvl_speed * 5) 
        dmg = int(25 * (1 + lvl_dmg * 0.1) + (lvl_speed * 5)) 
        reload = int(60 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        self.weapons.append({"name": "SNIPER", "type": "SNIPER", "cooldown": 30, "speed": speed, "damage": dmg, "color": NEON_CYAN, "count": 1, "spread": 0, "size": 5, "life": 80, "max_ammo": 20, "current_ammo": 20, "reload_time": reload, "radius": 0})

        # SHOTGUN
        lvl_dmg = w_upgrades["SHOTGUN"]['dmg']
        lvl_count = w_upgrades["SHOTGUN"]['ammo']
        lvl_reload = w_upgrades["SHOTGUN"]['reload']
        count = 5 + lvl_count
        dmg = int(8 * (1 + lvl_dmg * 0.1))
        reload = int(120 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        self.weapons.append({"name": "SHOTGUN", "type": "SHOTGUN", "cooldown": 50, "speed": 10, "damage": dmg, "color": NEON_RED, "count": count, "spread": 30 + (lvl_count * 2), "size": 3, "life": 35, "max_ammo": 15, "current_ammo": 15, "reload_time": reload, "radius": 0})

        # MACHINE GUN
        lvl_dmg = w_upgrades["MACHINE GUN"]['dmg']
        lvl_speed = w_upgrades["MACHINE GUN"]['ammo']
        lvl_reload = w_upgrades["MACHINE GUN"]['reload']
        cooldown = max(2, 5 - lvl_speed) 
        dmg = int(4 * (1 + lvl_dmg * 0.1))
        reload = int(150 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        self.weapons.append({"name": "MACHINE GUN", "type": "MACHINE GUN", "cooldown": cooldown, "speed": 16, "damage": dmg, "color": NEON_GREEN, "count": 1, "spread": 8, "size": 2, "life": 50, "max_ammo": 60, "current_ammo": 60, "reload_time": reload, "radius": 0})

        # LASER
        lvl_dmg = w_upgrades["LASER"]['dmg']
        lvl_thick = w_upgrades["LASER"]['ammo']
        lvl_reload = w_upgrades["LASER"]['reload']
        size = 4 + (lvl_thick * 2)
        dmg = int(8 * (1 + lvl_dmg * 0.1))
        reload = int(180 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        self.weapons.append({"name": "LASER", "type": "LASER", "cooldown": 60, "speed": 40, "damage": dmg, "color": NEON_PINK, "count": 1, "spread": 0, "size": size, "life": 20, "max_ammo": 10, "current_ammo": 10, "reload_time": reload, "radius": 0})

        # BOMB
        lvl_dmg = w_upgrades["BOMB"]['dmg']
        lvl_area = w_upgrades["BOMB"]['ammo']
        lvl_reload = w_upgrades["BOMB"]['reload']
        radius = 100 + (lvl_area * 25)
        dmg = int(50 * (1 + lvl_dmg * 0.1))
        reload = int(200 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        self.weapons.append({"name": "BOMB", "type": "BOMB", "cooldown": 60, "speed": 8, "damage": dmg, "color": NEON_ORANGE, "count": 1, "spread": 0, "size": 8, "life": 100, "max_ammo": 5, "current_ammo": 5, "reload_time": reload, "radius": radius})
        
        self.is_reloading = False
        self.reload_timer = 0

    def get_input(self, rotation_angle=0):
        keys = pygame.key.get_pressed()
        accel = pygame.math.Vector2(0, 0)
        
        # Standard input
        input_vec = pygame.math.Vector2(0, 0)
        if keys[pygame.K_w] or keys[pygame.K_UP]: input_vec.y = -1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: input_vec.y = 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: input_vec.x = -1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: input_vec.x = 1
        
        # Rotate input vector based on screen rotation so controls feel "screen relative"
        if input_vec.length() > 0:
            # Negative angle because we rotate context one way, inputs need to match visual
            input_vec = input_vec.rotate(-rotation_angle) 
            accel = input_vec.normalize() * self.speed

        if keys[pygame.K_SPACE] and self.dash_cooldown_timer == 0:
            self.dash_active_time = 60 
            self.dash_cooldown_timer = 180 
            sound_manager.play('dash')

        if accel.length() > 0:
            speed_mult = 1.0
            if self.dash_active_time > 0:
                speed_mult = 2.5 
            accel = accel * speed_mult
        
        self.velocity += accel

    def switch_weapon(self):
        self.is_reloading = False
        self.reload_timer = 0
        self.current_weapon_index = (self.current_weapon_index + 1) % len(self.weapons)
        return self.weapons[self.current_weapon_index]['color']

    def update(self, bullets_list, particles_list, mouse_pos_game, rotation_angle):
        if not self.alive: return
        
        if self.dash_active_time > 0:
            self.dash_active_time -= 1
            if self.dash_active_time % 4 == 0:
                particles_list.append(Particle(self.pos.x, self.pos.y, NEON_CYAN, size=3))
        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer -= 1

        self.get_input(rotation_angle)
        if self.invulnerable_timer > 0: self.invulnerable_timer -= 1

        if self.is_reloading:
            self.reload_timer -= 1
            if self.reload_timer <= 0:
                self.is_reloading = False
                sound_manager.play('click') 
                w = self.weapons[self.current_weapon_index]
                w['current_ammo'] = w['max_ammo']

        self.pos += self.velocity
        self.velocity *= self.friction
        self.pos.x = max(20, min(WIDTH-20, self.pos.x))
        self.pos.y = max(20, min(HEIGHT-20, self.pos.y))
        self.rect.center = self.pos

        # Aim towards game-space mouse position
        dx, dy = mouse_pos_game[0] - self.rect.centerx, mouse_pos_game[1] - self.rect.centery
        self.angle = math.degrees(math.atan2(-dy, dx))
        
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect(center=self.rect.center)

        w = self.weapons[self.current_weapon_index]
        can_shoot = self.shoot_cooldown == 0 and not self.is_reloading
        
        if can_shoot and w['current_ammo'] <= 0:
            self.is_reloading = True
            self.reload_timer = w['reload_time']
            sound_manager.play('reload') 
            can_shoot = False

        if pygame.mouse.get_pressed()[0] and can_shoot:
            w['current_ammo'] -= 1
            sound_manager.play('shoot') 
            base_angle = self.angle
            start_angle_offset = -w['spread'] / 2
            for i in range(w['count']):
                angle_step = 0 if w['count'] == 1 else w['spread'] / (w['count'] - 1)
                current_offset = start_angle_offset + (angle_step * i)
                jitter = random.uniform(-2, 2) if w['spread'] > 0 else 0
                final_angle = base_angle + current_offset + jitter
                
                bx = self.pos.x + math.cos(math.radians(base_angle)) * 30
                by = self.pos.y - math.sin(math.radians(base_angle)) * 30
                bullets_list.append(Bullet(bx, by, math.radians(-final_angle), 
                                           w['speed'], w['damage'], w['color'], 
                                           w['size'], w['life'], w['type'], radius=w['radius']))

            self.shoot_cooldown = w['cooldown']
            recoil_force = 4 if w['type'] == "BOMB" else (2 if w['type'] != "MACHINE GUN" else 0.5)
            self.velocity -= pygame.math.Vector2(math.cos(math.radians(base_angle)), -math.sin(math.radians(base_angle))) * recoil_force
        
        if self.shoot_cooldown > 0: self.shoot_cooldown -= 1

    def draw(self, surf, offset_x, offset_y):
        if self.alive:
            if self.invulnerable_timer > 0 and (self.invulnerable_timer // 5) % 2 == 0: return 
            surf.blit(self.image, (self.rect.x + offset_x, self.rect.y + offset_y))
            
            if self.dash_cooldown_timer > 0 and self.dash_active_time == 0:
                max_cd = 120 
                current_cd = self.dash_cooldown_timer
                width = 30
                height = 3
                pct = 1 - (current_cd / 120)
                if pct < 0: pct = 0
                bar_x = self.rect.centerx - width//2 + offset_x
                bar_y = self.rect.bottom + 5 + offset_y
                pygame.draw.rect(surf, GRAY, (bar_x, bar_y, width, height))
                pygame.draw.rect(surf, NEON_CYAN, (bar_x, bar_y, width * pct, height))

            if self.is_reloading:
                w = self.weapons[self.current_weapon_index]
                pct = 1 - (self.reload_timer / w['reload_time'])
                pygame.draw.rect(surf, (100, 100, 100), (self.rect.centerx - 20 + offset_x, self.rect.y - 10 + offset_y, 40, 4))
                pygame.draw.rect(surf, NEON_YELLOW, (self.rect.centerx - 20 + offset_x, self.rect.y - 10 + offset_y, 40 * pct, 4))

class Enemy:
    def __init__(self, target, is_boss=False, is_shooter=False, level=1):
        self.target = target
        self.is_boss = is_boss
        self.is_shooter = is_shooter
        
        side = random.choice(['top', 'bottom', 'left', 'right'])
        if side == 'top': self.pos = pygame.math.Vector2(random.randint(0, WIDTH), -100)
        elif side == 'bottom': self.pos = pygame.math.Vector2(random.randint(0, WIDTH), HEIGHT + 100)
        elif side == 'left': self.pos = pygame.math.Vector2(-100, random.randint(0, HEIGHT))
        elif side == 'right': self.pos = pygame.math.Vector2(WIDTH + 100, random.randint(0, HEIGHT))
        
        self.shoot_timer = 0
        self.shield_active = False
        self.shield_timer = 0
        self.is_boss_3 = False
        
        if is_boss:
            self.color = BOSS_COLOR
            self.hp = 800 + (level * 200) 
            self.max_hp = self.hp
            self.size = 80
            self.damage = 40
            self.speed = 1.0 
            if level >= 2: self.is_shooter = True
            if level >= 3: 
                self.is_boss_3 = True # 3rd boss
                self.shield_timer = 0
        else:
            self.speed = random.uniform(2, 3.5)
            if self.is_shooter:
                self.color = NEON_YELLOW
                self.hp = 12
                self.max_hp = 12
                self.size = 28
                self.damage = 15
                self.speed = 2.0 
            else:
                rnd = random.random()
                if rnd > 0.8: # Elite
                    self.color = NEON_PURPLE
                    self.hp = 30 
                    self.max_hp = 30
                    self.size = 35
                    self.damage = 25 
                elif rnd > 0.4: # Medium
                    self.color = NEON_ORANGE
                    self.hp = 15
                    self.max_hp = 15
                    self.size = 30
                    self.damage = 15
                else: # Basic
                    self.color = NEON_RED
                    self.hp = 10
                    self.max_hp = 10
                    self.size = 25
                    self.damage = 10
            
        self.rect = pygame.Rect(0, 0, self.size, self.size)
        self.rect.center = self.pos

    def update(self, enemy_bullets):
        # Boss 3 Shield Logic (2 sec active, 3 sec cooldown = 5 sec cycle)
        if self.is_boss_3:
            self.shield_timer += 1
            if self.shield_timer > 300: # 5 seconds
                self.shield_timer = 0
            
            # Active for first 120 frames (2 seconds)
            self.shield_active = self.shield_timer < 120

        if self.target.alive:
            direction = self.target.pos - self.pos
            dist = direction.length()
            if dist > 0: direction = direction.normalize()
            
            if self.is_shooter and not self.is_boss:
                if dist < 200: self.pos -= direction * self.speed
                elif dist > 300: self.pos += direction * self.speed
            else:
                self.pos += direction * self.speed
            
            if self.is_shooter:
                self.shoot_timer += 1
                fire_rate = 120 if not self.is_boss else 90 
                if self.shoot_timer >= fire_rate:
                    self.shoot_timer = 0
                    angle = math.atan2(self.target.pos.y - self.pos.y, self.target.pos.x - self.pos.x)
                    b_size = 6 if self.is_boss else 4
                    b_dmg = 20 if self.is_boss else 10
                    b_speed = 6 if self.is_boss else 5
                    b_col = NEON_RED if self.is_boss else NEON_YELLOW
                    enemy_bullets.append(Bullet(self.pos.x, self.pos.y, angle, b_speed, b_dmg, b_col, b_size, 100, "ENEMY", is_enemy=True))

        self.rect.center = self.pos

    def draw(self, surf, offset_x, offset_y):
        r = pygame.Rect(self.rect.x + offset_x, self.rect.y + offset_y, self.rect.width, self.rect.height)
        if self.is_boss:
            draw_neon_rect(surf, self.color, r, width=4, glow_radius=20)
            
            # Shield Visual
            if self.shield_active:
                pygame.draw.circle(surf, NEON_BLUE, r.center, self.size // 2 + 10, 3)
                
            hp_pct = self.hp / self.max_hp
            pygame.draw.rect(surf, (50, 0, 0), (r.x, r.y - 15, r.width, 8))
            pygame.draw.rect(surf, NEON_RED, (r.x, r.y - 15, r.width * hp_pct, 8))
        else:
            if self.is_shooter:
                pts = [
                    (self.rect.centerx + offset_x, self.rect.top + offset_y),
                    (self.rect.left + offset_x, self.rect.bottom + offset_y),
                    (self.rect.right + offset_x, self.rect.bottom + offset_y)
                ]
                pygame.draw.polygon(surf, self.color, pts)
                pygame.draw.polygon(surf, (*self.color, 100), pts, 2)
            else:
                draw_neon_rect(surf, self.color, r)

# --- GAME MANAGER ---

class GameManager:
    def __init__(self):
        self.state = "MENU"
        self.save_data = load_data()
        self.money = self.save_data["money"]
        self.high_score = self.save_data["high_score"]
        self.current_music = None 
        self.offset_x = 0
        self.offset_y = 0
        
        self.title_font = pygame.font.SysFont("Verdana", 60, bold=True)
        self.menu_font = pygame.font.SysFont("Verdana", 30, bold=True)
        self.ui_font = pygame.font.SysFont("Verdana", 18, bold=True)
        self.menu_particles = []
        
        # Create Game Surface for Rotation
        self.game_surface = pygame.Surface((WIDTH, HEIGHT))
        self.screen_angle = 0
        self.target_angle = 0
        
        # UI Buttons
        btn_w, btn_h = 200, 50
        cx = WIDTH // 2 - btn_w // 2
        self.menu_buttons = [
            Button(cx, 250, btn_w, btn_h, "PLAY", NEON_CYAN, "PLAY"),
            Button(cx, 320, btn_w, btn_h, "UPGRADE", NEON_ORANGE, "SHOP"), 
            Button(cx, 390, btn_w, btn_h, "QUIT", NEON_RED, "QUIT"),
            Button(WIDTH - 50, 50, 40, 40, "?", NEON_YELLOW, "TUTORIAL_BTN")
        ]
        
        self.shop_weapon_idx = 0
        self.weapon_names = ["SNIPER", "SHOTGUN", "MACHINE GUN", "LASER", "BOMB"]
        self.shop_buttons = []
        self.setup_shop_buttons()

        self.game_over_buttons = [Button(cx, 400, btn_w, btn_h, "MENU", NEON_CYAN, "MENU")]
        
        self.tutorial_buttons = [
            Button(cx, 500, 200, 50, "START GAME", NEON_CYAN, "START_TUT"),
            Button(cx, 500, 200, 50, "BACK", NEON_RED, "BACK_TUT")
        ]
        self.tutorial_from_menu = False
        self.play_music('main_menu.mp3')

    def play_music(self, track_name):
        if self.current_music == track_name: return
        self.current_music = track_name
        try:
            if os.path.exists(track_name):
                pygame.mixer.music.load(track_name)
                pygame.mixer.music.play(-1)
        except Exception: pass

    def setup_shop_buttons(self):
        self.shop_buttons = []
        self.shop_buttons.append(Button(WIDTH//2 - 200, 150, 40, 40, "<", NEON_CYAN, "PREV_W"))
        self.shop_buttons.append(Button(WIDTH//2 + 160, 150, 40, 40, ">", NEON_CYAN, "NEXT_W"))
        bx = WIDTH // 2 + 50
        start_y = 230
        btn_w, btn_h = 140, 40
        self.shop_buttons.append(Button(bx, start_y, btn_w, btn_h, "BUY", NEON_RED, "UPG_DMG"))
        self.shop_buttons.append(Button(bx, start_y + 60, btn_w, btn_h, "BUY", NEON_YELLOW, "UPG_AMMO"))
        self.shop_buttons.append(Button(bx, start_y + 120, btn_w, btn_h, "BUY", NEON_PURPLE, "UPG_RELOAD"))
        self.shop_buttons.append(Button(200, 450, 100, 40, "BUY", NEON_GREEN, "UPG_HP"))
        self.shop_buttons.append(Button(500, 450, 100, 40, "BUY", NEON_ORANGE, "UPG_ARMOR"))
        self.shop_buttons.append(Button(WIDTH//2 - 100, 530, 200, 40, "BACK", NEON_RED, "BACK"))

    def save(self):
        self.save_data["money"] = self.money
        self.save_data["high_score"] = self.high_score
        save_data(self.save_data)

    def get_cost(self, level):
        return int(100 * (1.5 ** level))

    def reset_game(self):
        self.player = Player(self.save_data)
        self.bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.particles = []
        self.traps = [] # Bomb tiles
        self.score = 0
        self.start_ticks = pygame.time.get_ticks()
        self.last_minute_check = 0
        self.boss_killed_count = 0
        self.shake_duration = 0
        self.shake_magnitude = 0
        self.spawn_timer = 0
        self.screen_angle = 0
        self.target_angle = 0
        self.offset_x = 0
        self.offset_y = 0
        self.play_music('music_game.mp3')

    # Convert screen mouse pos to game surface pos based on rotation
    def transform_mouse(self, pos):
        # Translate to center
        cx, cy = WIDTH // 2, HEIGHT // 2
        tx, ty = pos[0] - cx, pos[1] - cy
        
        # Rotate inverse of screen angle
        rad = math.radians(-self.screen_angle)
        rx = tx * math.cos(rad) - ty * math.sin(rad)
        ry = tx * math.sin(rad) + ty * math.cos(rad)
        
        # Translate back
        return (rx + cx, ry + cy)

    def run(self):
        while True:
            screen.fill(BLACK)
            mouse_pos = pygame.mouse.get_pos()
            events = pygame.event.get()
            
            for event in events:
                if event.type == pygame.QUIT:
                    self.save()
                    pygame.quit()
                    return

            if self.state in ["MENU", "SHOP", "GAMEOVER", "TUTORIAL"]:
                if random.random() < 0.2:
                    self.menu_particles.append(Particle(random.randint(0, WIDTH), random.randint(0, HEIGHT), NEON_CYAN, size=2))
                for p in self.menu_particles[:]:
                    p.update()
                    p.draw(screen, 0, 0)
                    if p.life <= 0: self.menu_particles.remove(p)
                for x in range(0, WIDTH, 50): pygame.draw.line(screen, (20, 20, 30), (x, 0), (x, HEIGHT))
                for y in range(0, HEIGHT, 50): pygame.draw.line(screen, (20, 20, 30), (0, y), (WIDTH, y))

            if self.state == "MENU":
                draw_text_centered(screen, "NEON SURVIVAL", self.title_font, NEON_CYAN, WIDTH//2, 100)
                draw_text_centered(screen, f"HIGH SCORE: {self.high_score}", self.ui_font, WHITE, WIDTH//2, 160)
                draw_text_centered(screen, f"MONEY: ${self.money}", self.ui_font, NEON_YELLOW, WIDTH//2, 190)
                for btn in self.menu_buttons:
                    btn.check_hover(mouse_pos)
                    btn.draw(screen)
                    for event in events:
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            if btn.rect.collidepoint(event.pos):
                                if btn.action_code == "PLAY":
                                    if not self.save_data["tutorial_seen"]:
                                        self.state = "TUTORIAL"
                                        self.tutorial_from_menu = False
                                    else:
                                        self.reset_game()
                                        self.state = "GAME"
                                elif btn.action_code == "SHOP": self.state = "SHOP"
                                elif btn.action_code == "TUTORIAL_BTN":
                                    self.state = "TUTORIAL"
                                    self.tutorial_from_menu = True
                                elif btn.action_code == "QUIT":
                                    self.save()
                                    pygame.quit()
                                    return

            elif self.state == "TUTORIAL":
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 200))
                screen.blit(overlay, (0,0))
                draw_text_centered(screen, "HOW TO PLAY", self.title_font, NEON_GREEN, WIDTH//2, 100)
                lines = ["W, A, S, D  :  MOVE", "MOUSE       :  AIM", "LEFT CLICK  :  SHOOT", "RIGHT CLICK :  SWITCH WEAPON", "SPACE       :  DASH", "EARN MONEY  :  UPGRADE IN MENU"]
                start_y = 180
                for i, line in enumerate(lines):
                    draw_text_centered(screen, line, self.ui_font, WHITE, WIDTH//2, start_y + i * 40)
                target_btn = None
                for btn in self.tutorial_buttons:
                    if self.tutorial_from_menu and btn.action_code == "BACK_TUT": target_btn = btn
                    elif not self.tutorial_from_menu and btn.action_code == "START_TUT": target_btn = btn
                if target_btn:
                    target_btn.check_hover(mouse_pos)
                    target_btn.draw(screen)
                    for event in events:
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            if target_btn.rect.collidepoint(event.pos):
                                if target_btn.action_code == "BACK_TUT": self.state = "MENU"
                                elif target_btn.action_code == "START_TUT":
                                    self.save_data["tutorial_seen"] = True
                                    self.save()
                                    self.reset_game()
                                    self.state = "GAME"

            elif self.state == "SHOP":
                draw_text_centered(screen, "UPGRADE", self.title_font, NEON_ORANGE, WIDTH//2, 60)
                draw_text_centered(screen, f"MONEY: ${self.money}", self.menu_font, NEON_YELLOW, WIDTH//2, 110)
                w_name = self.weapon_names[self.shop_weapon_idx]
                w_data = self.save_data['weapon_upgrades'][w_name]
                draw_text_centered(screen, f"{w_name}", self.menu_font, WHITE, WIDTH//2, 170)
                label_1, label_2, label_3 = "DAMAGE", "AMMO", "RELOAD"
                if w_name == "SNIPER": label_2 = "BULLET SPEED"
                elif w_name == "SHOTGUN": label_2 = "PELLET COUNT"
                elif w_name == "MACHINE GUN": label_2, label_3 = "FIRE SPEED", "AMMO SIZE"
                elif w_name == "LASER": label_2 = "THICKNESS"
                elif w_name == "BOMB": label_2 = "BLAST RADIUS"
                labels = [(label_1, "dmg", NEON_RED, 240), (label_2, "ammo", NEON_YELLOW, 300), (label_3, "reload", NEON_PURPLE, 360)]
                for label_text, key, col, y in labels:
                    lvl = w_data[key]
                    cost = self.get_cost(lvl)
                    screen.blit(self.ui_font.render(f"{label_text} (Lvl {lvl})", True, col), (150, y))
                    code = "UPG_DMG"
                    if key == "ammo": code = "UPG_AMMO"
                    if key == "reload": code = "UPG_RELOAD"
                    for btn in self.shop_buttons:
                        if btn.action_code == code:
                            btn.text = f"${cost}"
                            if self.money < cost:
                                btn.color = GRAY
                                btn.active = False
                            else:
                                btn.color = col
                                btn.active = True
                g_labels = [("MAX HP", "hp_level", NEON_GREEN, 420, 200),("ARMOR", "armor_level", NEON_ORANGE, 420, 500)]
                for label, key, col, y, x in g_labels:
                    lvl = self.save_data[key]
                    cost = self.get_cost(lvl)
                    screen.blit(self.ui_font.render(f"{label} (Lvl {lvl})", True, col), (x - 50, y))
                    code = "UPG_HP" if "HP" in label else "UPG_ARMOR"
                    for btn in self.shop_buttons:
                        if btn.action_code == code:
                            btn.text = f"${cost}"
                            if self.money < cost:
                                btn.color = GRAY
                                btn.active = False
                            else:
                                btn.color = col
                                btn.active = True
                for btn in self.shop_buttons:
                    btn.check_hover(mouse_pos)
                    btn.draw(screen)
                    for event in events:
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            if btn.rect.collidepoint(event.pos):
                                if btn.action_code == "BACK":
                                    self.save()
                                    self.state = "MENU"
                                elif btn.action_code == "PREV_W": self.shop_weapon_idx = (self.shop_weapon_idx - 1) % len(self.weapon_names)
                                elif btn.action_code == "NEXT_W": self.shop_weapon_idx = (self.shop_weapon_idx + 1) % len(self.weapon_names)
                                elif btn.active:
                                    w_upgrades = self.save_data['weapon_upgrades'][w_name]
                                    cost = 0
                                    if btn.action_code == "UPG_DMG":
                                        cost = self.get_cost(w_upgrades['dmg'])
                                        if self.money >= cost: self.money -= cost; w_upgrades['dmg'] += 1; sound_manager.play('buy')
                                    elif btn.action_code == "UPG_AMMO":
                                        cost = self.get_cost(w_upgrades['ammo'])
                                        if self.money >= cost: self.money -= cost; w_upgrades['ammo'] += 1; sound_manager.play('buy')
                                    elif btn.action_code == "UPG_RELOAD":
                                        cost = self.get_cost(w_upgrades['reload'])
                                        if self.money >= cost: self.money -= cost; w_upgrades['reload'] += 1; sound_manager.play('buy')
                                    elif btn.action_code == "UPG_HP":
                                        cost = self.get_cost(self.save_data['hp_level'])
                                        if self.money >= cost: self.money -= cost; self.save_data['hp_level'] += 1; sound_manager.play('buy')
                                    elif btn.action_code == "UPG_ARMOR":
                                        cost = self.get_cost(self.save_data['armor_level'])
                                        if self.money >= cost: self.money -= cost; self.save_data['armor_level'] += 1; sound_manager.play('buy')
                                    self.save()

            elif self.state == "GAME":
                # Render to game_surface first
                self.game_surface.fill(BLACK)
                
                # Update Game Logic BEFORE drawing to define offsets
                self.handle_game_logic(events)

                # Grid on game surface
                for x in range(0, WIDTH, 50): pygame.draw.line(self.game_surface, (20, 20, 30), (x + self.offset_x, 0), (x + self.offset_x, HEIGHT))
                for y in range(0, HEIGHT, 50): pygame.draw.line(self.game_surface, (20, 20, 30), (0, y + self.offset_y), (WIDTH, y + self.offset_y))

                # Handle Rotation Smoothing
                diff = self.target_angle - self.screen_angle
                self.screen_angle += diff * 0.1
                
                # Draw Elements on game_surface
                for t in self.traps: t.draw(self.game_surface, self.offset_x, self.offset_y) # Draw Traps First (Floor)
                for p in self.particles: p.draw(self.game_surface, self.offset_x, self.offset_y)
                for b in self.bullets: b.draw(self.game_surface, self.offset_x, self.offset_y)
                for b in self.enemy_bullets: b.draw(self.game_surface, self.offset_x, self.offset_y)
                for e in self.enemies: e.draw(self.game_surface, self.offset_x, self.offset_y)
                self.player.draw(self.game_surface, self.offset_x, self.offset_y)

                # Rotate and Blit to Main Screen
                rotated_surf = pygame.transform.rotate(self.game_surface, self.screen_angle)
                rot_rect = rotated_surf.get_rect(center=(WIDTH//2, HEIGHT//2))
                screen.blit(rotated_surf, rot_rect)

                # Draw UI (Static on screen)
                self.draw_ui()

            elif self.state == "GAMEOVER":
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 200))
                screen.blit(overlay, (0,0))
                draw_text_centered(screen, "GAME OVER", self.title_font, NEON_RED, WIDTH//2, 150)
                draw_text_centered(screen, f"SCORE: {self.score}", self.menu_font, WHITE, WIDTH//2, 230)
                draw_text_centered(screen, f"MONEY EARNED: +${self.score}", self.ui_font, NEON_YELLOW, WIDTH//2, 270)
                for btn in self.game_over_buttons:
                    btn.check_hover(mouse_pos)
                    btn.draw(screen)
                    for event in events:
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            if btn.rect.collidepoint(event.pos):
                                if btn.action_code == "MENU":
                                    self.state = "MENU"
                                    self.play_music('main_menu.mp3')

            pygame.display.flip()
            clock.tick(60)

    def handle_game_logic(self, events):
        game_mouse_pos = self.transform_mouse(pygame.mouse.get_pos())
        
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 3 and self.player.alive:
                    color = self.player.switch_weapon()
                    for _ in range(8):
                        self.particles.append(Particle(self.player.pos.x, self.player.pos.y, color))
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.state = "MENU"
                    self.play_music('main_menu.mp3')

        offset_x, offset_y = 0, 0
        if self.shake_duration > 0:
            self.shake_duration -= 1
            offset_x = random.randint(-self.shake_magnitude, self.shake_magnitude)
            offset_y = random.randint(-self.shake_magnitude, self.shake_magnitude)
        self.offset_x, self.offset_y = offset_x, offset_y

        if self.player.alive:
            self.player.update(self.bullets, self.particles, game_mouse_pos, self.screen_angle)
            
            seconds_survived = (pygame.time.get_ticks() - self.start_ticks) // 1000
            current_minute = seconds_survived // 60
            
            if current_minute == 1 and self.last_minute_check == 0:
                self.last_minute_check = 1
                self.spawn_boss(level=1)

            if self.boss_killed_count >= 1:
                if current_minute > self.last_minute_check:
                    self.last_minute_check = current_minute
                    self.spawn_boss(level=current_minute)

            # Spawn Traps after Boss 2
            if self.boss_killed_count >= 2:
                if random.random() < 0.01: # Spawn chance per frame
                    size = 60
                    time = 120
                    if self.boss_killed_count >= 3: # Faster and Bigger if boss 3 active/killed
                        size = 90
                        time = 90 # Faster activation
                    
                    tx = random.randint(50, WIDTH-50)
                    ty = random.randint(50, HEIGHT-50)
                    self.traps.append(Trap(tx, ty, size))
                    self.traps[-1].activation_time = time

            self.spawn_timer += 1
            difficulty_factor = 1 + (seconds_survived / 60)
            spawn_rate = max(15, 60 - int(self.score / 200) - int(difficulty_factor * 5)) 
            
            if self.spawn_timer >= spawn_rate:
                is_shooter_spawn = False
                if self.boss_killed_count >= 1 and random.random() < 0.3:
                    is_shooter_spawn = True
                self.enemies.append(Enemy(self.player, is_shooter=is_shooter_spawn))
                self.spawn_timer = 0
        
        for b in self.bullets[:]:
            b.update()
            if b.life <= 0 or not self.game_surface.get_rect().collidepoint(b.x, b.y):
                if b in self.bullets: self.bullets.remove(b)

        for b in self.enemy_bullets[:]:
            b.update()
            if b.life <= 0 or not self.game_surface.get_rect().collidepoint(b.x, b.y):
                if b in self.enemy_bullets: self.enemy_bullets.remove(b)
            if self.player.alive and b.rect.colliderect(self.player.rect):
                if self.player.invulnerable_timer == 0:
                    dmg_taken = max(1, int(b.damage * self.player.armor_mult))
                    self.player.hp -= dmg_taken
                    self.player.invulnerable_timer = 30
                    self.shake_duration = 10
                    self.shake_magnitude = 5
                    self.enemy_bullets.remove(b)
                    sound_manager.play('hit')
                    if self.player.hp <= 0:
                        self.player.alive = False
                        self.game_over()

        # Trap Update & Collision
        for t in self.traps[:]:
            t.update()
            if t.active and t.rect.colliderect(self.player.rect) and self.player.invulnerable_timer == 0:
                # Trap Damage
                self.player.hp -= t.damage
                self.player.invulnerable_timer = 60
                sound_manager.play('hit')
                # ROTATE CANVAS EFFECT
                self.target_angle += 90 if random.random() > 0.5 else -90
                self.shake_duration = 30
                self.shake_magnitude = 15
                self.traps.remove(t)
                if self.player.hp <= 0: self.player.alive = False; self.game_over()
            elif t.timer > t.activation_time + 60: # Despawn after active for 1 sec
                self.traps.remove(t)

        for e in self.enemies[:]:
            e.update(self.enemy_bullets) 
            if self.player.alive and self.player.invulnerable_timer == 0 and e.rect.colliderect(self.player.rect):
                dmg_taken = max(1, int(e.damage * self.player.armor_mult))
                self.player.hp -= dmg_taken
                self.player.invulnerable_timer = 30 
                self.shake_duration = 15
                self.shake_magnitude = 8
                sound_manager.play('hit')
                for _ in range(10): self.particles.append(Particle(self.player.pos.x, self.player.pos.y, NEON_CYAN))
                if not e.is_boss:
                    if e in self.enemies: self.enemies.remove(e)
                    for _ in range(10): self.particles.append(Particle(e.pos.x, e.pos.y, e.color))
                if self.player.hp <= 0:
                    self.player.alive = False
                    self.game_over()
            
            for b in self.bullets[:]:
                if e.rect.colliderect(b.rect): 
                    # Shield Logic: If active, bullets do nothing
                    if e.is_boss_3 and e.shield_active:
                        self.bullets.remove(b)
                        # Visual feedback for shield hit?
                        continue

                    if b.weapon_type == "BOMB":
                        if b in self.bullets: self.bullets.remove(b)
                        self.shake_duration = 10
                        self.shake_magnitude = 10
                        for _ in range(20): self.particles.append(Particle(b.x, b.y, NEON_ORANGE, size=6, speed_factor=2))
                        for enemy_in_radius in self.enemies[:]:
                            dist = enemy_in_radius.pos.distance_to(pygame.math.Vector2(b.x, b.y))
                            if dist < b.radius: 
                                enemy_in_radius.hp -= b.damage
                                if enemy_in_radius.hp <= 0: self.kill_enemy(enemy_in_radius)
                        break 
                    elif b.weapon_type == "LASER":
                        if e not in b.hit_list:
                            e.hp -= b.damage
                            b.hit_list.append(e) 
                            for _ in range(5): self.particles.append(Particle(e.pos.x, e.pos.y, b.color, speed_factor=2))
                    else:
                        if b in self.bullets: self.bullets.remove(b)
                        e.hp -= b.damage
                        for _ in range(3): self.particles.append(Particle(e.pos.x, e.pos.y, WHITE))
                    
                    if e.hp <= 0: self.kill_enemy(e)
                    if not b.penetrate and b.weapon_type != "BOMB": break 

        for p in self.particles[:]:
            p.update()
            if p.life <= 0: self.particles.remove(p)

    def draw_ui(self):
        score_text = self.ui_font.render(f"SCORE: {self.score}", True, WHITE)
        screen.blit(score_text, (10, 50))
        
        bar_width, bar_height = 300, 20
        bar_x, bar_y = WIDTH // 2 - bar_width // 2, 10
        hp_pct = max(0, self.player.hp / self.player.max_hp)
        pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height), border_radius=5)
        hp_color = NEON_GREEN if hp_pct > 0.5 else (NEON_YELLOW if hp_pct > 0.2 else NEON_RED)
        pygame.draw.rect(screen, hp_color, (bar_x, bar_y, bar_width * hp_pct, bar_height), border_radius=5)
        pygame.draw.rect(screen, WHITE, (bar_x-2, bar_y-2, bar_width+4, bar_height+4), 1, border_radius=5)
        
        seconds = (pygame.time.get_ticks() - self.start_ticks) // 1000
        time_str = f"{seconds // 60:02}:{seconds % 60:02}"
        time_text = self.ui_font.render(f"{time_str}", True, NEON_CYAN)
        screen.blit(time_text, (WIDTH - 80, 10))

        if self.player.alive:
            current_w = self.player.weapons[self.player.current_weapon_index]
            pygame.draw.rect(screen, (20, 20, 30), (10, HEIGHT - 60, 280, 50), border_radius=10)
            w_text = pygame.font.SysFont("Consolas", 20, bold=True).render(f"{current_w['name']}", True, current_w['color'])
            screen.blit(w_text, (20, HEIGHT - 50))
            if self.player.is_reloading: ammo_str = "RELOADING..."
            else: ammo_str = f"{current_w['current_ammo']}/{current_w['max_ammo']}"
            ammo_text = self.ui_font.render(ammo_str, True, WHITE)
            screen.blit(ammo_text, (20, HEIGHT - 25))

    def spawn_boss(self, level):
        self.player.hp = min(self.player.max_hp, self.player.hp + 50)
        self.score += 500
        self.enemies.append(Enemy(self.player, is_boss=True, level=level))
        self.shake_duration = 30
        self.shake_magnitude = 10
        for _ in range(50): self.particles.append(Particle(WIDTH//2, HEIGHT//2, NEON_RED, size=8, speed_factor=3))

    def kill_enemy(self, e):
        if e in self.enemies: self.enemies.remove(e)
        self.score += int(e.max_hp * (5 if e.is_boss else 1))
        if e.is_boss:
            self.boss_killed_count += 1
            self.shake_duration = 20
            self.shake_magnitude = 10
        else:
            self.shake_duration = 4
            self.shake_magnitude = 4
        for _ in range(15 if e.is_boss else 10):
            self.particles.append(Particle(e.pos.x, e.pos.y, e.color))

    def game_over(self):
        self.money += self.score
        if self.score > self.high_score:
            self.high_score = self.score
        self.save()
        self.state = "GAMEOVER"
        self.play_music('main_menu.mp3')

if __name__ == "__main__":
    game = GameManager()
    game.run()

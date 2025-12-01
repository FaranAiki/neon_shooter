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
                
                # Decay envelope
                envelope = 1.0 - (i / n_samples)
                buf[i] = int(val * 32767 * volume * envelope)
                
            return pygame.mixer.Sound(buffer=buf)

        self.sounds['shoot'] = make_sound('square', 440, 0.1, 0.3)
        self.sounds['hit'] = make_sound('noise', 100, 0.2, 0.4)
        self.sounds['reload'] = make_sound('slide', 300, 0.5, 0.3)
        self.sounds['click'] = make_sound('square', 880, 0.05, 0.2)
        self.sounds['buy'] = make_sound('square', 1200, 0.1, 0.4)

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()

# Initialize Sound Manager globally
sound_manager = SoundGen()

# --- SAVE SYSTEM ---
SAVE_FILE = "neon_save_v2.json"

# Struktur Data Baru untuk Upgrade per Senjata
# NOTE: Keys "dmg", "ammo", "reload" disimpan untuk kompatibilitas,
# tapi efeknya akan berubah tergantung senjata (misal "ammo" jadi "radius" untuk bomb).
DEFAULT_DATA = {
    "high_score": 0, 
    "money": 0,
    # Global Stats
    "hp_level": 0,
    "armor_level": 0,
    # Weapon Specific Stats (Dmg, Special, Utility)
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
                if "weapon_upgrades" not in data:
                    return DEFAULT_DATA.copy()
                # Migrate NORMAL to SNIPER if old save exists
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
        self.radius = radius # For AOE weapons like Bomb
        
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
            tail_len = 5
            end_pos = (self.x + offset_x - self.vx * tail_len, self.y + offset_y - self.vy * tail_len)
            pygame.draw.line(surf, (*self.color, 100), start_pos, end_pos, self.size + 6)
            pygame.draw.line(surf, WHITE, start_pos, end_pos, self.size)
        elif self.weapon_type == "BOMB":
            pulse = (math.sin(pygame.time.get_ticks() * 0.02) + 1) * 2
            draw_neon_circle(surf, self.color, start_pos, self.size + pulse)
        else:
            draw_neon_circle(surf, self.color, start_pos, self.size)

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
        
        # Global Upgrades
        self.max_hp = 100 + (stats['hp_level'] * 20)
        self.hp = self.max_hp
        self.armor_mult = max(0.5, 1.0 - (stats['armor_level'] * 0.05))
        
        self.invulnerable_timer = 0
        self.current_weapon_index = 0
        self.weapons = []
        
        w_upgrades = stats['weapon_upgrades']
        
        # --- WEAPON CONFIGURATION LOGIC ---
        
        # 1. SNIPER (Previously NORMAL)
        # Upgrade 2 (Ammo key): Bullet Speed + Damage (1 -> 2 -> 3)
        lvl_dmg = w_upgrades["SNIPER"]['dmg']
        lvl_speed = w_upgrades["SNIPER"]['ammo'] # Re-purposed 'ammo' key for Bullet Speed
        lvl_reload = w_upgrades["SNIPER"]['reload']
        
        # Base stats higher for Sniper
        speed = 20 + (lvl_speed * 5) # Much faster bullet
        dmg = int(25 * (1 + lvl_dmg * 0.1) + (lvl_speed * 5)) # High damage, scales with speed too
        reload = int(60 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        
        self.weapons.append({
            "name": "SNIPER", "type": "SNIPER", "cooldown": 30, "speed": speed, 
            "damage": dmg, "color": NEON_CYAN, 
            "count": 1, "spread": 0, 
            "size": 5, "life": 80, "max_ammo": 20, "current_ammo": 20, "reload_time": reload, "radius": 0
        })

        # 2. SHOTGUN
        # Upgrade 2 (Ammo key): Bullet Count (5 -> +1 per level)
        lvl_dmg = w_upgrades["SHOTGUN"]['dmg']
        lvl_count = w_upgrades["SHOTGUN"]['ammo']
        lvl_reload = w_upgrades["SHOTGUN"]['reload']
        
        count = 5 + lvl_count
        dmg = int(8 * (1 + lvl_dmg * 0.1))
        reload = int(120 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        
        self.weapons.append({
            "name": "SHOTGUN", "type": "SHOTGUN", "cooldown": 50, "speed": 10, 
            "damage": dmg, "color": NEON_RED, 
            "count": count, "spread": 30 + (lvl_count * 2), 
            "size": 3, "life": 35, "max_ammo": 15, "current_ammo": 15, "reload_time": reload, "radius": 0
        })

        # 3. MACHINE GUN
        # Upgrade 2 (Ammo key): Fire Speed (Cooldown decreases)
        lvl_dmg = w_upgrades["MACHINE GUN"]['dmg']
        lvl_speed = w_upgrades["MACHINE GUN"]['ammo']
        lvl_reload = w_upgrades["MACHINE GUN"]['reload']
        
        cooldown = max(2, 5 - lvl_speed) # Min cooldown 2 frames
        dmg = int(4 * (1 + lvl_dmg * 0.1))
        # Note: Reload upgrade increases Max Ammo for MG instead of just reload speed? 
        # Let's keep reload speed to keep it simple, or increase mag size.
        # User said "Faster if upgraded".
        reload = int(150 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        
        self.weapons.append({
            "name": "MACHINE GUN", "type": "MACHINE GUN", "cooldown": cooldown, "speed": 16, 
            "damage": dmg, "color": NEON_GREEN, 
            "count": 1, "spread": 8, "size": 2, "life": 50, "max_ammo": 60, "current_ammo": 60, "reload_time": reload, "radius": 0
        })

        # 4. LASER
        # Upgrade 2 (Ammo key): Thickness
        lvl_dmg = w_upgrades["LASER"]['dmg']
        lvl_thick = w_upgrades["LASER"]['ammo']
        lvl_reload = w_upgrades["LASER"]['reload']
        
        size = 4 + (lvl_thick * 2)
        dmg = int(8 * (1 + lvl_dmg * 0.1))
        reload = int(180 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        
        self.weapons.append({
            "name": "LASER", "type": "LASER", "cooldown": 60, "speed": 15, 
            "damage": dmg, "color": NEON_PINK, 
            "count": 1, "spread": 0, 
            "size": size, "life": 20, "max_ammo": 10, "current_ammo": 10, "reload_time": reload, "radius": 0
        })

        # 5. BOMB
        # Upgrade 2 (Ammo key): Splash Radius
        lvl_dmg = w_upgrades["BOMB"]['dmg']
        lvl_area = w_upgrades["BOMB"]['ammo']
        lvl_reload = w_upgrades["BOMB"]['reload']
        
        radius = 100 + (lvl_area * 25)
        dmg = int(50 * (1 + lvl_dmg * 0.1))
        reload = int(200 * max(0.5, 1.0 - (lvl_reload * 0.1)))
        
        self.weapons.append({
            "name": "BOMB", "type": "BOMB", "cooldown": 60, "speed": 8, 
            "damage": dmg, "color": NEON_ORANGE, 
            "count": 1, "spread": 0, "size": 8, "life": 100, "max_ammo": 5, "current_ammo": 5, "reload_time": reload, 
            "radius": radius
        })
        
        self.is_reloading = False
        self.reload_timer = 0

    def get_input(self):
        keys = pygame.key.get_pressed()
        accel = pygame.math.Vector2(0, 0)
        if keys[pygame.K_w] or keys[pygame.K_UP]: accel.y = -1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: accel.y = 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: accel.x = -1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: accel.x = 1

        if accel.length() > 0:
            accel = accel.normalize() * self.speed
        
        self.velocity += accel

    def switch_weapon(self):
        self.is_reloading = False
        self.reload_timer = 0
        self.current_weapon_index = (self.current_weapon_index + 1) % len(self.weapons)
        return self.weapons[self.current_weapon_index]['color']

    def update(self, bullets_list, particles_list):
        if not self.alive: return
        self.get_input()
        if self.invulnerable_timer > 0: self.invulnerable_timer -= 1

        # Reload Logic
        if self.is_reloading:
            self.reload_timer -= 1
            if self.reload_timer <= 0:
                self.is_reloading = False
                sound_manager.play('click') # Play sound when reload finishes
                w = self.weapons[self.current_weapon_index]
                w['current_ammo'] = w['max_ammo']

        self.pos += self.velocity
        self.velocity *= self.friction
        self.pos.x = max(20, min(WIDTH-20, self.pos.x))
        self.pos.y = max(20, min(HEIGHT-20, self.pos.y))
        self.rect.center = self.pos

        mouse_x, mouse_y = pygame.mouse.get_pos()
        dx, dy = mouse_x - self.rect.centerx, mouse_y - self.rect.centery
        self.angle = math.degrees(math.atan2(-dy, dx))
        
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect(center=self.rect.center)

        w = self.weapons[self.current_weapon_index]
        can_shoot = self.shoot_cooldown == 0 and not self.is_reloading
        
        # Auto reload if empty
        if can_shoot and w['current_ammo'] <= 0:
            self.is_reloading = True
            self.reload_timer = w['reload_time']
            sound_manager.play('reload') # Start Reload Sound
            can_shoot = False

        if pygame.mouse.get_pressed()[0] and can_shoot:
            w['current_ammo'] -= 1
            sound_manager.play('shoot') # Shoot Sound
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
        
        if is_boss:
            self.color = BOSS_COLOR
            self.hp = 800 + (level * 200) 
            self.max_hp = self.hp
            self.size = 80
            self.damage = 40
            self.speed = 1.0 
            # Boss 2 onwards can shoot
            if level >= 2:
                self.is_shooter = True
        else:
            self.speed = random.uniform(2, 3.5)
            if self.is_shooter:
                # Shooter Enemy (Yellow Triangle)
                self.color = NEON_YELLOW
                self.hp = 12
                self.max_hp = 12
                self.size = 28
                self.damage = 15
                self.speed = 2.0 # Slower but ranges
            else:
                # Normal logic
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
        if self.target.alive:
            direction = self.target.pos - self.pos
            dist = direction.length()
            if dist > 0: direction = direction.normalize()
            
            # Shooter logic: Keep distance
            if self.is_shooter and not self.is_boss:
                if dist < 200: # Too close, retreat
                    self.pos -= direction * self.speed
                elif dist > 300: # Too far, chase
                    self.pos += direction * self.speed
            else:
                self.pos += direction * self.speed
            
            # Shooting Logic
            if self.is_shooter:
                self.shoot_timer += 1
                fire_rate = 120 if not self.is_boss else 90 # Boss shoots faster
                if self.shoot_timer >= fire_rate:
                    self.shoot_timer = 0
                    # Shoot at player
                    angle = math.atan2(self.target.pos.y - self.pos.y, self.target.pos.x - self.pos.x)
                    
                    b_size = 6 if self.is_boss else 4
                    b_dmg = 20 if self.is_boss else 10
                    b_speed = 6 if self.is_boss else 5
                    b_col = NEON_RED if self.is_boss else NEON_YELLOW
                    
                    enemy_bullets.append(Bullet(
                        self.pos.x, self.pos.y, angle, 
                        b_speed, b_dmg, b_col, b_size, 100, "ENEMY", is_enemy=True
                    ))

        self.rect.center = self.pos

    def draw(self, surf, offset_x, offset_y):
        r = pygame.Rect(self.rect.x + offset_x, self.rect.y + offset_y, self.rect.width, self.rect.height)
        if self.is_boss:
            draw_neon_rect(surf, self.color, r, width=4, glow_radius=20)
            hp_pct = self.hp / self.max_hp
            pygame.draw.rect(surf, (50, 0, 0), (r.x, r.y - 15, r.width, 8))
            pygame.draw.rect(surf, NEON_RED, (r.x, r.y - 15, r.width * hp_pct, 8))
        else:
            if self.is_shooter:
                # Draw Triangle for shooter
                pts = [
                    (self.rect.centerx + offset_x, self.rect.top + offset_y),
                    (self.rect.left + offset_x, self.rect.bottom + offset_y),
                    (self.rect.right + offset_x, self.rect.bottom + offset_y)
                ]
                pygame.draw.polygon(surf, self.color, pts)
                # Glow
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
        
        self.title_font = pygame.font.SysFont("Verdana", 60, bold=True)
        self.menu_font = pygame.font.SysFont("Verdana", 30, bold=True)
        self.ui_font = pygame.font.SysFont("Verdana", 18, bold=True)
        self.menu_particles = []
        
        # UI Buttons
        btn_w, btn_h = 200, 50
        cx = WIDTH // 2 - btn_w // 2
        self.menu_buttons = [
            Button(cx, 250, btn_w, btn_h, "PLAY", NEON_CYAN, "PLAY"),
            Button(cx, 320, btn_w, btn_h, "UPGRADE", NEON_ORANGE, "SHOP"), # Changed ARMORY to UPGRADE
            Button(cx, 390, btn_w, btn_h, "QUIT", NEON_RED, "QUIT")
        ]
        
        # Shop State
        self.shop_weapon_idx = 0
        self.weapon_names = ["SNIPER", "SHOTGUN", "MACHINE GUN", "LASER", "BOMB"]
        self.shop_buttons = []
        self.setup_shop_buttons()

        self.game_over_buttons = [
            Button(cx, 400, btn_w, btn_h, "MENU", NEON_CYAN, "MENU")
        ]

    def setup_shop_buttons(self):
        self.shop_buttons = []
        
        # Weapon Selector Arrows (DIPISAHKAN AGAR TIDAK NABRAK TEXT)
        self.shop_buttons.append(Button(WIDTH//2 - 200, 150, 40, 40, "<", NEON_CYAN, "PREV_W"))
        self.shop_buttons.append(Button(WIDTH//2 + 160, 150, 40, 40, ">", NEON_CYAN, "NEXT_W"))
        
        # Weapon Upgrades
        bx = WIDTH // 2 + 50
        start_y = 230
        btn_w, btn_h = 140, 40
        
        # The labels for these are handled dynamically in draw()
        self.shop_buttons.append(Button(bx, start_y, btn_w, btn_h, "BUY", NEON_RED, "UPG_DMG"))
        self.shop_buttons.append(Button(bx, start_y + 60, btn_w, btn_h, "BUY", NEON_YELLOW, "UPG_AMMO"))
        self.shop_buttons.append(Button(bx, start_y + 120, btn_w, btn_h, "BUY", NEON_PURPLE, "UPG_RELOAD"))
        
        # Global Upgrades (Bottom)
        self.shop_buttons.append(Button(200, 450, 100, 40, "BUY", NEON_GREEN, "UPG_HP"))
        self.shop_buttons.append(Button(500, 450, 100, 40, "BUY", NEON_ORANGE, "UPG_ARMOR"))
        
        # Back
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
        self.enemy_bullets = [] # Peluru Musuh
        self.enemies = []
        self.particles = []
        self.score = 0
        self.start_ticks = pygame.time.get_ticks()
        self.last_minute_check = 0
        self.boss_killed_count = 0 # Track boss kills
        self.shake_duration = 0
        self.shake_magnitude = 0
        self.spawn_timer = 0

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

            # Background
            if self.state in ["MENU", "SHOP", "GAMEOVER"]:
                if random.random() < 0.2:
                    self.menu_particles.append(Particle(random.randint(0, WIDTH), random.randint(0, HEIGHT), NEON_CYAN, size=2))
                for p in self.menu_particles[:]:
                    p.update()
                    p.draw(screen, 0, 0)
                    if p.life <= 0: self.menu_particles.remove(p)
                for x in range(0, WIDTH, 50): pygame.draw.line(screen, (20, 20, 30), (x, 0), (x, HEIGHT))
                for y in range(0, HEIGHT, 50): pygame.draw.line(screen, (20, 20, 30), (0, y), (WIDTH, y))

            # --- STATE MACHINE ---
            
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
                                    self.reset_game()
                                    self.state = "GAME"
                                elif btn.action_code == "SHOP":
                                    self.state = "SHOP"
                                elif btn.action_code == "QUIT":
                                    self.save()
                                    pygame.quit()
                                    return

            elif self.state == "SHOP":
                draw_text_centered(screen, "UPGRADE", self.title_font, NEON_ORANGE, WIDTH//2, 60) # Changed ARMORY to UPGRADE
                draw_text_centered(screen, f"MONEY: ${self.money}", self.menu_font, NEON_YELLOW, WIDTH//2, 110)
                
                # Weapon Display
                w_name = self.weapon_names[self.shop_weapon_idx]
                w_data = self.save_data['weapon_upgrades'][w_name]
                
                draw_text_centered(screen, f"{w_name}", self.menu_font, WHITE, WIDTH//2, 170) # Removed WEAPON: label
                
                # DYNAMIC LABELS berdasarkan senjata
                # Mapped to keys: [dmg, ammo, reload]
                # Default labels
                label_1, label_2, label_3 = "DAMAGE", "AMMO", "RELOAD"
                
                if w_name == "SNIPER":
                    label_2 = "BULLET SPEED"
                elif w_name == "SHOTGUN":
                    label_2 = "PELLET COUNT"
                elif w_name == "MACHINE GUN":
                    label_2 = "FIRE SPEED"
                    label_3 = "AMMO SIZE"
                elif w_name == "LASER":
                    label_2 = "THICKNESS"
                elif w_name == "BOMB":
                    label_2 = "BLAST RADIUS"

                # Draw Upgrade Info & Buttons
                # Weapon Stats (Dynamic List)
                # (Label Text, Data Key, Color, Y Position)
                labels = [
                    (label_1, "dmg", NEON_RED, 240),
                    (label_2, "ammo", NEON_YELLOW, 300), # Key 'ammo' dipakai untuk Special Upgrade
                    (label_3, "reload", NEON_PURPLE, 360)
                ]
                
                for label_text, key, col, y in labels:
                    lvl = w_data[key]
                    cost = self.get_cost(lvl)
                    
                    # Text Info
                    screen.blit(self.ui_font.render(f"{label_text} (Lvl {lvl})", True, col), (150, y))
                    
                    # Map button action code to key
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

                # Global Stats
                g_labels = [
                    ("MAX HP", "hp_level", NEON_GREEN, 420, 200),
                    ("ARMOR", "armor_level", NEON_ORANGE, 420, 500)
                ]
                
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
                                elif btn.action_code == "PREV_W":
                                    self.shop_weapon_idx = (self.shop_weapon_idx - 1) % len(self.weapon_names)
                                elif btn.action_code == "NEXT_W":
                                    self.shop_weapon_idx = (self.shop_weapon_idx + 1) % len(self.weapon_names)
                                elif btn.active:
                                    # Buying Logic
                                    w_upgrades = self.save_data['weapon_upgrades'][w_name]
                                    cost = 0
                                    
                                    # NOTE: Key 'ammo' is used for the 2nd slot (Special)
                                    # Key 'reload' is used for the 3rd slot (Utility)
                                    
                                    if btn.action_code == "UPG_DMG":
                                        cost = self.get_cost(w_upgrades['dmg'])
                                        if self.money >= cost:
                                            self.money -= cost
                                            w_upgrades['dmg'] += 1
                                            sound_manager.play('buy')
                                    elif btn.action_code == "UPG_AMMO": # 2nd Slot
                                        cost = self.get_cost(w_upgrades['ammo'])
                                        if self.money >= cost:
                                            self.money -= cost
                                            w_upgrades['ammo'] += 1
                                            sound_manager.play('buy')
                                    elif btn.action_code == "UPG_RELOAD": # 3rd Slot
                                        cost = self.get_cost(w_upgrades['reload'])
                                        if self.money >= cost:
                                            self.money -= cost
                                            w_upgrades['reload'] += 1
                                            sound_manager.play('buy')
                                    elif btn.action_code == "UPG_HP":
                                        cost = self.get_cost(self.save_data['hp_level'])
                                        if self.money >= cost:
                                            self.money -= cost
                                            self.save_data['hp_level'] += 1
                                            sound_manager.play('buy')
                                    elif btn.action_code == "UPG_ARMOR":
                                        cost = self.get_cost(self.save_data['armor_level'])
                                        if self.money >= cost:
                                            self.money -= cost
                                            self.save_data['armor_level'] += 1
                                            sound_manager.play('buy')
                                    self.save()

            elif self.state == "GAME":
                self.handle_game_logic(events)
                self.draw_game()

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

            pygame.display.flip()
            clock.tick(60)

    def handle_game_logic(self, events):
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 3 and self.player.alive:
                    color = self.player.switch_weapon()
                    for _ in range(8):
                        self.particles.append(Particle(self.player.pos.x, self.player.pos.y, color))
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.state = "MENU"

        offset_x, offset_y = 0, 0
        if self.shake_duration > 0:
            self.shake_duration -= 1
            offset_x = random.randint(-self.shake_magnitude, self.shake_magnitude)
            offset_y = random.randint(-self.shake_magnitude, self.shake_magnitude)
        self.offset_x, self.offset_y = offset_x, offset_y

        if self.player.alive:
            self.player.update(self.bullets, self.particles)
            
            # --- BOSS & SPAWN LOGIC ---
            seconds_survived = (pygame.time.get_ticks() - self.start_ticks) // 1000
            current_minute = seconds_survived // 60
            
            # Spawn First Boss at 1 minute
            if current_minute == 1 and self.last_minute_check == 0:
                self.last_minute_check = 1
                self.spawn_boss(level=1)

            # Spawn Subsequent Bosses (If boss count >= 1, spawn every minute)
            if self.boss_killed_count >= 1:
                if current_minute > self.last_minute_check:
                    self.last_minute_check = current_minute
                    self.spawn_boss(level=current_minute)

            # Enemy Spawning
            self.spawn_timer += 1
            difficulty_factor = 1 + (seconds_survived / 60)
            spawn_rate = max(15, 60 - int(self.score / 200) - int(difficulty_factor * 5)) 
            
            if self.spawn_timer >= spawn_rate:
                is_shooter_spawn = False
                if self.boss_killed_count >= 1 and random.random() < 0.3:
                    is_shooter_spawn = True
                    
                self.enemies.append(Enemy(self.player, is_shooter=is_shooter_spawn))
                self.spawn_timer = 0
        
        # Update Player Bullets
        for b in self.bullets[:]:
            b.update()
            if b.life <= 0 or not screen.get_rect().collidepoint(b.x, b.y):
                if b in self.bullets: self.bullets.remove(b)

        # Update Enemy Bullets
        for b in self.enemy_bullets[:]:
            b.update()
            if b.life <= 0 or not screen.get_rect().collidepoint(b.x, b.y):
                if b in self.enemy_bullets: self.enemy_bullets.remove(b)
            # Collision with Player
            if self.player.alive and b.rect.colliderect(self.player.rect):
                if self.player.invulnerable_timer == 0:
                    dmg_taken = max(1, int(b.damage * self.player.armor_mult))
                    self.player.hp -= dmg_taken
                    self.player.invulnerable_timer = 30
                    self.shake_duration = 10
                    self.shake_magnitude = 5
                    self.enemy_bullets.remove(b)
                    sound_manager.play('hit') # Play Hit Sound
                    if self.player.hp <= 0:
                        self.player.alive = False
                        self.game_over()

        # Update Enemies
        for e in self.enemies[:]:
            e.update(self.enemy_bullets) 
            
            # Player vs Enemy Body
            if self.player.alive and self.player.invulnerable_timer == 0 and e.rect.colliderect(self.player.rect):
                dmg_taken = max(1, int(e.damage * self.player.armor_mult))
                self.player.hp -= dmg_taken
                self.player.invulnerable_timer = 30 
                self.shake_duration = 15
                self.shake_magnitude = 8
                sound_manager.play('hit') # Play Hit Sound
                for _ in range(10): self.particles.append(Particle(self.player.pos.x, self.player.pos.y, NEON_CYAN))
                if not e.is_boss:
                    if e in self.enemies: self.enemies.remove(e)
                    for _ in range(10): self.particles.append(Particle(e.pos.x, e.pos.y, e.color))
                if self.player.hp <= 0:
                    self.player.alive = False
                    self.game_over()
            
            # Player Bullet vs Enemy
            for b in self.bullets[:]:
                if e.rect.colliderect(b.rect): 
                    if b.weapon_type == "BOMB":
                        if b in self.bullets: self.bullets.remove(b)
                        self.shake_duration = 10
                        self.shake_magnitude = 10
                        for _ in range(20): self.particles.append(Particle(b.x, b.y, NEON_ORANGE, size=6, speed_factor=2))
                        
                        # AOE Collision
                        for enemy_in_radius in self.enemies[:]:
                            dist = enemy_in_radius.pos.distance_to(pygame.math.Vector2(b.x, b.y))
                            if dist < b.radius: # Use Updated Radius
                                enemy_in_radius.hp -= b.damage
                                if enemy_in_radius.hp <= 0:
                                    self.kill_enemy(enemy_in_radius)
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
            self.boss_killed_count += 1 # Enable Shooter enemies & next bosses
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

    def draw_game(self):
        for x in range(0, WIDTH, 50): pygame.draw.line(screen, (20, 20, 30), (x + self.offset_x, 0), (x + self.offset_x, HEIGHT))
        for y in range(0, HEIGHT, 50): pygame.draw.line(screen, (20, 20, 30), (0, y + self.offset_y), (WIDTH, y + self.offset_y))

        for p in self.particles: p.draw(screen, self.offset_x, self.offset_y)
        for b in self.bullets: b.draw(screen, self.offset_x, self.offset_y)
        for b in self.enemy_bullets: b.draw(screen, self.offset_x, self.offset_y) # Draw Enemy Bullets
        for e in self.enemies: e.draw(screen, self.offset_x, self.offset_y)
        self.player.draw(screen, self.offset_x, self.offset_y)

        score_text = self.ui_font.render(f"SCORE: {self.score}", True, WHITE)
        screen.blit(score_text, (10, 50))
        
        bar_width, bar_height = 300, 20
        bar_x, bar_y = WIDTH // 2 - bar_width // 2, 10
        hp_pct = max(0, self.player.hp / self.player.max_hp)
        pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height), border_radius=5)
        hp_color = NEON_GREEN if hp_pct > 0.5 else (NEON_YELLOW if hp_pct > 0.2 else NEON_RED)
        pygame.draw.rect(screen, hp_color, (bar_x, bar_y, bar_width * hp_pct, bar_height), border_radius=5)
        pygame.draw.rect(screen, WHITE, (bar_x-2, bar_y-2, bar_width+4, bar_height+4), 1, border_radius=5)
        hp_text = self.ui_font.render(f"{int(self.player.hp)}/{int(self.player.max_hp)}", True, WHITE)
        screen.blit(hp_text, (bar_x + bar_width + 10, bar_y))
        
        seconds = (pygame.time.get_ticks() - self.start_ticks) // 1000
        time_str = f"{seconds // 60:02}:{seconds % 60:02}"
        time_text = self.ui_font.render(f"{time_str}", True, NEON_CYAN)
        screen.blit(time_text, (WIDTH - 150, 10))

        if self.player.alive:
            current_w = self.player.weapons[self.player.current_weapon_index]
            pygame.draw.rect(screen, (20, 20, 30), (10, HEIGHT - 60, 280, 50), border_radius=10)
            w_text = pygame.font.SysFont("Consolas", 20, bold=True).render(f"{current_w['name']}", True, current_w['color'])
            screen.blit(w_text, (20, HEIGHT - 50))
            if self.player.is_reloading: ammo_str = "RELOADING..."
            else: ammo_str = f"{current_w['current_ammo']}/{current_w['max_ammo']}"
            ammo_text = self.ui_font.render(ammo_str, True, WHITE)
            screen.blit(ammo_text, (20, HEIGHT - 25))

if __name__ == "__main__":
    game = GameManager()
    game.run()

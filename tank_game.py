import pygame
import sys
import math
import random

# --- Configuration ---
WIDTH, HEIGHT = 800, 600
FPS = 60

PLAYER_SPEED = 200
PLAYER_ROT_SPEED = 180
BULLET_SPEED = 400
BULLET_LIFETIME = 2.0
ENEMY_SPEED = 120
ENEMY_SHOOT_INTERVAL = 2.0
MAX_ENEMIES = 5

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 50, 50)
BLUE = (50, 100, 220)
YELLOW = (230, 230, 50)
ORANGE = (255, 165, 0)
BROWN = (139, 69, 19)
LIGHT_YELLOW = (255, 220, 150)
GRAY = (120, 120, 120)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Battle Tanks")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 28)
big_font = pygame.font.SysFont(None, 60)

# --- Load and resize tank images ---
try:
    tank1_img = pygame.image.load("tank1.png").convert_alpha()
    tank1_img = pygame.transform.smoothscale(tank1_img, (50, 50))
    tank2_img = pygame.image.load("tank2.png").convert_alpha()
    tank2_img = pygame.transform.smoothscale(tank2_img, (50, 50))
except:
    tank1_img = None
    tank2_img = None

# --- Helper functions ---
def draw_text(surf, text, size, x, y, color=WHITE, center=False):
    f = big_font if size == 'big' else font
    surf_text = f.render(text, True, color)
    rect = surf_text.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surf.blit(surf_text, rect)

def rotate_point(px, py, ox, oy, angle_deg):
    rad = math.radians(angle_deg)
    s = math.sin(rad)
    c = math.cos(rad)
    px -= ox
    py -= oy
    xnew = px * c - py * s
    ynew = px * s + py * c
    return xnew + ox, ynew + oy

# --- Game Objects ---
class Bullet:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        rad = math.radians(angle)
        self.vx = math.cos(rad) * BULLET_SPEED
        self.vy = math.sin(rad) * BULLET_SPEED
        self.life = BULLET_LIFETIME
        self.radius = 5

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    def draw(self, surf):
        pygame.draw.circle(surf, YELLOW, (int(self.x), int(self.y)), self.radius)

    def alive(self):
        return self.life > 0 and 0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT

    def rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius*2, self.radius*2)

class Tank:
    def __init__(self, x, y, color=BLUE, image=None):
        self.x = x
        self.y = y
        self.angle = -90
        self.color = color
        self.image = image
        self.width = 36 if not image else image.get_width()
        self.height = 24 if not image else image.get_height()
        self.turret_length = 28
        self.health = 3

    def draw(self, surf):
        if self.image:
            rotated = pygame.transform.rotate(self.image, -self.angle)
            rect = rotated.get_rect(center=(self.x, self.y))
            surf.blit(rotated, rect.topleft)
        else:
            points = [(-self.width/2,-self.height/2),(self.width/2,-self.height/2),
                      (self.width/2,self.height/2),(-self.width/2,self.height/2)]
            rotated = [rotate_point(px, py, 0, 0, self.angle) for px,py in points]
            rotated = [(rx+self.x, ry+self.y) for rx, ry in rotated]
            pygame.draw.polygon(surf, self.color, rotated)
            rad = math.radians(self.angle)
            tx = self.x + math.cos(rad)*self.turret_length
            ty = self.y + math.sin(rad)*self.turret_length
            pygame.draw.line(surf, BLACK, (self.x,self.y),(tx,ty),6)
            pygame.draw.circle(surf, BLACK, (int(self.x), int(self.y)),6)
        for i in range(self.health):
            pygame.draw.rect(surf, RED, (self.x - self.width/2 +4 + i*12, self.y - self.height/2 - 14, 10, 6))

    def rect(self):
        return pygame.Rect(self.x - self.width/2, self.y - self.height/2, self.width, self.height)

class Player(Tank):
    def __init__(self, x, y, keys, color=BLUE, image=None):
        super().__init__(x, y, color=color, image=image)
        self.keys = keys
        self.shoot_cooldown = 0.25
        self.shoot_timer = 0

    def update(self, dt, platforms):
        keys = pygame.key.get_pressed()
        rot_dir = 0
        if keys[self.keys['left']]: rot_dir = -1
        if keys[self.keys['right']]: rot_dir = 1
        self.angle += rot_dir*PLAYER_ROT_SPEED*dt
        forward = 0
        if keys[self.keys['forward']]: forward=1
        if keys[self.keys['backward']]: forward=-1
        if forward !=0:
            rad = math.radians(self.angle)
            dx = math.cos(rad)*PLAYER_SPEED*forward*dt
            dy = math.sin(rad)*PLAYER_SPEED*forward*dt
            new_rect = pygame.Rect(self.x+dx - self.width/2, self.y+dy - self.height/2, self.width, self.height)
            if not any(new_rect.colliderect(p.rect) for p in platforms):
                self.x += dx
                self.y += dy
        if self.shoot_timer>0: self.shoot_timer -= dt

    def shoot(self):
        if self.shoot_timer<=0:
            rad = math.radians(self.angle)
            bx = self.x + math.cos(rad)*(self.turret_length+6)
            by = self.y + math.sin(rad)*(self.turret_length+6)
            self.shoot_timer=self.shoot_cooldown
            return Bullet(bx,by,self.angle)
        return None

class Enemy(Tank):
    def __init__(self, x, y):
        super().__init__(x, y, color=RED)
        self.target_angle = random.uniform(0,360)
        self.timer=0
        self.shoot_timer=random.uniform(0.5, ENEMY_SHOOT_INTERVAL)

    def update(self, dt, player, platforms, bullets):
        self.timer-=dt
        if self.timer<=0:
            self.target_angle = math.degrees(math.atan2(player.y - self.y, player.x - self.x))
            self.timer=random.uniform(0.5,1.5)
        diff = (self.target_angle - self.angle +180)%360 -180
        turn = max(-1,min(1,diff/45))
        self.angle += turn*90*dt
        rad = math.radians(self.angle)
        dx = math.cos(rad)*ENEMY_SPEED*dt
        dy = math.sin(rad)*ENEMY_SPEED*dt
        new_rect = pygame.Rect(self.x+dx - self.width/2, self.y+dy - self.height/2, self.width, self.height)
        if not any(new_rect.colliderect(p.rect) for p in platforms):
            self.x += dx
            self.y += dy
        self.shoot_timer -= dt
        if self.shoot_timer<=0:
            bx = self.x + math.cos(rad)*(self.turret_length+6)
            by = self.y + math.sin(rad)*(self.turret_length+6)
            bullets.append(Bullet(bx,by,self.angle))
            self.shoot_timer = ENEMY_SHOOT_INTERVAL

class Platform:
    def __init__(self, x, y, w, h):
        self.rect = pygame.Rect(x, y, w, h)
    def draw(self,surf):
        pygame.draw.rect(surf,BROWN,self.rect)

def bullet_collision(bullet, tanks, platforms):
    # Check walls first
    for p in platforms:
        if bullet.rect().colliderect(p.rect):
            return True
    for t in tanks:
        if bullet.rect().colliderect(t.rect()):
            t.health -=1
            return True
    return False

# --- Intro and Menu ---
def show_intro():
    screen.fill(BLACK)
    for i in range(60):
        pygame.draw.rect(screen, (255,140+i,50), (0,0,WIDTH,HEIGHT))
        draw_text(screen, "BATTLE TANKS", 'big', WIDTH//2, HEIGHT//2-20, WHITE, center=True)
        pygame.display.update()
        pygame.time.delay(20)

def show_menu():
    while True:
        screen.fill(LIGHT_YELLOW)
        draw_text(screen, "Select Mode", 'big', WIDTH//2, 150, ORANGE, center=True)
        mx,my = pygame.mouse.get_pos()
        sp_rect = pygame.Rect(300,250,200,50)
        tp_rect = pygame.Rect(300,350,200,50)
        pygame.draw.rect(screen, ORANGE if sp_rect.collidepoint(mx,my) else BROWN, sp_rect)
        pygame.draw.rect(screen, ORANGE if tp_rect.collidepoint(mx,my) else BROWN, tp_rect)
        draw_text(screen, "Single Player", None, WIDTH//2, 270, WHITE, center=True)
        draw_text(screen, "Two Players", None, WIDTH//2, 370, WHITE, center=True)
        pygame.display.update()
        for event in pygame.event.get():
            if event.type==pygame.QUIT: pygame.quit(); sys.exit()
            if event.type==pygame.MOUSEBUTTONDOWN:
                if sp_rect.collidepoint(event.pos): return "single"
                if tp_rect.collidepoint(event.pos): return "two"

# --- Main Game Loop ---
def main_game(mode):
    platforms = [
        Platform(0,0,WIDTH,20),      # Top
        Platform(0,0,20,HEIGHT),     # Left
        Platform(0,HEIGHT-20,WIDTH,20),  # Bottom
        Platform(WIDTH-20,0,20,HEIGHT),  # Right
        Platform(200,100,20,200),
        Platform(400,300,150,20),
        Platform(600,150,20,250),
        Platform(100,400,200,20)
    ]
    bullets = []

    if mode=="single":
        player = Player(150,HEIGHT//2,keys={'forward':pygame.K_w,'backward':pygame.K_s,'left':pygame.K_a,'right':pygame.K_d,'shoot':pygame.K_SPACE}, image=tank1_img)
        enemies=[]
        score = 0
        spawn_timer = 1.0
    else:
        player1 = Player(150,HEIGHT//2, keys={'forward':pygame.K_w,'backward':pygame.K_s,'left':pygame.K_a,'right':pygame.K_d,'shoot':pygame.K_SPACE}, color=BLUE, image=tank1_img)
        player2 = Player(650,HEIGHT//2, keys={'forward':pygame.K_UP,'backward':pygame.K_DOWN,'left':pygame.K_LEFT,'right':pygame.K_RIGHT,'shoot':pygame.K_RETURN}, color=RED, image=tank2_img)
        players = [player1, player2]

    running = True
    last_time = pygame.time.get_ticks()/1000

    while running:
        now = pygame.time.get_ticks()/1000
        dt = now - last_time
        last_time = now
        if dt>0.1: dt=0.1

        for event in pygame.event.get():
            if event.type==pygame.QUIT: pygame.quit(); sys.exit()
            if event.type==pygame.KEYDOWN:
                if mode=="single":
                    if event.key==player.keys['shoot']:
                        b=player.shoot()
                        if b: bullets.append(b)
                else:
                    for p in players:
                        if event.key==p.keys['shoot']:
                            b=p.shoot()
                            if b: bullets.append(b)

        if mode=="single":
            player.update(dt, platforms)
            for b in bullets[:]:
                b.update(dt)
                if not b.alive(): bullets.remove(b)
                if bullet_collision(b,[player]+enemies, platforms):
                    if b in bullets: bullets.remove(b)
            spawn_timer -= dt
            if spawn_timer<=0 and len(enemies)<MAX_ENEMIES:
                # Spawn inside arena bounds
                x = random.randint(60, WIDTH-60)
                y = random.randint(60, HEIGHT-60)
                enemies.append(Enemy(x,y))
                spawn_timer=random.uniform(1,3)
            for e in enemies[:]:
                e.update(dt,player,platforms,bullets)
                if e.health<=0:
                    enemies.remove(e)
                    score +=100
                if e.rect().colliderect(player.rect()):
                    player.health-=1
                    enemies.remove(e)
                    if player.health<=0:
                        draw_text(screen,f"GAME OVER\nSCORE: {score}", 'big', WIDTH//2, HEIGHT//2, WHITE, center=True)
                        pygame.display.update()
                        pygame.time.delay(2000)
                        return
        else:
            for p in players: p.update(dt, platforms)
            for b in bullets[:]:
                b.update(dt)
                if not b.alive(): bullets.remove(b)
                if bullet_collision(b,players,platforms):
                    if b in bullets: bullets.remove(b)
            alive = [p for p in players if p.health>0]
            if len(alive)<=1:
                draw_text(screen, f"{'PLAYER 1' if alive and alive[0]==players[0] else 'PLAYER 2' if alive else 'No one'} WINS!", 'big', WIDTH//2, HEIGHT//2, WHITE, center=True)
                pygame.display.update()
                pygame.time.delay(2000)
                return

        # Draw everything
        screen.fill(GRAY)
        for p in platforms: p.draw(screen)
        for b in bullets: b.draw(screen)
        if mode=="single":
            player.draw(screen)
            for e in enemies: e.draw(screen)
            draw_text(screen,f"SCORE: {score}", None, 10, 10)
            draw_text(screen,f"LIFE: {player.health}", None, 10, 34)
        else:
            for p in players: p.draw(screen)

        pygame.display.update()
        clock.tick(FPS)

# --- Run ---
while True:
    show_intro()
    mode = show_menu()
    main_game(mode)

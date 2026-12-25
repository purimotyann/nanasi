import random
import pygame
from settings import (
    WIDTH, HEIGHT, MAX_LIFE, TIME_LIMIT,
    BG_DARK, BG_REVERSED, BELT_COLOR, BELT_LINE,
    WHITE, BLACK, RED, BLUE, GREEN, YELLOW, ORANGE, PURPLE, GRAY, DARK_GRAY
)

# 特殊効果用の設定
CYAN = (65, 225, 240)
SLOW_DURATION = 7.0      # スローの持続時間（7秒）
REVERSE_DURATION = 10.0  # 上下左右反転の持続時間（10秒）


class Item:
    """コンベアーを流れてくるアイテムのクラス"""
    def __init__(self, kind):
        self.kind = kind
        self.correct_key_map = {
            "BLUE_BALL": pygame.K_RIGHT,
            "RED_BALL": pygame.K_LEFT,
            "SQUARE": pygame.K_DOWN,
            "TRASH": pygame.K_UP,
            "MYSTERY": pygame.K_UP,  # 特殊アイテムは上矢印キーで効果発動
        }

    def is_correct_key(self, key, is_reversed):
        """押されたキーが正解かどうかを判定する"""
        base_key = self.correct_key_map[self.kind]
        if not is_reversed:
            return key == base_key

        flip_map = {
            pygame.K_LEFT: pygame.K_RIGHT,
            pygame.K_RIGHT: pygame.K_LEFT,
            pygame.K_UP: pygame.K_DOWN,
            pygame.K_DOWN: pygame.K_UP,
        }
        return key == flip_map[base_key]


class ToySorterGame:
    """ゲームの進行・スコア・状態を管理するクラス"""
    def __init__(self):
        self.state = "TITLE"
        self.score = 0
        self.best_score = 0
        self.life = MAX_LIFE
        self.combo = 0
        self.cleared_count = 0

        self.current_item = None
        self.next_item = None
        self.timer = TIME_LIMIT
        self.time_limit = TIME_LIMIT

        # 時間制限つきの効果タイマー（秒）
        self.reverse_timer = 0.0
        self.slow_timer = 0.0

        self.belt_offset = 0.0
        self.feedback_text = ""
        self.feedback_color = WHITE
        self.feedback_timer = 0.0
        self.flash_timer = 0.0

    def start(self):
        self.state = "PLAYING"
        self.score = 0
        self.life = MAX_LIFE
        self.combo = 0
        self.cleared_count = 0
        self.reverse_timer = 0.0
        self.slow_timer = 0.0
        self.time_limit = TIME_LIMIT
        self.current_item = self._create_random_item()
        self.next_item = self._create_random_item()
        self.timer = self.time_limit
        self.feedback_text = ""
        self.feedback_timer = 0.0
        self.flash_timer = 0.0

    def _create_random_item(self):
        kinds = ["BLUE_BALL", "RED_BALL", "SQUARE", "TRASH", "MYSTERY"]
        weights = [28, 28, 18, 12, 14]  # 特殊アイテムは14%の確率
        chosen = random.choices(kinds, weights=weights, k=1)[0]
        return Item(chosen)

    @property
    def is_reversed(self):
        return self.reverse_timer > 0.0

    @property
    def is_slowed(self):
        return self.slow_timer > 0.0

    def _advance_item(self):
        self.current_item = self.next_item
        self.next_item = self._create_random_item()
        base_limit = max(0.8, TIME_LIMIT - (self.cleared_count // 10) * 0.05)
        self.time_limit = base_limit * 1.5 if self.is_slowed else base_limit
        self.timer = self.time_limit

    def _take_damage(self, reason="ミス！"):
        self.life -= 1
        self.combo = 0
        self.feedback_text = reason
        self.feedback_color = RED
        self.feedback_timer = 0.5
        self.flash_timer = 0.2

        if self.life <= 0:
            self.state = "GAMEOVER"
            if self.score > self.best_score:
                self.best_score = self.score
        else:
            self._advance_item()

    def handle_key(self, key):
        if self.state != "PLAYING":
            return
        if key not in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            return

        if self.current_item.is_correct_key(key, self.is_reversed):
            base_points = 5
            points = base_points * 2 if self.is_reversed else base_points
            self.score += points
            self.combo += 1
            self.cleared_count += 1

            if self.current_item.kind == "MYSTERY":
                # 50%の確率で「スロー(7秒)」か「反転＆2倍(10秒)」を発動
                if random.random() < 0.5:
                    self.slow_timer = SLOW_DURATION
                    self.feedback_text = f"+{points}点！ スロー発動！(7秒)"
                    self.feedback_color = CYAN
                else:
                    self.reverse_timer = REVERSE_DURATION
                    self.feedback_text = f"+{points}点！ 反転＆2倍！(10秒)"
                    self.feedback_color = PURPLE
            else:
                if self.is_reversed:
                    self.feedback_text = f"+{points}点！(2倍)"
                    self.feedback_color = YELLOW
                elif self.combo >= 3:
                    self.feedback_text = f"+{points}点！ 連続 x{self.combo}"
                    self.feedback_color = GREEN
                else:
                    self.feedback_text = f"+{points}点！"
                    self.feedback_color = GREEN

            self.feedback_timer = 0.6
            self._advance_item()
        else:
            self._take_damage("ちがうよ！")

    def update(self, dt):
        base_speed = 180 if self.state != "PLAYING" else (240 + self.cleared_count * 6)
        speed = base_speed * 0.45 if self.is_slowed else base_speed
        self.belt_offset = (self.belt_offset + speed * dt) % 40

        if self.feedback_timer > 0:
            self.feedback_timer -= dt
        if self.flash_timer > 0:
            self.flash_timer -= dt

        if self.state == "PLAYING":
            if self.slow_timer > 0:
                self.slow_timer = max(0.0, self.slow_timer - dt)
            if self.reverse_timer > 0:
                self.reverse_timer = max(0.0, self.reverse_timer - dt)

            self.timer -= dt
            if self.timer <= 0:
                self._take_damage("時間切れ！")


def draw_heart(screen, x, y, size, color):
    r = size // 4
    pygame.draw.circle(screen, color, (x - r, y - r // 2), r)
    pygame.draw.circle(screen, color, (x + r, y - r // 2), r)
    points = [
        (x - r * 2, y - r // 4),
        (x + r * 2, y - r // 4),
        (x, y + size // 2),
    ]
    pygame.draw.polygon(screen, color, points)


def draw_background_and_conveyor(screen, game, font_sm):
    cx = WIDTH // 2

    if game.flash_timer > 0:
        screen.fill((110, 25, 35))
    elif game.state == "PLAYING" and game.is_reversed:
        screen.fill(BG_REVERSED)
    else:
        screen.fill(BG_DARK)

    # 効果切れ間近（残り1.5秒以下）の画面枠点滅
    if game.state == "PLAYING":
        if game.is_slowed:
            is_ending = game.slow_timer <= 1.5
            blink_on = (int(game.slow_timer * 8) % 2 == 0)
            if not is_ending or blink_on:
                border_col = YELLOW if is_ending else CYAN
                pygame.draw.rect(screen, border_col, (4, 4, WIDTH - 8, HEIGHT - 8), width=6)
        elif game.is_reversed:
            is_ending = game.reverse_timer <= 1.5
            blink_on = (int(game.reverse_timer * 8) % 2 == 0)
            if not is_ending or blink_on:
                border_col = YELLOW if is_ending else PURPLE
                pygame.draw.rect(screen, border_col, (4, 4, WIDTH - 8, HEIGHT - 8), width=6)

    for x in range(0, WIDTH, 40):
        pygame.draw.polygon(
            screen, (55, 50, 40),
            [(x, 0), (x + 20, 0), (x + 10, 12), (x - 10, 12)]
        )

    belt_points = [
        (cx - 55, 110), (cx + 55, 110),
        (cx + 150, 490), (cx - 150, 490),
    ]
    pygame.draw.polygon(screen, BELT_COLOR, belt_points)
    pygame.draw.polygon(screen, (90, 85, 80), belt_points, width=4)

    steps = 10
    for i in range(steps):
        t = ((i * 40 + game.belt_offset) % 400) / 400.0
        p = t * t
        y = int(110 + p * (490 - 110))
        half_w = int(55 + p * (150 - 55))
        pygame.draw.line(screen, BELT_LINE, (cx - half_w, y), (cx + half_w, y), 3)

    pygame.draw.line(screen, YELLOW, (cx - 140, 420), (cx + 140, 420), 4)

    rev = game.is_reversed
    left_lbl = "← 青" if rev else "← 赤"
    right_lbl = "赤 →" if rev else "青 →"
    up_lbl = "↓ ゴミ/特殊" if rev else "↑ ゴミ/特殊"
    down_lbl = "↑ 回避" if rev else "↓ 回避"

    left_col = BLUE if rev else RED
    right_col = RED if rev else BLUE

    pygame.draw.rect(screen, DARK_GRAY, (40, 350, 170, 110), border_radius=10)
    pygame.draw.rect(screen, left_col, (40, 350, 170, 110), width=4, border_radius=10)
    t = font_sm.render(left_lbl, True, left_col)
    screen.blit(t, t.get_rect(center=(125, 405)))

    pygame.draw.rect(screen, DARK_GRAY, (WIDTH - 210, 350, 170, 110), border_radius=10)
    pygame.draw.rect(screen, right_col, (WIDTH - 210, 350, 170, 110), width=4, border_radius=10)
    t = font_sm.render(right_lbl, True, right_col)
    screen.blit(t, t.get_rect(center=(WIDTH - 125, 405)))

    u_t = font_sm.render(up_lbl, True, GREEN)
    screen.blit(u_t, u_t.get_rect(center=(cx, 90)))
    d_t = font_sm.render(down_lbl, True, ORANGE)
    screen.blit(d_t, d_t.get_rect(center=(cx, 512)))


def draw_item(screen, item, cx, cy, scale, font_sm):
    r = int(42 * scale)
    if item.kind == "RED_BALL":
        pygame.draw.circle(screen, RED, (cx, cy), r)
        pygame.draw.circle(screen, WHITE, (cx - r // 3, cy - r // 3), max(2, r // 4))
    elif item.kind == "BLUE_BALL":
        pygame.draw.circle(screen, BLUE, (cx, cy), r)
        pygame.draw.circle(screen, WHITE, (cx - r // 3, cy - r // 3), max(2, r // 4))
    elif item.kind == "SQUARE":
        size = int(78 * scale)
        rect = pygame.Rect(cx - size // 2, cy - size // 2, size, size)
        pygame.draw.rect(screen, GRAY, rect, border_radius=max(2, int(8 * scale)))
        pygame.draw.rect(screen, WHITE, rect, width=max(1, int(3 * scale)), border_radius=max(2, int(8 * scale)))
        if scale > 0.7:
            lbl = font_sm.render("回避", True, BLACK)
            screen.blit(lbl, lbl.get_rect(center=(cx, cy)))
    elif item.kind == "TRASH":
        size = int(72 * scale)
        rect = pygame.Rect(cx - size // 2, cy - size // 2, size, size)
        pygame.draw.rect(screen, (60, 120, 75), rect, border_radius=max(2, int(12 * scale)))
        pygame.draw.line(screen, GREEN, (cx - r // 2, cy - r // 2), (cx + r // 2, cy + r // 2), max(2, int(5 * scale)))
        pygame.draw.line(screen, GREEN, (cx + r // 2, cy - r // 2), (cx - r // 2, cy + r // 2), max(2, int(5 * scale)))
    elif item.kind == "MYSTERY":
        # 特殊アイテム（紫のひし形＋？マーク）
        d = int(46 * scale)
        pts = [(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)]
        pygame.draw.polygon(screen, PURPLE, pts)
        pygame.draw.polygon(screen, CYAN, pts, width=max(2, int(4 * scale)))
        if scale > 0.7:
            lbl = font_sm.render("？", True, YELLOW)
            screen.blit(lbl, lbl.get_rect(center=(cx, cy)))

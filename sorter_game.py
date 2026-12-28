import random
import pygame
from settings import (
    WIDTH, HEIGHT, MAX_LIFE, TIME_LIMIT,
    BG_DARK, BG_REVERSED, BELT_COLOR, BELT_LINE,
    WHITE, BLACK, RED, BLUE, GREEN, YELLOW, ORANGE, PURPLE, GRAY, DARK_GRAY
)

# 特殊効果用の設定
CYAN = (65, 225, 240)
PINK = (255, 115, 185)
SLOW_DURATION = 5.0      # 紫の▲でのスロー持続時間（5秒）
REVERSE_DURATION = 7.5   # 上下左右反転の持続時間（7.5秒）
EVENT_SCORE_BAND = 150   # 150点ごとに区切って1回出現させる


class Item:
    """コンベアーを流れてくるアイテムのクラス"""
    def __init__(self, kind):
        self.kind = kind
        # 各アイテムの通常時の正解キー（BOMBはSPACE投げ／スルー専用なのでNone）
        self.correct_key_map = {
            "BLUE_BALL": pygame.K_RIGHT,   # 青 → 右
            "RED_BALL": pygame.K_LEFT,     # 赤 → 左
            "SQUARE": pygame.K_UP,         # 四角の障害物 → 上で回避
            "MYSTERY": pygame.K_DOWN,      # 紫の▲（特殊） → 下で効果発動
            "BOMB": None,                  # バクダン → SPACEで横へ投げる or スルー
            "HEAL": pygame.K_DOWN,         # 回復ハート（天使限定） → 下で回収
        }

    def is_correct_key(self, key, is_reversed):
        """押されたキーが正解かどうかを判定する"""
        if self.kind == "BOMB":
            return False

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

        self.reverse_timer = 0.0
        self.slow_timer = 0.0
        self.slow_max_duration = SLOW_DURATION

        # 150点区間ごとのイベント管理（0〜150, 150〜300, ... の中でランダムに1回）
        self.event_band_index = 0
        self.next_event_score = random.randint(5, EVENT_SCORE_BAND)

        # お邪魔虫の管理
        self.bug_active = False
        self.bug_side = 1
        self.bug_timer = 0.0
        self.bug_pending_swap = False
        self.bug_swap_done = False
        self.bug_sad = False          # 変身前に処理されたら「しょんぼり」するフラグ
        self.swap_effect_timer = 0.0

        # 天使の管理
        self.angel_active = False
        self.angel_side = -1
        self.angel_timer = 0.0

        # 横にポイッと投げた爆弾の演出管理
        self.thrown_bombs = []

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
        self.slow_max_duration = SLOW_DURATION

        self.event_band_index = 0
        self.next_event_score = random.randint(5, EVENT_SCORE_BAND)

        self.bug_active = False
        self.bug_timer = 0.0
        self.bug_pending_swap = False
        self.bug_swap_done = False
        self.bug_sad = False
        self.angel_active = False
        self.angel_timer = 0.0
        self.swap_effect_timer = 0.0
        self.thrown_bombs = []
        self.time_limit = TIME_LIMIT
        self.current_item = self._create_random_item()
        self.next_item = self._create_random_item()
        self.timer = self.time_limit
        self.feedback_text = ""
        self.feedback_timer = 0.0
        self.flash_timer = 0.0

    def _create_random_item(self):
        # 普段流れてくるのはこの5種類のみ（HEALは天使限定）
        kinds = ["BLUE_BALL", "RED_BALL", "SQUARE", "MYSTERY", "BOMB"]
        # 効果発動中（スロー or 反転）は▲の出現量をほんの少しだけ減らす
        if self.is_slowed or self.is_reversed:
            weights = [30, 30, 20, 8, 12]
        else:
            weights = [28, 28, 19, 13, 12]
        chosen = random.choices(kinds, weights=weights, k=1)[0]
        return Item(chosen)

    @property
    def is_reversed(self):
        return self.reverse_timer > 0.0

    @property
    def is_slowed(self):
        return self.slow_timer > 0.0

    @property
    def is_event_item(self):
        """今この瞬間が天使・お邪魔虫の影響下にあるアイテムかどうか"""
        return (
            self.bug_pending_swap
            or self.bug_swap_done
            or self.current_item.kind == "HEAL"
        )

    def _check_bug_foiled(self):
        """お邪魔虫が変身させる前にこっちが対応できたら「しょんぼり」させる"""
        if self.bug_pending_swap and not self.bug_swap_done:
            self.bug_sad = True
            self.bug_active = True
            self.bug_timer = 1.15
            self.bug_pending_swap = False
            return True
        return False

    def handle_space(self):
        """SPACEキーで爆弾を横にポイッと投げて地面で爆発させる"""
        if self.state != "PLAYING":
            return

        if self.current_item.kind == "BOMB":
            foiled = self._check_bug_foiled()
            progress = 1.0 - max(0.0, self.timer / self.time_limit)
            start_y = 175 + (progress ** 1.4) * (415 - 175)
            side = random.choice([-1, 1])

            # 5%の超低確率で、爆発したあとに回復がポロッと出る！
            drop_heal = (random.random() < 0.05)

            self.thrown_bombs.append({
                "x": float(WIDTH // 2),
                "y": float(start_y),
                "vx": side * 340.0,
                "vy": -260.0,
                "exploded": False,
                "boom_timer": 0.0,
                "drop_heal": drop_heal,
            })

            points = 10 if self.is_reversed else 5
            self.score += points
            self.combo += 1
            self.cleared_count += 1
            if foiled:
                self.feedback_text = f"はやい！ 虫がしょんぼり帰った！ +{points}点"
                self.feedback_color = CYAN
            else:
                self.feedback_text = f"ポイッ！ 爆弾処理 +{points}点！"
                self.feedback_color = ORANGE
            self.feedback_timer = 0.65
            self._advance_item()
        else:
            self.feedback_text = "SPACEは爆弾のとき！"
            self.feedback_color = GRAY
            self.feedback_timer = 0.4

    def _advance_item(self):
        self.current_item = self.next_item
        self.next_item = self._create_random_item()

        self.bug_swap_done = False
        self.bug_pending_swap = False

        # 今の150点区間で設定したスコアに達したら、お邪魔虫(90%)か天使(10%)を1回出現させる
        if self.score >= self.next_event_score:
            self.event_band_index += 1
            band_start = self.event_band_index * EVENT_SCORE_BAND
            band_end = band_start + EVENT_SCORE_BAND
            self.next_event_score = random.randint(band_start, band_end)

            if random.random() < 0.9:
                self.bug_pending_swap = True
                self.bug_sad = False
                self.bug_side = random.choice([-1, 1])
                self.bug_active = True
                self.bug_timer = 1.6
            else:
                self.current_item = Item("HEAL")
                self.angel_active = True
                self.angel_side = random.choice([-1, 1])
                self.angel_timer = 1.6

        # バクダンも含めて全アイテム同じ制限時間（天使・お邪魔虫の影響下だけ少し余裕あり）
        base_limit = max(0.75, TIME_LIMIT - (self.cleared_count // 10) * 0.05)
        limit = base_limit * 1.5 if self.is_slowed else base_limit
        if self.is_event_item:
            limit *= 1.35
        self.time_limit = limit
        self.timer = self.time_limit

    def _take_damage(self, reason="ミス！"):
        self.life -= 1
        self.combo = 0
        self.feedback_text = reason
        self.feedback_color = RED
        self.feedback_timer = 0.55
        self.flash_timer = 0.22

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

        if self.current_item.kind == "BOMB":
            self._take_damage("ドカン！矢印は押してはダメ！")
            return

        if self.current_item.is_correct_key(key, self.is_reversed):
            foiled = self._check_bug_foiled()
            base_points = 5
            points = base_points * 2 if self.is_reversed else base_points
            self.score += points
            self.combo += 1
            self.cleared_count += 1

            if foiled:
                self.feedback_text = f"はやい！ 虫がしょんぼり帰った！ +{points}点"
                self.feedback_color = CYAN
            elif self.current_item.kind == "HEAL":
                if self.life < MAX_LIFE:
                    self.life += 1
                    self.feedback_text = "天使の恵み！ ライフ+1！"
                else:
                    self.score += 10
                    self.feedback_text = "ライフ満タン！ +15点！"
                self.feedback_color = PINK
            elif self.current_item.kind == "MYSTERY":
                # スロー 50% ／ 反転 50%
                if random.random() < 0.5:
                    self.slow_timer = SLOW_DURATION
                    self.slow_max_duration = SLOW_DURATION
                    self.feedback_text = f"+{points}点！ スロー発動！(5秒)"
                    self.feedback_color = CYAN
                else:
                    self.reverse_timer = REVERSE_DURATION
                    self.feedback_text = f"+{points}点！ 反転＆2倍！(7.5秒)"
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

            self.feedback_timer = 0.65
            self._advance_item()
        else:
            if self.current_item.kind == "HEAL":
                self.combo = 0
                self.feedback_text = "回復をのがした！"
                self.feedback_color = GRAY
                self.feedback_timer = 0.5
                self._advance_item()
            else:
                self._take_damage("ちがうよ！")

    def update(self, dt):
        base_speed = 180 if self.state != "PLAYING" else (240 + self.cleared_count * 6)
        if self.is_slowed:
            speed = base_speed * 0.45
        elif self.state == "PLAYING" and self.is_event_item:
            speed = base_speed * 0.65
        else:
            speed = base_speed
        self.belt_offset = (self.belt_offset + speed * dt) % 40

        if self.feedback_timer > 0:
            self.feedback_timer -= dt
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if self.swap_effect_timer > 0:
            self.swap_effect_timer -= dt

        # 投げた爆弾の放物線＆地面での爆発アニメーション更新
        ground_y = 485.0
        alive_bombs = []
        for b in self.thrown_bombs:
            if not b["exploded"]:
                b["x"] += b["vx"] * dt
                b["y"] += b["vy"] * dt
                b["vy"] += 1100.0 * dt
                if b["y"] >= ground_y:
                    b["y"] = ground_y
                    b["exploded"] = True
                    b["boom_timer"] = 0.65 if b["drop_heal"] else 0.4
                    if b["drop_heal"] and self.state == "PLAYING":
                        if self.life < MAX_LIFE:
                            self.life += 1
                            self.feedback_text = "ラッキー！ 爆弾から回復出現！ ライフ+1！"
                        else:
                            self.score += 15
                            self.feedback_text = "ラッキー！ 爆弾から回復出現！ +15点！"
                        self.feedback_color = PINK
                        self.feedback_timer = 0.9
                alive_bombs.append(b)
            else:
                b["boom_timer"] -= dt
                if b["boom_timer"] > 0:
                    alive_bombs.append(b)
        self.thrown_bombs = alive_bombs

        if self.state == "PLAYING":
            if self.slow_timer > 0:
                self.slow_timer = max(0.0, self.slow_timer - dt)
            if self.reverse_timer > 0:
                self.reverse_timer = max(0.0, self.reverse_timer - dt)

            if self.bug_timer > 0:
                self.bug_timer -= dt
                if self.bug_timer <= 0:
                    self.bug_active = False
                    self.bug_sad = False

            if self.angel_timer > 0:
                self.angel_timer -= dt
                if self.angel_timer <= 0:
                    self.angel_active = False

            # お邪魔虫がアイテムが18%ほど進んだところで早めに変身させる（演出はそのまま！）
            if self.bug_pending_swap and not self.bug_swap_done:
                progress = 1.0 - max(0.0, self.timer / self.time_limit)
                if progress >= 0.18:
                    pool = [k for k in ("BLUE_BALL", "RED_BALL", "SQUARE", "MYSTERY", "BOMB") if k != self.current_item.kind]
                    new_kind = random.choice(pool)
                    self.current_item = Item(new_kind)
                    self.bug_swap_done = True
                    self.swap_effect_timer = 0.45
                    self.feedback_text = "お邪魔虫が変えた！"
                    self.feedback_color = YELLOW
                    self.feedback_timer = 0.65

            self.timer -= dt
            if self.timer <= 0:
                if self.current_item.kind == "BOMB":
                    points = 10 if self.is_reversed else 5
                    self.score += points
                    self.combo += 1
                    self.cleared_count += 1
                    self.feedback_text = f"スルー成功！ +{points}点！"
                    self.feedback_color = GREEN
                    self.feedback_timer = 0.55
                    self._advance_item()
                elif self.current_item.kind == "HEAL":
                    self.feedback_text = "回復アイテムが流れた…"
                    self.feedback_color = GRAY
                    self.feedback_timer = 0.5
                    self._advance_item()
                else:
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


def draw_bug(screen, x, y, font_sm, is_sad=False):
    if is_sad:
        # しょんぼりして帰るときの演出（少し下にさがって色もくすむ＋たれ目＆汗）
        y = y + 22
        pygame.draw.ellipse(screen, (65, 35, 85), (x - 24, y - 16, 48, 34))
        pygame.draw.ellipse(screen, (150, 110, 180), (x - 24, y - 16, 48, 34), width=2)
        # 垂れ下がった触角
        pygame.draw.line(screen, GRAY, (x - 10, y - 14), (x - 22, y - 6), 3)
        pygame.draw.line(screen, GRAY, (x + 10, y - 14), (x + 22, y - 6), 3)
        # しょんぼり目（ハの字）
        pygame.draw.line(screen, CYAN, (x - 14, y + 2), (x - 6, y - 4), 3)
        pygame.draw.line(screen, CYAN, (x + 14, y + 2), (x + 6, y - 4), 3)
        # 汗マーク（水色）
        pygame.draw.circle(screen, CYAN, (x + 22, y - 12), 4)
        lbl = font_sm.render("しょんぼり…", True, CYAN)
        screen.blit(lbl, lbl.get_rect(center=(x, y - 34)))
    else:
        pygame.draw.ellipse(screen, (90, 20, 110), (x - 26, y - 20, 52, 40))
        pygame.draw.ellipse(screen, ORANGE, (x - 26, y - 20, 52, 40), width=3)
        pygame.draw.line(screen, YELLOW, (x - 10, y - 18), (x - 18, y - 34), 3)
        pygame.draw.line(screen, YELLOW, (x + 10, y - 18), (x + 18, y - 34), 3)
        pygame.draw.circle(screen, YELLOW, (x - 10, y - 4), 6)
        pygame.draw.circle(screen, YELLOW, (x + 10, y - 4), 6)
        pygame.draw.circle(screen, BLACK, (x - 10, y - 4), 3)
        pygame.draw.circle(screen, BLACK, (x + 10, y - 4), 3)
        lbl = font_sm.render("お邪魔虫!", True, YELLOW)
        screen.blit(lbl, lbl.get_rect(center=(x, y - 48)))


def draw_angel(screen, x, y, font_sm):
    pygame.draw.ellipse(screen, WHITE, (x - 42, y - 16, 26, 16))
    pygame.draw.ellipse(screen, WHITE, (x + 16, y - 16, 26, 16))
    pygame.draw.circle(screen, (255, 240, 220), (x, y), 22)
    pygame.draw.ellipse(screen, YELLOW, (x - 16, y - 34, 32, 10), width=3)
    pygame.draw.circle(screen, BLACK, (x - 7, y - 3), 3)
    pygame.draw.circle(screen, BLACK, (x + 7, y - 3), 3)
    lbl = font_sm.render("天使!", True, PINK)
    screen.blit(lbl, lbl.get_rect(center=(x, y - 50)))


def draw_thrown_bombs(screen, game, font_sm):
    """横に投げられた爆弾と地面の爆発エフェクトを描画する"""
    for b in game.thrown_bombs:
        bx, by = int(b["x"]), int(b["y"])
        if not b["exploded"]:
            pygame.draw.circle(screen, (28, 28, 32), (bx, by), 22)
            pygame.draw.circle(screen, RED, (bx, by), 22, width=3)
            pygame.draw.circle(screen, YELLOW, (bx + 10, by - 22), 5)
        else:
            max_t = 0.65 if b["drop_heal"] else 0.4
            p = 1.0 - max(0.0, b["boom_timer"] / max_t)
            r_outer = int(20 + p * 50)
            r_inner = int(12 + p * 30)
            pygame.draw.circle(screen, ORANGE, (bx, by), r_outer)
            pygame.draw.circle(screen, YELLOW, (bx, by), r_inner)
            if b["drop_heal"]:
                hy = int(by - 20 - p * 45)
                draw_heart(screen, bx, hy, 36, PINK)
                lbl = font_sm.render("ラッキー!", True, YELLOW)
                screen.blit(lbl, lbl.get_rect(center=(bx, hy - 28)))


def draw_background_and_conveyor(screen, game, font_sm):
    cx = WIDTH // 2

    if game.flash_timer > 0:
        screen.fill((110, 25, 35))
    elif game.state == "PLAYING" and game.is_reversed:
        screen.fill((62, 18, 78))
    else:
        screen.fill(BG_DARK)

    if game.state == "PLAYING" and game.is_reversed:
        wm_col = (120, 50, 145)
        wm_surf = font_sm.render("※ 上下左右 反転中 ※", True, wm_col)
        screen.blit(wm_surf, wm_surf.get_rect(center=(125, 220)))
        screen.blit(wm_surf, wm_surf.get_rect(center=(WIDTH - 125, 220)))

        arrow_surf = font_sm.render("⇄  ⇅  REVERSE  ⇅  ⇄", True, PURPLE)
        screen.blit(arrow_surf, arrow_surf.get_rect(center=(cx, 310)))

    if game.state == "PLAYING":
        if game.is_reversed:
            is_ending = game.reverse_timer <= 1.5
            blink_on = (int(game.reverse_timer * 8) % 2 == 0)
            if not is_ending or blink_on:
                border_col = YELLOW if is_ending else PURPLE
                pygame.draw.rect(screen, border_col, (4, 4, WIDTH - 8, HEIGHT - 8), width=10)
        elif game.is_slowed:
            is_ending = game.slow_timer <= 1.5
            blink_on = (int(game.slow_timer * 8) % 2 == 0)
            if not is_ending or blink_on:
                border_col = YELLOW if is_ending else CYAN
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
    belt_bg = (78, 52, 92) if (game.state == "PLAYING" and game.is_reversed) else BELT_COLOR
    belt_ln = (135, 80, 165) if (game.state == "PLAYING" and game.is_reversed) else BELT_LINE
    pygame.draw.polygon(screen, belt_bg, belt_points)
    pygame.draw.polygon(screen, (90, 85, 80), belt_points, width=4)

    steps = 10
    for i in range(steps):
        t = ((i * 40 + game.belt_offset) % 400) / 400.0
        p = t * t
        y = int(110 + p * (490 - 110))
        half_w = int(55 + p * (150 - 55))
        pygame.draw.line(screen, belt_ln, (cx - half_w, y), (cx + half_w, y), 3)

    pygame.draw.line(screen, YELLOW, (cx - 140, 420), (cx + 140, 420), 4)

    if game.state == "PLAYING" and game.bug_active:
        draw_bug(screen, cx + game.bug_side * 165, 240, font_sm, is_sad=game.bug_sad)

    if game.state == "PLAYING" and game.angel_active:
        draw_angel(screen, cx + game.angel_side * 165, 185, font_sm)

    if game.state == "PLAYING" and game.swap_effect_timer > 0:
        pygame.draw.circle(screen, YELLOW, (cx, 250), int(75 * (1.2 - game.swap_effect_timer)), width=5)

    left_lbl = "← 赤"
    right_lbl = "青 →"
    up_lbl = "↑ 四角（回避）"
    down_lbl = "↓ ▲特殊 / 回復"

    pygame.draw.rect(screen, DARK_GRAY, (40, 350, 170, 110), border_radius=10)
    pygame.draw.rect(screen, RED, (40, 350, 170, 110), width=4, border_radius=10)
    t = font_sm.render(left_lbl, True, RED)
    screen.blit(t, t.get_rect(center=(125, 405)))

    pygame.draw.rect(screen, DARK_GRAY, (WIDTH - 210, 350, 170, 110), border_radius=10)
    pygame.draw.rect(screen, BLUE, (WIDTH - 210, 350, 170, 110), width=4, border_radius=10)
    t = font_sm.render(right_lbl, True, BLUE)
    screen.blit(t, t.get_rect(center=(WIDTH - 125, 405)))

    u_t = font_sm.render(up_lbl, True, ORANGE)
    screen.blit(u_t, u_t.get_rect(center=(cx, 90)))
    d_t = font_sm.render(down_lbl, True, PURPLE)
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
    elif item.kind == "MYSTERY":
        pts = [
            (cx, cy - int(48 * scale)),
            (cx - int(50 * scale), cy + int(36 * scale)),
            (cx + int(50 * scale), cy + int(36 * scale)),
        ]
        pygame.draw.polygon(screen, PURPLE, pts)
        pygame.draw.polygon(screen, CYAN, pts, width=max(2, int(4 * scale)))
        if scale > 0.7:
            lbl = font_sm.render("？", True, YELLOW)
            screen.blit(lbl, lbl.get_rect(center=(cx, cy + int(10 * scale))))
    elif item.kind == "BOMB":
        pygame.draw.circle(screen, (28, 28, 32), (cx, cy + int(4 * scale)), r)
        pygame.draw.circle(screen, RED, (cx, cy + int(4 * scale)), r, width=max(2, int(3 * scale)))
        pygame.draw.line(screen, ORANGE, (cx, cy - r + 4), (cx + int(14 * scale), cy - r - int(16 * scale)), max(2, int(4 * scale)))
        pygame.draw.circle(screen, YELLOW, (cx + int(14 * scale), cy - r - int(16 * scale)), max(3, int(7 * scale)))
        if scale > 0.7:
            lbl = font_sm.render("SPACE!", True, YELLOW)
            screen.blit(lbl, lbl.get_rect(center=(cx, cy + int(4 * scale))))
    elif item.kind == "HEAL":
        draw_heart(screen, cx, cy, int(68 * scale), PINK)
        if scale > 0.7:
            lbl = font_sm.render("回復↓", True, WHITE)
            screen.blit(lbl, lbl.get_rect(center=(cx, cy + int(2 * scale))))

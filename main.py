import sys
import pygame
from settings import (
    WIDTH, HEIGHT, FPS, WHITE, BLACK, GRAY, DARK_GRAY,
    BLUE, RED, GREEN, YELLOW, PURPLE, ORANGE,
    MAX_LIFE, QUESTION_TIME_LIMIT
)
from sorter_game import SorterGame


def draw_heart(screen, x, y, size, color):
    """ハートを図形で描画する関数"""
    r = size // 4
    pygame.draw.circle(screen, color, (x - r, y - r // 2), r)
    pygame.draw.circle(screen, color, (x + r, y - r // 2), r)
    points = [
        (x - r * 2, y - r // 4),
        (x + r * 2, y - r // 4),
        (x, y + size // 2)
    ]
    pygame.draw.polygon(screen, color, points)


def draw_rail(screen, is_reversed, font_md):
    """中央のレールと左右の仕分け先（赤・青）を描画"""
    cx = WIDTH // 2

    # 左右逆転中は左が青・右が赤に入れ替わる
    left_color = BLUE if is_reversed else RED
    right_color = RED if is_reversed else BLUE
    left_bg = (25, 40, 70) if is_reversed else (60, 25, 30)
    right_bg = (60, 25, 30) if is_reversed else (25, 40, 70)
    left_text = "<- BLUE" if is_reversed else "<- RED"
    right_text = "RED ->" if is_reversed else "BLUE ->"

    # 左レーン
    pygame.draw.rect(screen, left_bg, (40, 360, 190, 140), border_radius=12)
    pygame.draw.rect(screen, left_color, (40, 360, 190, 140), width=4, border_radius=12)
    left_lbl = font_md.render(left_text, True, left_color)
    screen.blit(left_lbl, left_lbl.get_rect(center=(135, 430)))

    # 右レーン
    pygame.draw.rect(screen, right_bg, (WIDTH - 230, 360, 190, 140), border_radius=12)
    pygame.draw.rect(screen, right_color, (WIDTH - 230, 360, 190, 140), width=4, border_radius=12)
    right_lbl = font_md.render(right_text, True, right_color)
    screen.blit(right_lbl, right_lbl.get_rect(center=(WIDTH - 135, 430)))

    # 中央のレール本体
    rail_x = cx - 75
    pygame.draw.rect(screen, DARK_GRAY, (rail_x, 110, 150, 360), border_radius=8)
    pygame.draw.line(screen, GRAY, (rail_x + 12, 110), (rail_x + 12, 470), 4)
    pygame.draw.line(screen, GRAY, (rail_x + 138, 110), (rail_x + 138, 470), 4)

    # 判定ライン
    pygame.draw.line(screen, YELLOW, (rail_x, 420), (rail_x + 150, 420), 4)


def draw_item(screen, item, cx, cy, font_sm):
    """流れてくる球体・ブロック・▲を描画"""
    if item.kind == "RED_BALL":
        pygame.draw.circle(screen, RED, (cx, cy), 38)
        pygame.draw.circle(screen, WHITE, (cx - 12, cy - 12), 10)
    elif item.kind == "BLUE_BALL":
        pygame.draw.circle(screen, BLUE, (cx, cy), 38)
        pygame.draw.circle(screen, WHITE, (cx - 12, cy - 12), 10)
    elif item.kind == "BLOCK_UP":
        # 下側をふさぐブロック -> 上(↑)で回避
        rect = pygame.Rect(cx - 58, cy - 28, 116, 56)
        pygame.draw.rect(screen, ORANGE, rect, border_radius=6)
        pygame.draw.rect(screen, WHITE, rect, width=3, border_radius=6)
        lbl = font_sm.render("UP!", True, BLACK)
        screen.blit(lbl, lbl.get_rect(center=(cx, cy)))
    elif item.kind == "BLOCK_DOWN":
        # 上側をふさぐブロック -> 下(↓)で回避
        rect = pygame.Rect(cx - 58, cy - 28, 116, 56)
        pygame.draw.rect(screen, GRAY, rect, border_radius=6)
        pygame.draw.rect(screen, WHITE, rect, width=3, border_radius=6)
        lbl = font_sm.render("DOWN!", True, BLACK)
        screen.blit(lbl, lbl.get_rect(center=(cx, cy)))
    elif item.kind == "REVERSE":
        # ▲（左右逆転）
        points = [(cx, cy - 42), (cx - 46, cy + 36), (cx + 46, cy + 36)]
        pygame.draw.polygon(screen, PURPLE, points)
        pygame.draw.polygon(screen, WHITE, points, width=3)
        lbl = font_sm.render("FLIP", True, WHITE)
        screen.blit(lbl, lbl.get_rect(center=(cx, cy + 12)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Rail Sorter Endless")
    clock = pygame.time.Clock()

    font_lg = pygame.font.SysFont(None, 72)
    font_md = pygame.font.SysFont(None, 40)
    font_sm = pygame.font.SysFont(None, 28)

    game = SorterGame(MAX_LIFE, QUESTION_TIME_LIMIT)

    while True:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if game.state == "TITLE" and event.key == pygame.K_SPACE:
                    game.start()
                elif game.state == "PLAYING":
                    game.handle_key(event.key)
                elif game.state == "GAMEOVER" and event.key == pygame.K_SPACE:
                    game.start()

        game.update(dt)

        # ダメージ時は赤フラッシュ、反転中はおしゃれな暗紫背景
        if game.damage_flash_timer > 0:
            screen.fill((120, 20, 30))
        elif game.state == "PLAYING" and game.is_reversed:
            screen.fill((35, 20, 50))
        else:
            screen.fill(BLACK)

        if game.state == "TITLE":
            title = font_lg.render("RAIL SORTER", True, WHITE)
            r1 = font_sm.render("RED / BLUE Ball  : Sort LEFT / RIGHT", True, WHITE)
            r2 = font_sm.render("ORANGE Block     : Press UP to dodge", True, ORANGE)
            r3 = font_sm.render("GRAY Block       : Press DOWN to dodge", True, GRAY)
            r4 = font_sm.render("PURPLE Triangle  : Press SPACE to FLIP L/R!", True, PURPLE)
            r5 = font_sm.render("3 HEARTS / 1.5s Time Limit per Item", True, YELLOW)
            best_txt = font_sm.render(f"BEST: {game.best_count}", True, YELLOW)
            start = font_md.render("Press SPACE to Start", True, GREEN)

            screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))
            screen.blit(r1, r1.get_rect(center=(WIDTH // 2, 220)))
            screen.blit(r2, r2.get_rect(center=(WIDTH // 2, 260)))
            screen.blit(r3, r3.get_rect(center=(WIDTH // 2, 300)))
            screen.blit(r4, r4.get_rect(center=(WIDTH // 2, 340)))
            screen.blit(r5, r5.get_rect(center=(WIDTH // 2, 390)))
            screen.blit(best_txt, best_txt.get_rect(center=(WIDTH // 2, 435)))
            screen.blit(start, start.get_rect(center=(WIDTH // 2, 500)))

        elif game.state == "PLAYING":
            # レールと左右の仕分け先を描画
            draw_rail(screen, game.is_reversed, font_md)

            # 左上にカウント、右上にハート3つ
            count_txt = font_md.render(f"COUNT: {game.count}", True, WHITE)
            best_txt = font_sm.render(f"BEST: {game.best_count}", True, YELLOW)
            screen.blit(count_txt, (30, 20))
            screen.blit(best_txt, (30, 62))

            if game.is_reversed:
                rev_txt = font_md.render("REVERSED!", True, PURPLE)
                screen.blit(rev_txt, rev_txt.get_rect(center=(WIDTH // 2, 45)))

            for i in range(game.max_life):
                heart_color = RED if i < game.life else (70, 70, 80)
                draw_heart(screen, WIDTH - 140 + i * 48, 38, 30, heart_color)

            # 流れてくるアイテムを描画
            progress = 1.0 - max(0.0, game.timer / game.time_limit)
            item_y = int(145 + progress * (420 - 145))
            draw_item(screen, game.current_item, WIDTH // 2, item_y, font_sm)

            # 残り時間バー（下部）
            bar_width = 400
            bar_height = 14
            bar_x = (WIDTH - bar_width) // 2
            bar_y = 535
            ratio = max(0.0, game.timer / game.time_limit)
            bar_color = GREEN if ratio > 0.5 else (YELLOW if ratio > 0.25 else RED)
            pygame.draw.rect(screen, (60, 60, 70), (bar_x, bar_y, bar_width, bar_height))
            pygame.draw.rect(screen, bar_color, (bar_x, bar_y, int(bar_width * ratio), bar_height))

            # 正解・ダメージ表示
            if game.feedback_timer > 0:
                fb_color = GREEN if game.feedback in ("OK!", "FLIP!") else RED
                fb_txt = font_md.render(game.feedback, True, fb_color)
                screen.blit(fb_txt, fb_txt.get_rect(center=(WIDTH // 2, 495)))

        elif game.state == "GAMEOVER":
            res = font_lg.render("GAME OVER", True, RED)
            count_txt = font_lg.render(f"COUNT: {game.count}", True, WHITE)
            best_txt = font_md.render(f"BEST: {game.best_count}", True, YELLOW)
            retry = font_md.render("Press SPACE to Retry", True, GREEN)

            screen.blit(res, res.get_rect(center=(WIDTH // 2, 160)))
            screen.blit(count_txt, count_txt.get_rect(center=(WIDTH // 2, 270)))
            screen.blit(best_txt, best_txt.get_rect(center=(WIDTH // 2, 340)))
            screen.blit(retry, retry.get_rect(center=(WIDTH // 2, 450)))

        pygame.display.flip()


if __name__ == "__main__":
    main()

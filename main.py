import sys
import pygame
from settings import (
    WIDTH, HEIGHT, FPS, TIME_LIMIT, MAX_LIFE,
    WHITE, RED, BLUE, GREEN, YELLOW, PURPLE, GRAY
)
from sorter_game import (
    ToySorterGame, draw_background_and_conveyor, draw_item, draw_heart,
    CYAN, PINK, REVERSE_DURATION
)


def get_jp_font(size):
    """OSに応じた日本語フォントを自動取得（文字化け対策）"""
    candidates = [
        "meiryo", "yu gothic", "msgothic",         # Windows
        "hiragino sans", "hiragino kaku gothic",  # Mac
        "noto sans cjk jp", "ipagothic"           # Linux
    ]
    for name in candidates:
        matched = pygame.font.match_font(name)
        if matched:
            return pygame.font.Font(matched, size)
    return pygame.font.SysFont(None, size)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("おもちゃ廃棄場 仕分けゲーム")
    clock = pygame.time.Clock()

    font_lg = get_jp_font(48)
    font_md = get_jp_font(26)
    font_sm = get_jp_font(20)

    game = ToySorterGame()

    while True:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if game.state in ("TITLE", "GAMEOVER") and event.key == pygame.K_SPACE:
                    game.start()
                elif game.state == "PLAYING":
                    if event.key == pygame.K_SPACE:
                        game.activate_sp_slow()
                    else:
                        game.handle_key(event.key)

        game.update(dt)

        draw_background_and_conveyor(screen, game, font_sm)

        if game.state == "TITLE":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 185))
            screen.blit(overlay, (0, 0))

            title = font_lg.render("おもちゃ廃棄場 仕分けゲーム", True, YELLOW)
            lines = [
                ("青球：→ ／ 赤球：← ／ 四角・加速トゲ：↑回避", WHITE),
                ("紫の▲：↓で50%スロー(7秒) or 反転＆2倍(10秒)", PURPLE),
                ("バクダン：何も押さずにスルー！（押すと爆発）", YELLOW),
                ("天使のハート：↓で回収してライフ+1", PINK),
                ("SPACE：緊急スロー(5秒) ※20コンボで+1チャージ", CYAN),
                (f"ライフ {MAX_LIFE} ／ 通常5点（反転中10点）／ お邪魔虫あり", WHITE),
            ]
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 105)))
            for i, (txt, col) in enumerate(lines):
                surf = font_sm.render(txt, True, col)
                screen.blit(surf, surf.get_rect(center=(WIDTH // 2, 200 + i * 42)))

            start_txt = font_md.render("SPACEキーを押してスタート", True, GREEN)
            screen.blit(start_txt, start_txt.get_rect(center=(WIDTH // 2, 515)))

        elif game.state == "PLAYING":
            score_surf = font_md.render(f"スコア: {game.score}", True, WHITE)
            screen.blit(score_surf, (25, 18))

            sp_col = CYAN if game.sp_stock > 0 else GRAY
            sp_text = f"[SPACE] スロー x{game.sp_stock}"
            sp_surf = font_sm.render(sp_text, True, sp_col)
            screen.blit(sp_surf, (25, 50))
            if game.sp_stock < game.sp_max_stock:
                chg_surf = font_sm.render(f"チャージ: {game.sp_charge}/{game.sp_charge_need}", True, YELLOW)
                screen.blit(chg_surf, (25, 74))

            for i in range(MAX_LIFE):
                h_col = RED if i < game.life else (75, 70, 75)
                draw_heart(screen, WIDTH - 140 + i * 48, 40, 30, h_col)

            if game.is_reversed:
                is_ending = game.reverse_timer <= 1.5
                blink_on = (int(game.reverse_timer * 8) % 2 == 0)
                if not is_ending or blink_on:
                    col = YELLOW if is_ending else PURPLE
                    rev_surf = font_sm.render(f"反転＆2倍 残り {game.reverse_timer:.1f}秒", True, col)
                    screen.blit(rev_surf, rev_surf.get_rect(center=(WIDTH // 2, 24)))
                    rev_w = int(200 * (game.reverse_timer / REVERSE_DURATION))
                    pygame.draw.rect(screen, (50, 50, 55), (WIDTH // 2 - 100, 38, 200, 10), border_radius=5)
                    pygame.draw.rect(screen, col, (WIDTH // 2 - 100, 38, rev_w, 10), border_radius=5)

            if game.is_slowed:
                is_ending = game.slow_timer <= 1.5
                blink_on = (int(game.slow_timer * 8) % 2 == 0)
                if not is_ending or blink_on:
                    col = YELLOW if is_ending else CYAN
                    slow_w = int(200 * (game.slow_timer / game.slow_max_duration))
                    y_pos = 54 if game.is_reversed else 36
                    pygame.draw.rect(screen, (50, 50, 55), (WIDTH // 2 - 100, y_pos, 200, 10), border_radius=5)
                    pygame.draw.rect(screen, col, (WIDTH // 2 - 100, y_pos, slow_w, 10), border_radius=5)

            progress = 1.0 - max(0.0, game.timer / game.time_limit)
            next_y = int(130 + progress * 45)
            next_scale = 0.35 + progress * 0.15
            draw_item(screen, game.next_item, WIDTH // 2, next_y, next_scale, font_sm)

            curr_y = int(175 + (progress ** 1.4) * (415 - 175))
            curr_scale = 0.55 + progress * 0.60
            draw_item(screen, game.current_item, WIDTH // 2, curr_y, curr_scale, font_sm)

            bar_w, bar_h = 460, 14
            bar_x = (WIDTH - bar_w) // 2
            bar_y = 550
            ratio = max(0.0, game.timer / game.time_limit)
            bar_col = GREEN if ratio > 0.5 else (YELLOW if ratio > 0.25 else RED)
            pygame.draw.rect(screen, (55, 55, 60), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
            pygame.draw.rect(screen, bar_col, (bar_x, bar_y, int(bar_w * ratio), bar_h), border_radius=6)

            if game.feedback_timer > 0:
                fb = font_md.render(game.feedback_text, True, game.feedback_color)
                screen.blit(fb, fb.get_rect(center=(WIDTH // 2, 465)))

        elif game.state == "GAMEOVER":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 190))
            screen.blit(overlay, (0, 0))

            go = font_lg.render("ゲームオーバー", True, RED)
            sc = font_lg.render(f"スコア: {game.score}", True, WHITE)
            bs = font_md.render(f"ハイスコア: {game.best_score}", True, YELLOW)
            rt = font_md.render("SPACEキーでもう一度あそぶ", True, GREEN)

            screen.blit(go, go.get_rect(center=(WIDTH // 2, 170)))
            screen.blit(sc, sc.get_rect(center=(WIDTH // 2, 275)))
            screen.blit(bs, bs.get_rect(center=(WIDTH // 2, 345)))
            screen.blit(rt, rt.get_rect(center=(WIDTH // 2, 455)))

        pygame.display.flip()


if __name__ == "__main__":
    main()

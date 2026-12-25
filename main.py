import sys
import pygame
from settings import WIDTH, HEIGHT, FPS, TIME_LIMIT, BG_DARK, BG_REVERSED, WHITE, RED, BLUE, GREEN, YELLOW, ORANGE, PURPLE, GRAY, MAX_LIFE
from sorter_game import ToySorterGame, draw_background_and_conveyor, draw_item, draw_heart


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("TOY SCRAPYARD SORTER")
    clock = pygame.time.Clock()

    font_lg = pygame.font.SysFont(None, 68)
    font_md = pygame.font.SysFont(None, 38)
    font_sm = pygame.font.SysFont(None, 26)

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
                    game.handle_key(event.key)

        game.update(dt)

        # 背景とコンベアー描画
        draw_background_and_conveyor(screen, game, font_sm)

        if game.state == "TITLE":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 175))
            screen.blit(overlay, (0, 0))

            title = font_lg.render("TOY SCRAPYARD SORTER", True, YELLOW)
            lines = [
                ("BLUE Ball  : Press RIGHT (->)", BLUE),
                ("RED Ball   : Press LEFT (<-)", RED),
                ("GRAY Square: Press DOWN to DODGE", GRAY),
                ("GREEN Trash: Press UP to Trash", GREEN),
                ("PURPLE Tri : UP (Triggers 3-Turn FLIP!)", PURPLE),
                (f"{MAX_LIFE} LIVES / Max {TIME_LIMIT}s per item", WHITE),
            ]
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 130)))
            for i, (txt, col) in enumerate(lines):
                surf = font_sm.render(txt, True, col)
                screen.blit(surf, surf.get_rect(center=(WIDTH // 2, 220 + i * 38)))

            start_txt = font_md.render("Press SPACE to Start", True, GREEN)
            screen.blit(start_txt, start_txt.get_rect(center=(WIDTH // 2, 500)))

        elif game.state == "PLAYING":
            score_surf = font_md.render(f"SCORE: {game.score}", True, WHITE)
            screen.blit(score_surf, (25, 22))
            for i in range(MAX_LIFE):
                h_col = RED if i < game.life else (75, 70, 75)
                draw_heart(screen, WIDTH - 140 + i * 48, 40, 30, h_col)

            if game.is_reversed:
                rev_surf = font_md.render(f"REVERSED! ({game.reversed_count})", True, PURPLE)
                screen.blit(rev_surf, rev_surf.get_rect(center=(WIDTH // 2, 42)))

            # 次のアイテム（奥に小さく表示）
            progress = 1.0 - max(0.0, game.timer / game.time_limit)
            next_y = int(130 + progress * 45)
            next_scale = 0.35 + progress * 0.15
            draw_item(screen, game.next_item, WIDTH // 2, next_y, next_scale, font_sm)

            # 現在のアイテム（手前に迫ってくる）
            curr_y = int(175 + (progress ** 1.4) * (415 - 175))
            curr_scale = 0.55 + progress * 0.60
            draw_item(screen, game.current_item, WIDTH // 2, curr_y, curr_scale, font_sm)

            # 制限時間バー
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
            overlay.fill((0, 0, 0, 185))
            screen.blit(overlay, (0, 0))

            go = font_lg.render("GAME OVER", True, RED)
            sc = font_lg.render(f"SCORE: {game.score}", True, WHITE)
            bs = font_md.render(f"BEST: {game.best_score}", True, YELLOW)
            rt = font_md.render("Press SPACE to Retry", True, GREEN)

            screen.blit(go, go.get_rect(center=(WIDTH // 2, 170)))
            screen.blit(sc, sc.get_rect(center=(WIDTH // 2, 275)))
            screen.blit(bs, bs.get_rect(center=(WIDTH // 2, 345)))
            screen.blit(rt, rt.get_rect(center=(WIDTH // 2, 455)))

        pygame.display.flip()


if __name__ == "__main__":
    main()

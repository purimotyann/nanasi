import sys
import pygame
from settings import (
    WIDTH, HEIGHT, FPS, TIME_LIMIT, MAX_LIFE,
    WHITE, RED, BLUE, GREEN, YELLOW, PURPLE, GRAY
)
from sorter_game import (
    ToySorterGame, draw_background_and_conveyor, draw_item, draw_heart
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
    font_md = get_jp_font(28)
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
                    game.handle_key(event.key)

        game.update(dt)

        draw_background_and_conveyor(screen, game, font_sm)

        if game.state == "TITLE":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 185))
            screen.blit(overlay, (0, 0))

            title = font_lg.render("おもちゃ廃棄場 仕分けゲーム", True, YELLOW)
            lines = [
                ("青い球体   ：右矢印キー（→）で右へ仕分け", BLUE),
                ("赤い球体   ：左矢印キー（←）で左へ仕分け", RED),
                ("四角形     ：下矢印キー（↓）で回避", GRAY),
                ("緑のゴミ   ：上矢印キー（↑）でゴミ箱へ", GREEN),
                ("紫の三角形 ：上（↑）※3問あいだ上下左右が反転！", PURPLE),
                (f"ライフ {MAX_LIFE} ／ 1つあたり最大 {TIME_LIMIT} 秒", WHITE),
            ]
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))
            for i, (txt, col) in enumerate(lines):
                surf = font_sm.render(txt, True, col)
                screen.blit(surf, surf.get_rect(center=(WIDTH // 2, 220 + i * 38)))

            start_txt = font_md.render("SPACEキーを押してスタート", True, GREEN)
            screen.blit(start_txt, start_txt.get_rect(center=(WIDTH // 2, 500)))

        elif game.state == "PLAYING":
            score_surf = font_md.render(f"スコア: {game.score}", True, WHITE)
            screen.blit(score_surf, (25, 20))
            for i in range(MAX_LIFE):
                h_col = RED if i < game.life else (75, 70, 75)
                draw_heart(screen, WIDTH - 140 + i * 48, 40, 30, h_col)

            if game.is_reversed:
                rev_surf = font_md.render(f"操作反転中！ あと {game.reversed_count} 問", True, PURPLE)
                screen.blit(rev_surf, rev_surf.get_rect(center=(WIDTH // 2, 42)))

            # 次のアイテム（奥）
            progress = 1.0 - max(0.0, game.timer / game.time_limit)
            next_y = int(130 + progress * 45)
            next_scale = 0.35 + progress * 0.15
            draw_item(screen, game.next_item, WIDTH // 2, next_y, next_scale, font_sm)

            # 現在のアイテム（手前）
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

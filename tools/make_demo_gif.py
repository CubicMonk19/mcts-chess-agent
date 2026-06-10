"""Render a headless Random-vs-MCTS game to demo.gif (no display needed).

Usage:
    python tools/make_demo_gif.py [--sims 30] [--plies 24] [--out demo.gif]
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from board import RawChessBoard, BOARD_SIZE  # noqa: E402
from agent import RandomChessAgent, MonteCarloChessAgent  # noqa: E402

SQ = 60
LIGHT, DARK = (238, 238, 210), (118, 150, 86)
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def load_piece_images():
    imgs = {}
    for code in ["bk", "bq", "br", "bb", "bn", "bp", "wk", "wq", "wr", "wb", "wn", "wp"]:
        img = Image.open(os.path.join(ASSETS, code + ".png")).convert("RGBA")
        img.thumbnail((SQ - 8, SQ - 8), Image.LANCZOS)
        imgs[code] = img
    return imgs


def render(board, imgs, last_move=None):
    frame = Image.new("RGB", (SQ * BOARD_SIZE, SQ * BOARD_SIZE))
    draw = ImageDraw.Draw(frame)
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            colour = LIGHT if (r + c) % 2 == 0 else DARK
            draw.rectangle([c * SQ, r * SQ, (c + 1) * SQ, (r + 1) * SQ], fill=colour)
    if last_move:
        sr, sc, dr, dc = last_move
        for (r, c) in [(sr, sc), (dr, dc)]:
            draw.rectangle([c * SQ, r * SQ, (c + 1) * SQ - 1, (r + 1) * SQ - 1],
                           outline=(246, 200, 60), width=4)
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            p = board.board[r][c]
            if p:
                # uppercase = black (top of board), lowercase = white
                code = ("b" if p.isupper() else "w") + p.lower()
                img = imgs[code]
                x = c * SQ + (SQ - img.width) // 2
                y = r * SQ + (SQ - img.height) // 2
                frame.paste(img, (x, y), img)
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=30)
    ap.add_argument("--plies", type=int, default=24)
    ap.add_argument("--out", default="demo.gif")
    args = ap.parse_args()

    rb = RawChessBoard()
    back_rank = ["R", "N", "B", "Q", "K", "B", "N", "R"]
    for i in range(BOARD_SIZE):
        rb.board[0][i] = back_rank[i]
        rb.board[BOARD_SIZE - 1][i] = back_rank[i].lower()
        rb.board[1][i] = "P"
        rb.board[6][i] = "p"

    white = RandomChessAgent("white")
    black = MonteCarloChessAgent("black", opponent=white, num_simulations=args.sims)
    imgs = load_piece_images()

    frames = [render(rb, imgs)]
    colour = "white"
    for ply in range(args.plies):
        if rb.is_terminal(colour):
            break
        agent = white if colour == "white" else black
        mv = agent.get_next_move(rb)
        rb.move_piece(colour, *mv)
        frames.append(render(rb, imgs, last_move=mv))
        print(f"ply {ply + 1}: {colour} {mv}")
        loser = rb.find_king_in_checkmate()
        if loser:
            print(loser, "is checkmated")
            break
        colour = "black" if colour == "white" else "white"

    durations = [1200] + [700] * (len(frames) - 2) + [2000]
    frames[0].save(args.out, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0)
    print(f"wrote {args.out} ({len(frames)} frames)")


if __name__ == "__main__":
    main()

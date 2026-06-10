import argparse
import sys
import time
import tkinter as tk

from agent import MonteCarloChessAgent, RandomChessAgent
from board import ChessBoardGUI, RawChessBoard, MAX_NUM_PLY


def play_game(first_color_to_move, board, agent1, agent2, game_root, move_delay):
    num_of_plys_so_far = 0
    agents = [agent1, agent2]

    current_color_to_play = None
    current_idx_agent_to_play = None

    # first move
    for agent_idx in range(len(agents)):
        agent = agents[agent_idx]
        if agent.color == first_color_to_move:
            current_idx_agent_to_play = agent_idx

            src_row, src_col, dest_row, dest_col = agent.get_next_move(board, is_init=True)
            board.move_piece(agent.color, src_row, src_col, dest_row, dest_col)

            current_idx_agent_to_play = 1 - current_idx_agent_to_play
            current_color_to_play = 'black' if agent.color == 'white' else 'white'
            num_of_plys_so_far += 1
            print("Move {0} made".format(num_of_plys_so_far))
            break

    # refresh game view
    game_root.update()

    # rest of the game moves
    while not board.uboard.is_terminal(current_color_to_play) and num_of_plys_so_far <= MAX_NUM_PLY:
        current_agent_to_play = agents[current_idx_agent_to_play]
        current_idx_agent_to_play = 1 - current_idx_agent_to_play

        src_row, src_col, dest_row, dest_col = current_agent_to_play.get_next_move(board)
        board.move_piece(current_agent_to_play.color, src_row, src_col, dest_row, dest_col)
        game_root.update()
        time.sleep(move_delay)
        num_of_plys_so_far += 1

        print("Move {0} made".format(num_of_plys_so_far))

        checkmate_status = board.uboard.find_king_in_checkmate()
        if checkmate_status:
            print(checkmate_status, 'lost')
            sys.exit(0)

    print('Game over. Winner to be determined by material')


def main():
    parser = argparse.ArgumentParser(description="Random agent (white) vs MCTS agent (black).")
    parser.add_argument("--delay", type=float, default=1.0,
                        help="Seconds to pause between moves so the game is watchable (default: 1.0)")
    parser.add_argument("--sims", type=int, default=200,
                        help="MCTS simulations per move for the black agent (default: 200)")
    args = parser.parse_args()

    root = tk.Tk()
    root.title("MCTS Chess")

    rboard = RawChessBoard()
    board = ChessBoardGUI(root, rboard)

    curr_color_to_move = 'white'
    agent1 = RandomChessAgent(curr_color_to_move)  # random agent plays first
    agent2 = MonteCarloChessAgent('black', opponent=agent1, num_simulations=args.sims)

    # start playing after 1 second
    root.after(1000, play_game, curr_color_to_move, board, agent1, agent2, root, args.delay)

    root.mainloop()


if __name__ == "__main__":
    main()

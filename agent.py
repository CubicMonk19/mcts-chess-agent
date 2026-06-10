from random import choice
from board import RawChessBoard, ChessBoardGUI, MAX_NUM_PLY
import copy
import math

# Helper that will deep-copy a RawChessBoard (board list must be copied row-by-row)
def clone_raw_board(raw_board):
    """Return an independent RawChessBoard with the same state."""
    board_copy = [row[:] for row in raw_board.board]
    new_rb = RawChessBoard(board_copy, raw_board.number_of_total_moves, raw_board.game_status)
    new_rb.number_of_total_moves = raw_board.number_of_total_moves
    return new_rb

# Helper that will flatten get_playable_moves output into a list of (sr,sc,dr,dc)
def flatten_moves(playable_moves):
    """will convert the get_playable_moves result to a flat list of move tuples."""
    flat = []
    for record in playable_moves:
        src_row, src_col = record['row'], record['col']
        for (dest_row, dest_col) in record['moves']:
            flat.append((src_row, src_col, dest_row, dest_col))
    return flat



# random agent
class RandomChessAgent(object):
    def __init__(self, color):
        self.color = color

    def get_next_move(self, board, is_init=False):
        """selects a uniformly random legal move."""
        # board can be ChessBoardGUI or RawChessBoard
        raw = board.uboard if isinstance(board, ChessBoardGUI) else board
        playable = raw.get_playable_moves(self.color)
        flat = flatten_moves(playable)
        if not flat:
            return 0, 0, 0, 0
        src_row, src_col, dest_row, dest_col = choice(flat)
        return src_row, src_col, dest_row, dest_col

# MCTS Node
class MCTSNode:
    def __init__(self, raw_board, color_to_move, parent=None, move=None):
        """
        raw_board    : RawChessBoard state at this node
        color_to_move: whose turn it is AT this node (the player who will move)
        parent       : parent MCTSNode
        move         : (src_row, src_col, dest_row, dest_col) that led here
        """
        self.raw_board = raw_board
        self.color_to_move = color_to_move
        self.parent = parent
        self.move = move

        self.wins = 0       # wins for black(the MCTS agent)
        self.visits = 0

        self.children = []
        self.untried_moves = flatten_moves(raw_board.get_playable_moves(color_to_move))

    def is_fully_expanded(self):
        return len(self.untried_moves) == 0

    def is_terminal(self):
        return self.raw_board.is_terminal(self.color_to_move)

    def ucb1(self, c=1.41):
        if self.visits == 0:
            return float('inf')
        return (self.wins / self.visits) + c * math.sqrt(math.log(self.parent.visits) / self.visits)

    def best_child(self, c=1.41):
        return max(self.children, key=lambda ch: ch.ucb1(c))

    def expand(self):
        """Pop one untried move, create a child node, and return it."""
        move = self.untried_moves.pop()
        src_row, src_col, dest_row, dest_col = move

        new_rb = clone_raw_board(self.raw_board)
        new_rb.move_piece(self.color_to_move, src_row, src_col, dest_row, dest_col)

        next_color = 'white' if self.color_to_move == 'black' else 'black'
        child = MCTSNode(new_rb, next_color, parent=self, move=move)
        self.children.append(child)
        return child

# Monte Carlo Tree Search Agent
class MonteCarloChessAgent(object):
    def __init__(self, color, opponent, num_simulations=200):
        self.color = color          # 'black'
        self.opponent = opponent
        self.num_simulations = num_simulations

    # Public interface
    def get_next_move(self, board, is_init=False):
        raw = board.uboard if isinstance(board, ChessBoardGUI) else board
        root = MCTSNode(clone_raw_board(raw), self.color)

        for _ in range(self.num_simulations):
            node = self._select(root)
            if not node.is_terminal():
                node = node.expand()
            result = self._rollout(node)
            self._backpropagate(node, result)

        if not root.children:
            # fallback: random
            moves = flatten_moves(raw.get_playable_moves(self.color))
            if not moves:
                return 0, 0, 0, 0
            return choice(moves)

        best = max(root.children, key=lambda ch: ch.visits)
        return best.move

    # MCTS phases
    def _select(self, node):
        """traverse the tree using UCB1 until a node that is not fully expanded
        or is_terminal is reached."""
        while not node.is_terminal():
            if not node.is_fully_expanded():
                return node
            node = node.best_child(c=1.41)
        return node

    def _rollout(self, node):
        """
        simulate a game from this node to a terminal state.
        Black uses the priority ordering: captures > check-giving > random.
        White plays randomly.
        Returns 1 if black wins, 0 otherwise.
        """
        sim_board = clone_raw_board(node.raw_board)
        current_color = node.color_to_move
        plies_played = 0

        while not sim_board.is_terminal(current_color):
            if sim_board.number_of_total_moves >= MAX_NUM_PLY or plies_played >= MAX_NUM_PLY:
                return 0  # this means black failed to win within the limit

            playable = sim_board.get_playable_moves(current_color)
            flat = flatten_moves(playable)
            if not flat:
                break

            if current_color == 'black':
                move = self._prioritised_move(sim_board, flat)
            else:
                move = choice(flat)

            src_row, src_col, dest_row, dest_col = move
            sim_board.move_piece(current_color, src_row, src_col, dest_row, dest_col)

            # check if white king was checkmated after black's move
            if current_color == 'black':
                if sim_board.is_king_in_checkmate('white'):
                    return 1  # this means black wins

            current_color = 'white' if current_color == 'black' else 'black'
            plies_played += 1

        return 0  # no checkmate was achieved within the limit

    def _backpropagate(self, node, result):
        """Walk up the tree updating visit counts and win counts."""
        while node is not None:
            node.visits += 1
            node.wins += result
            node = node.parent

    # rollout helper that has the prioritised move selection for black
    def _prioritised_move(self, raw_board, flat_moves):
        """
        Priority order for Black's rollout moves:
          1. Capture moves
          2. Check-giving moves
          3. Random moves
        """
        captures = []
        checks = []

        for move in flat_moves:
            src_row, src_col, dest_row, dest_col = move
            if raw_board.is_capture(src_row, src_col, dest_row, dest_col):
                captures.append(move)
            elif raw_board.gives_check(src_row, src_col, dest_row, dest_col, 'white'):
                checks.append(move)

        if captures:
            return choice(captures)
        if checks:
            return choice(checks)
        return choice(flat_moves)

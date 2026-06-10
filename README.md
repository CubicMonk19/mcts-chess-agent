# mcts-chess-agent

**A from-scratch chess engine and Monte Carlo Tree Search agent in pure Python, with a Tkinter GUI that lets you watch the agents play.**

![Two agents playing](demo.gif)

*Black (MCTS) vs White (random agent). Yellow squares mark the last move.*

No chess libraries, no ML frameworks — the board representation, move generation, check/checkmate detection, and the full MCTS loop (selection, expansion, rollout, backpropagation) are all implemented from scratch using only the Python standard library.

## Quick start

Requires Python 3.8+ with Tk (bundled with most Python installs).

```bash
python main.py                      # watch random (white) vs MCTS (black)
python main.py --delay 0.5          # faster playback
python main.py --sims 500           # stronger (slower) MCTS agent
```

To regenerate the demo GIF headlessly (requires `pip install pillow`):

```bash
python tools/make_demo_gif.py --sims 30 --plies 24
```

## How it works

**`board.py`** — `RawChessBoard` holds an 8×8 array (uppercase = black, lowercase = white) and implements per-piece move generation, check detection (is any opponent move targeting the king?), and checkmate detection (is the king in check with no escaping move?). `ChessBoardGUI` wraps it in a Tkinter canvas and renders the piece sprites in `assets/`.

**`agent.py`** — two agents share one interface (`get_next_move(board)`): `RandomChessAgent` picks a uniformly random legal move; `MonteCarloChessAgent` runs MCTS from the current position and plays the most-visited child of the root.

## MCTS design decisions

- **Selection — UCB1 with c = √2 (1.41).** Children are chosen by `wins/visits + c·√(ln(parent.visits)/visits)`, with unvisited children treated as infinite priority so every move gets simulated at least once before exploitation kicks in.
- **Iteration budget: 200 simulations per move** by default (`--sims`). Each simulation deep-copies the board, so the budget trades strength against move latency; 200 keeps moves in the low seconds on a laptop while still clearly outplaying the random opponent.
- **Rollout policy: prioritised, not purely random.** During rollouts the MCTS player picks *captures first, then check-giving moves, then random*; the opponent model plays uniformly random. This light heuristic dramatically increases the number of rollouts that reach a decisive result, giving the win statistics actual signal within a small budget.
- **100-ply cap as a pessimistic draw rule.** Rollouts (and games) terminate after `MAX_NUM_PLY = 100` plies. A rollout that hits the cap without checkmating scores **0** for the agent — undecided games are treated as losses, which biases the search toward lines that force mate quickly rather than shuffling pieces.
- **Backpropagation from a fixed perspective.** Rollout results are binary (1 = MCTS player checkmates, 0 = anything else) and propagated up the entire path, so node statistics consistently estimate the MCTS player's winning chances.
- **Final move choice: robust child.** After the simulation budget is spent, the agent plays the most-visited root child rather than the highest win-rate child — the standard "robust child" criterion, which is less noisy at small budgets.

## Scope and limitations

The engine implements the core movement and check/checkmate rules. By design it does **not** yet implement castling, en passant, pawn promotion, or threefold-repetition/stalemate draw detection — games that reach the ply cap are scored on material. These are the natural next features, along with move ordering in selection and a transposition table.

## Project structure

```
main.py                 # game loop + CLI (delay, simulation budget)
agent.py                # RandomChessAgent, MCTSNode, MonteCarloChessAgent
board.py                # RawChessBoard engine + Tkinter GUI
assets/                 # piece sprites
tools/make_demo_gif.py  # headless game renderer (PIL) used to make demo.gif
```

## Acknowledgements

AI tools were used for conceptual guidance on MCTS structure; the implementation is my own.

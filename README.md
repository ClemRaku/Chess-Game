# Python Chess

A complete two-player chess game in a single Python file, with a dark Tkinter UI.
No third-party packages and no chess engine/library are needed — only the Python
standard library.

## Run

```bash
python chess_game.py
```

Requires Python 3.9+ with Tkinter (included with the standard installers on
Windows and macOS; on Linux you may need `sudo apt install python3-tk`).
Tested on Python 3.14 / Windows 11.

## How to play

- White moves first. Click one of your pieces, then click a highlighted square.
- A small dot marks a normal move; a ring around a piece marks a capture.
- Promoting a pawn opens a dialog where you choose Queen, Rook, Bishop or Knight.
- The sidebar shows whose turn it is, check/game-over messages, captured pieces,
  material advantage, and the move list in standard algebraic notation.

### Controls

| Action | Control |
| --- | --- |
| Select / move a piece | Left click |
| Cancel selection | `Esc` |
| Undo last move | `Ctrl+Z` or **Undo** |
| New game | `Ctrl+N` or **New Game** |
| Swap board sides | **Flip Board** |

## Features

- Full legal move validation (you cannot leave your own king in check)
- Castling, en passant and pawn promotion (to any piece)
- Check, checkmate and stalemate detection
- Draws by the fifty-move rule, threefold repetition and insufficient material
- Legal-move markers, last-move highlight and red highlight on a checked king
- Captured-piece display and live material count
- Move history in standard algebraic notation, e.g. `1. e4 e5 2. Nf3 Nc6`
- Unlimited undo, new game and a flippable board
- Responsive board that scales with the window

## Notes

- This is a local, two-player "hot-seat" game: White and Black take turns on the
  same computer. There is no computer opponent.
- The move generator was verified with standard perft positions (starting
  position, Kiwipete, and four other rules-heavy test positions).

## Files

| File | Purpose |
| --- | --- |
| `chess_game.py` | Everything: rules engine (`ChessGame`) and Tkinter UI (`ChessApp`) |
| `README.md` | This file |

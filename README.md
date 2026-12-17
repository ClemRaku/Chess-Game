# Python Chess

## Requirements

To run `chess_game.py`, the computer needs:

- **Python 3.9 or newer** installed.
- **Tkinter** (Python's standard GUI library), which is included with the
  standard Python installers on Windows and macOS. On Linux, you may need to
  install it with:
  ```bash
  sudo apt install python3-tk
  ```
- Only the Python **standard library** is used. No third-party packages,
  chess libraries, or internet connection are required.
- A display/screen to show the game window.

Tested on Python 3.14 on Windows 11.

## How to Run

1. Make sure `chess_game.py` is on the computer (for example, in the same
   folder as this README).
2. Open a terminal or command prompt in the folder containing `chess_game.py`.
3. Run:

   ```bash
   python chess_game.py
   ```

   If `python` is not recognized, try:

   ```bash
   python3 chess_game.py
   ```

4. The chess window will open. Click a piece to select it, then click a
   highlighted square to move.

## How to Play Chess

This is a local two-player game: White and Black take turns on the same
computer. There is no computer opponent.

- **Objective:** checkmate the opponent's king. A king is in check when it is
  attacked; it is checkmate when it is in check and there is no legal move to
  escape.
- **Starting position:** White moves first. The board is set up in the standard
  starting position.
- **Moving a piece:** click one of your pieces to select it. Legal destination
  squares are marked:
  - A small dot marks a normal move.
  - A ring around a piece marks a capture.
- Click a highlighted square to move the selected piece there.
- **Piece movement:**
  - **Pawn:** moves one square forward (or two from its starting square),
    captures diagonally forward.
  - **Knight:** moves in an L-shape and can jump over other pieces.
  - **Bishop:** moves any number of squares diagonally.
  - **Rook:** moves any number of squares horizontally or vertically.
  - **Queen:** moves any number of squares horizontally, vertically, or
    diagonally.
  - **King:** moves one square in any direction.
- **Special moves:**
  - **Castling:** move the king two squares toward a rook.
  - **En passant:** a pawn can capture an opponent's pawn that has just moved
    two squares forward.
  - **Promotion:** a pawn reaching the last rank opens a dialog where you
    choose Queen, Rook, Bishop, or Knight.
- **Check:** you cannot make a move that leaves your own king in check. The
  checked king's square is highlighted in red.
- **Winning and draws:**
  - **Checkmate:** the player whose king is checkmated loses.
  - **Stalemate:** a player with no legal moves who is not in check — draw.
  - **Fifty-move rule:** 50 moves by each side without a pawn move or capture
    — draw.
  - **Threefold repetition:** the same position occurs three times — draw.
  - **Insufficient material:** neither side can possibly deliver checkmate —
    draw.

### Controls

| Action | Control |
| --- | --- |
| Select / move a piece | Left click |
| Cancel selection | `Esc` |
| Undo last move | `Ctrl+Z` or **Undo** |
| New game | `Ctrl+N` or **New Game** |
| Swap board sides | **Flip Board** |

### Sidebar

The sidebar shows whose turn it is, check/game-over messages, captured pieces,
material advantage, and the move list in standard algebraic notation
(for example `1. e4 e5 2. Nf3 Nc6`).

## Features

- Full legal move validation (you cannot leave your own king in check)
- Castling, en passant and pawn promotion (to any piece)
- Check, checkmate and stalemate detection
- Draws by the fifty-move rule, threefold repetition and insufficient material
- Legal-move markers, last-move highlight and red highlight on a checked king
- Captured-piece display and live material count
- Move history in standard algebraic notation
- Unlimited undo, new game and a flippable board
- Responsive board that scales with the window

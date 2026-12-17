"""Python Chess - a complete two-player chess game with a Tkinter UI.

Run with:
    python chess_game.py

Only the Python standard library is required. Click a piece to select it,
then click a highlighted square to move. The engine implements all standard
chess rules, including castling, en passant, promotion and draw detection.
"""

from __future__ import annotations

from dataclasses import dataclass
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox


# ---------------------------------------------------------------------------
# Chess engine
# ---------------------------------------------------------------------------

FILES = "abcdefgh"
START_BOARD = (
    "rnbqkbnr",
    "pppppppp",
    "........",
    "........",
    "........",
    "........",
    "PPPPPPPP",
    "RNBQKBNR",
)

KNIGHT_STEPS = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
KING_STEPS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
ROOK_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
BISHOP_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))

PIECE_VALUES = {"P": 1, "N": 3, "B": 3, "R": 5, "Q": 9, "K": 0}
PIECE_GLYPHS = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟"}


def piece_color(piece: str) -> str:
    """Return 'w' or 'b' for a non-empty piece character."""
    return "w" if piece.isupper() else "b"


def inside(r: int, c: int) -> bool:
    return 0 <= r < 8 and 0 <= c < 8


def square_name(r: int, c: int) -> str:
    return FILES[c] + str(8 - r)


@dataclass(frozen=True)
class Move:
    """A single chess move. Rows count from 0 (rank 8) to 7 (rank 1)."""

    from_r: int
    from_c: int
    to_r: int
    to_c: int
    promotion: str | None = None    # "Q", "R", "B" or "N"
    castle: str | None = None       # "K" for kingside, "Q" for queenside
    en_passant: bool = False


@dataclass
class HistoryEntry:
    """Snapshot of the game before a move, plus details about that move."""

    board: list[list[str]]
    turn: str
    castling: dict[str, bool]
    en_passant: tuple[int, int] | None
    halfmove_clock: int
    fullmove_number: int
    move: Move
    san: str
    captured: str | None


@dataclass(frozen=True)
class GameStatus:
    over: bool
    winner: str | None          # "w", "b" or None
    reason: str                 # "checkmate", "stalemate", "" ...
    in_check: bool


class ChessGame:
    """Two-player chess rules engine (no computer opponent)."""

    def __init__(self) -> None:
        self.reset()

    # ----- game setup ------------------------------------------------------

    def reset(self) -> None:
        self.board: list[list[str]] = [list(row) for row in START_BOARD]
        self.turn = "w"
        self.castling = {"wK": True, "wQ": True, "bK": True, "bQ": True}
        self.en_passant: tuple[int, int] | None = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self.history: list[HistoryEntry] = []
        self.position_counts: dict[tuple, int] = {self._position_key(): 1}

    @property
    def last_move(self) -> Move | None:
        return self.history[-1].move if self.history else None

    def king_square(self, color: str) -> tuple[int, int] | None:
        return self._find_king(self.board, color)

    # ----- move generation -------------------------------------------------

    def _add_pawn_moves(self, moves, fr, fc, tr, tc, promote):
        if promote:
            for piece in ("Q", "R", "B", "N"):
                moves.append(Move(fr, fc, tr, tc, promotion=piece))
        else:
            moves.append(Move(fr, fc, tr, tc))

    def _pseudo_moves(self, color: str) -> list[Move]:
        """All moves that follow piece movement rules (may leave king in check)."""
        board = self.board
        moves: list[Move] = []

        for r in range(8):
            for c in range(8):
                piece = board[r][c]
                if piece == "." or piece_color(piece) != color:
                    continue
                kind = piece.upper()

                if kind == "P":
                    step = -1 if color == "w" else 1
                    start_row = 6 if color == "w" else 1
                    promo_row = 0 if color == "w" else 7
                    nr = r + step
                    if inside(nr, c) and board[nr][c] == ".":
                        self._add_pawn_moves(moves, r, c, nr, c, nr == promo_row)
                        if r == start_row and board[r + 2 * step][c] == ".":
                            moves.append(Move(r, c, r + 2 * step, c))
                    for dc in (-1, 1):
                        nc = c + dc
                        if not inside(nr, nc):
                            continue
                        target = board[nr][nc]
                        if target != "." and piece_color(target) != color:
                            self._add_pawn_moves(moves, r, c, nr, nc, nr == promo_row)
                        elif self.en_passant == (nr, nc):
                            enemy_pawn = "p" if color == "w" else "P"
                            if board[r][nc] == enemy_pawn:
                                moves.append(Move(r, c, nr, nc, en_passant=True))

                elif kind == "N":
                    for dr, dc in KNIGHT_STEPS:
                        nr, nc = r + dr, c + dc
                        if inside(nr, nc):
                            target = board[nr][nc]
                            if target == "." or piece_color(target) != color:
                                moves.append(Move(r, c, nr, nc))

                elif kind in ("B", "R", "Q"):
                    if kind == "B":
                        directions = BISHOP_DIRS
                    elif kind == "R":
                        directions = ROOK_DIRS
                    else:
                        directions = ROOK_DIRS + BISHOP_DIRS
                    for dr, dc in directions:
                        nr, nc = r + dr, c + dc
                        while inside(nr, nc):
                            target = board[nr][nc]
                            if target == ".":
                                moves.append(Move(r, c, nr, nc))
                            else:
                                if piece_color(target) != color:
                                    moves.append(Move(r, c, nr, nc))
                                break
                            nr += dr
                            nc += dc

                elif kind == "K":
                    for dr, dc in KING_STEPS:
                        nr, nc = r + dr, c + dc
                        if inside(nr, nc):
                            target = board[nr][nc]
                            if target == "." or piece_color(target) != color:
                                moves.append(Move(r, c, nr, nc))

        self._add_castling_moves(color, moves)
        return moves

    def _add_castling_moves(self, color: str, moves: list[Move]) -> None:
        row = 7 if color == "w" else 0
        king = "K" if color == "w" else "k"
        rook = "R" if color == "w" else "r"
        enemy = "b" if color == "w" else "w"
        board = self.board

        if board[row][4] != king or self._attacked(board, row, 4, enemy):
            return

        kingside = color + "K"
        if (
            self.castling[kingside]
            and board[row][7] == rook
            and board[row][5] == "."
            and board[row][6] == "."
            and not self._attacked(board, row, 5, enemy)
            and not self._attacked(board, row, 6, enemy)
        ):
            moves.append(Move(row, 4, row, 6, castle="K"))

        queenside = color + "Q"
        if (
            self.castling[queenside]
            and board[row][0] == rook
            and board[row][1] == "."
            and board[row][2] == "."
            and board[row][3] == "."
            and not self._attacked(board, row, 3, enemy)
            and not self._attacked(board, row, 2, enemy)
        ):
            moves.append(Move(row, 4, row, 2, castle="Q"))

    @staticmethod
    def _find_king(board, color: str):
        king = "K" if color == "w" else "k"
        for r in range(8):
            for c in range(8):
                if board[r][c] == king:
                    return r, c
        return None

    @staticmethod
    def _attacked(board, r: int, c: int, by_color: str) -> bool:
        """Is square (r, c) attacked by any piece of by_color?"""
        # Pawns (a white pawn attacks diagonally upward, i.e. from row + 1).
        pawn = "P" if by_color == "w" else "p"
        pawn_row = r + 1 if by_color == "w" else r - 1
        if 0 <= pawn_row < 8:
            for pc in (c - 1, c + 1):
                if 0 <= pc < 8 and board[pawn_row][pc] == pawn:
                    return True

        # Knights and king.
        knight = "N" if by_color == "w" else "n"
        for dr, dc in KNIGHT_STEPS:
            nr, nc = r + dr, c + dc
            if inside(nr, nc) and board[nr][nc] == knight:
                return True
        king = "K" if by_color == "w" else "k"
        for dr, dc in KING_STEPS:
            nr, nc = r + dr, c + dc
            if inside(nr, nc) and board[nr][nc] == king:
                return True

        # Sliding pieces.
        rook = "R" if by_color == "w" else "r"
        bishop = "B" if by_color == "w" else "b"
        queen = "Q" if by_color == "w" else "q"

        for dr, dc in ROOK_DIRS:
            nr, nc = r + dr, c + dc
            while inside(nr, nc):
                p = board[nr][nc]
                if p != ".":
                    if p == rook or p == queen:
                        return True
                    break
                nr += dr
                nc += dc

        for dr, dc in BISHOP_DIRS:
            nr, nc = r + dr, c + dc
            while inside(nr, nc):
                p = board[nr][nc]
                if p != ".":
                    if p == bishop or p == queen:
                        return True
                    break
                nr += dr
                nc += dc
        return False

    @staticmethod
    def _apply_to_board(board, move: Move, color: str) -> None:
        """Apply a move to a board (used both for real moves and simulations)."""
        piece = board[move.from_r][move.from_c]
        board[move.from_r][move.from_c] = "."
        if move.en_passant:
            board[move.from_r][move.to_c] = "."
        if move.promotion:
            board[move.to_r][move.to_c] = (
                move.promotion if color == "w" else move.promotion.lower()
            )
        else:
            board[move.to_r][move.to_c] = piece

        if move.castle == "K":
            board[move.from_r][5] = board[move.from_r][7]
            board[move.from_r][7] = "."
        elif move.castle == "Q":
            board[move.from_r][3] = board[move.from_r][0]
            board[move.from_r][0] = "."

    def _in_check(self, color: str) -> bool:
        king = self._find_king(self.board, color)
        if king is None:
            return False
        enemy = "b" if color == "w" else "w"
        return self._attacked(self.board, king[0], king[1], enemy)

    def legal_moves(self) -> list[Move]:
        """Every legal move for the side to move."""
        color = self.turn
        enemy = "b" if color == "w" else "w"
        legal: list[Move] = []
        for move in self._pseudo_moves(color):
            test_board = [row[:] for row in self.board]
            self._apply_to_board(test_board, move, color)
            king = self._find_king(test_board, color)
            if king is None or not self._attacked(test_board, king[0], king[1], enemy):
                legal.append(move)
        return legal

    # ----- making and unmaking moves --------------------------------------

    def _san_for(self, move: Move, legal: list[Move]) -> str:
        """Standard Algebraic Notation (without the +/# suffix)."""
        board = self.board
        piece = board[move.from_r][move.from_c]
        kind = piece.upper()
        dest = square_name(move.to_r, move.to_c)

        if move.castle:
            return "O-O" if move.castle == "K" else "O-O-O"

        if kind == "P":
            capture = move.en_passant or board[move.to_r][move.to_c] != "."
            san = (FILES[move.from_c] + "x" if capture else "") + dest
            if move.promotion:
                san += "=" + move.promotion
            return san

        disambiguation = ""
        others = [
            m for m in legal
            if m != move
            and (m.to_r, m.to_c) == (move.to_r, move.to_c)
            and board[m.from_r][m.from_c] == piece
        ]
        if others:
            same_file = any(m.from_c == move.from_c for m in others)
            same_rank = any(m.from_r == move.from_r for m in others)
            if not same_file:
                disambiguation = FILES[move.from_c]
            elif not same_rank:
                disambiguation = str(8 - move.from_r)
            else:
                disambiguation = FILES[move.from_c] + str(8 - move.from_r)

        capture = board[move.to_r][move.to_c] != "."
        return kind + disambiguation + ("x" if capture else "") + dest

    def _position_key(self) -> tuple:
        """Key identifying a position for threefold-repetition detection."""
        ep = "-"
        if self.en_passant is not None:
            er, ec = self.en_passant
            pawn_row = er + 1 if self.turn == "w" else er - 1
            pawn = "P" if self.turn == "w" else "p"
            if 0 <= pawn_row < 8:
                for pc in (ec - 1, ec + 1):
                    if 0 <= pc < 8 and self.board[pawn_row][pc] == pawn:
                        ep = square_name(er, ec)
                        break
        rights = "".join(k for k in ("wK", "wQ", "bK", "bQ") if self.castling[k]) or "-"
        rows = "/".join("".join(row) for row in self.board)
        return rows, self.turn, rights, ep

    def make_move(self, move: Move) -> str:
        """Play a legal move, update the game state and return its SAN."""
        legal = self.legal_moves()
        if move not in legal:
            raise ValueError(f"Illegal move: {move}")

        color = self.turn
        enemy = "b" if color == "w" else "w"
        board = self.board
        piece = board[move.from_r][move.from_c]
        kind = piece.upper()
        san = self._san_for(move, legal)

        captured = None
        if move.en_passant:
            captured = board[move.from_r][move.to_c]
        elif board[move.to_r][move.to_c] != ".":
            captured = board[move.to_r][move.to_c]

        snapshot = HistoryEntry(
            board=[row[:] for row in board],
            turn=color,
            castling=dict(self.castling),
            en_passant=self.en_passant,
            halfmove_clock=self.halfmove_clock,
            fullmove_number=self.fullmove_number,
            move=move,
            san=san,
            captured=captured,
        )

        # Update castling rights: king moves, rook moves, or a rook is captured.
        if kind == "K":
            self.castling[color + "K"] = False
            self.castling[color + "Q"] = False
        elif kind == "R":
            self._revoke_rook_right(color, move.from_r, move.from_c)
        if captured is not None and captured.upper() == "R":
            enemy_color = "w" if captured.isupper() else "b"
            self._revoke_rook_right(enemy_color, move.to_r, move.to_c)

        self._apply_to_board(board, move, color)

        # En passant target is only available for the immediately following move.
        self.en_passant = None
        if kind == "P" and abs(move.to_r - move.from_r) == 2:
            self.en_passant = ((move.from_r + move.to_r) // 2, move.from_c)

        if kind == "P" or captured is not None:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1
        if color == "b":
            self.fullmove_number += 1
        self.turn = enemy

        key = self._position_key()
        self.position_counts[key] = self.position_counts.get(key, 0) + 1

        # Check/checkmate suffix in SAN.
        if self._in_check(enemy):
            san += "#" if not self.legal_moves() else "+"
        snapshot.san = san
        self.history.append(snapshot)
        return san

    def _revoke_rook_right(self, color: str, r: int, c: int) -> None:
        home_row = 7 if color == "w" else 0
        if r == home_row and c == 0:
            self.castling[color + "Q"] = False
        elif r == home_row and c == 7:
            self.castling[color + "K"] = False

    def undo(self) -> bool:
        """Take back the last move. Returns False if there is nothing to undo."""
        if not self.history:
            return False

        current_key = self._position_key()
        remaining = self.position_counts.get(current_key, 0) - 1
        if remaining > 0:
            self.position_counts[current_key] = remaining
        else:
            self.position_counts.pop(current_key, None)

        entry = self.history.pop()
        self.board = [row[:] for row in entry.board]
        self.turn = entry.turn
        self.castling = dict(entry.castling)
        self.en_passant = entry.en_passant
        self.halfmove_clock = entry.halfmove_clock
        self.fullmove_number = entry.fullmove_number
        return True

    # ----- game information ------------------------------------------------

    def captured_pieces(self, capturer: str) -> list[str]:
        """Pieces of the opposing color that `capturer` ('w' or 'b') has taken."""
        target = "b" if capturer == "w" else "w"
        order = "PNBRQK"
        pieces = [
            entry.captured
            for entry in self.history
            if entry.captured is not None and piece_color(entry.captured) == target
        ]
        return sorted(pieces, key=lambda p: order.index(p.upper()))

    def _insufficient_material(self) -> bool:
        """True when neither side can possibly deliver checkmate."""
        minors: list[str] = []
        bishop_colors: set[int] = set()
        for r in range(8):
            for c in range(8):
                piece = self.board[r][c]
                if piece == "." or piece.upper() == "K":
                    continue
                if piece.upper() in ("P", "R", "Q"):
                    return False
                if piece.upper() == "B":
                    bishop_colors.add((r + c) % 2)
                minors.append(piece)
        if not minors:
            return True
        if len(minors) == 1:
            return True
        # Only bishops left, all on the same color complex.
        return all(p.upper() == "B" for p in minors) and len(bishop_colors) == 1

    def status(self, legal_moves: list[Move] | None = None) -> GameStatus:
        """Current game state: ongoing, checkmate or one of the draw rules."""
        legal = self.legal_moves() if legal_moves is None else legal_moves
        checked = self._in_check(self.turn)

        if not legal:
            if checked:
                winner = "b" if self.turn == "w" else "w"
                return GameStatus(True, winner, "checkmate", True)
            return GameStatus(True, None, "stalemate", False)
        if self.halfmove_clock >= 100:
            return GameStatus(True, None, "fifty-move", checked)
        if self._insufficient_material():
            return GameStatus(True, None, "insufficient-material", checked)
        if any(count >= 3 for count in self.position_counts.values()):
            return GameStatus(True, None, "threefold-repetition", checked)
        return GameStatus(False, None, "", checked)

    def material_count(self, color: str) -> int:
        total = 0
        for row in self.board:
            for piece in row:
                if piece != "." and piece_color(piece) == color:
                    total += PIECE_VALUES[piece.upper()]
        return total


# ---------------------------------------------------------------------------
# Tkinter user interface
# ---------------------------------------------------------------------------

BG = "#151923"
SIDEBAR_BG = "#1c2230"
CARD = "#252d3d"
TEXT = "#eef1f7"
MUTED = "#8d98ad"
ACCENT = "#8fbd68"
ACCENT_HOVER = "#a1cf7a"
GOLD = "#f2c66d"
BTN_SECONDARY = "#2d3748"
BTN_SECONDARY_HOVER = "#3c485e"
BTN_DISABLED = "#222a38"
SQUARE_LIGHT = "#eeeed2"
SQUARE_DARK = "#769656"
LAST_LIGHT = "#f6f38c"
LAST_DARK = "#b9ca5c"
SELECTED = "#f7f36c"
CHECK = "#e57567"
DOT = "#17230f"
WHITE_PIECE = "#fffdf5"
WHITE_PIECE_SHADOW = "#544736"
BLACK_PIECE = "#14171d"
COORD = "#8490a5"
CAPTURED_GLYPH = "#e3e8f0"

DRAW_REASONS = {
    "stalemate": "Stalemate — no legal moves",
    "fifty-move": "Fifty-move rule",
    "insufficient-material": "Insufficient mating material",
    "threefold-repetition": "Threefold repetition",
}


def pick_font(root: tk.Misc, candidates: list[str]) -> str:
    """Return the first installed font family from candidates."""
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return tkfont.nametofont("TkDefaultFont").actual("family")


class ChessApp:
    """Tkinter front end for ChessGame."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Python Chess")
        self.root.configure(bg=BG)

        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        width = max(700, min(1060, screen_w - 60))
        height = max(540, min(780, screen_h - 100))
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2 - 10)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.minsize(min(840, width), min(600, height))

        self.ui_font = pick_font(root, ["Segoe UI", "SF Pro Text", "Helvetica Neue", "DejaVu Sans", "Arial"])
        self.title_font = pick_font(root, ["Georgia", "Palatino Linotype", "DejaVu Serif", "Times New Roman"])
        self.mono_font = pick_font(root, ["Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"])
        self.piece_font = pick_font(root, ["Segoe UI Symbol", "Apple Symbols", "DejaVu Sans", "Noto Sans Symbols2", "Arial Unicode MS"])

        self.game = ChessGame()
        self.selected: tuple[int, int] | None = None
        self.legal_moves: list[Move] = []
        self.status = GameStatus(False, None, "", False)
        self.flipped = False
        self._layout: tuple[int, int, int] | None = None
        self._cursor = ""

        self._build_ui()
        self._bind_keys()
        self._refresh()

    # ----- layout ----------------------------------------------------------

    def _build_ui(self) -> None:
        main = tk.Frame(self.root, bg=BG, padx=18, pady=16)
        main.grid(row=0, column=0, sticky="nsew")
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)
        main.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(main, bg=BG, highlightthickness=0, bd=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda _e: self._draw_board())
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_motion)

        sidebar = tk.Frame(main, bg=SIDEBAR_BG, width=296, padx=20, pady=20)
        sidebar.grid(row=0, column=1, sticky="ns", padx=(18, 0))
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(4, weight=1)
        self.sidebar = sidebar

        self._build_brand(sidebar)
        self._build_turn_card(sidebar)
        self._build_captured_card(sidebar)
        self._build_moves_panel(sidebar)
        self._build_buttons(sidebar)

    def _build_brand(self, parent: tk.Frame) -> None:
        brand = tk.Frame(parent, bg=SIDEBAR_BG)
        brand.grid(row=0, column=0, sticky="ew")
        left = tk.Frame(brand, bg=SIDEBAR_BG)
        left.pack(side="left", anchor="n")
        tk.Label(
            left, text="PYTHON  ·  TKINTER", font=(self.ui_font, 8, "bold"),
            fg=ACCENT, bg=SIDEBAR_BG,
        ).pack(anchor="w")
        tk.Label(
            left, text="Chess", font=(self.title_font, 26, "bold"),
            fg=TEXT, bg=SIDEBAR_BG,
        ).pack(anchor="w", pady=(1, 0))
        tk.Label(
            brand, text="♞", font=(self.piece_font, 32),
            fg=GOLD, bg=SIDEBAR_BG,
        ).pack(side="right", anchor="n")

    def _build_turn_card(self, parent: tk.Frame) -> None:
        card = tk.Frame(parent, bg=CARD, padx=14, pady=12)
        card.grid(row=1, column=0, sticky="ew", pady=(16, 0))
        card.grid_columnconfigure(1, weight=1)

        self.turn_dot = tk.Canvas(card, width=20, height=20, bg=CARD, highlightthickness=0)
        self.turn_dot.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 10))

        self.turn_label = tk.Label(
            card, text="White to move", font=(self.ui_font, 12, "bold"),
            fg=TEXT, bg=CARD, anchor="w",
        )
        self.turn_label.grid(row=0, column=1, sticky="w")
        self.turn_sub = tk.Label(
            card, text="Move 1", font=(self.ui_font, 9),
            fg=MUTED, bg=CARD, anchor="w", justify="left", wraplength=200,
        )
        self.turn_sub.grid(row=1, column=1, sticky="w", pady=(2, 0))

    def _build_captured_card(self, parent: tk.Frame) -> None:
        card = tk.Frame(parent, bg=CARD, padx=14, pady=10)
        card.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        card.grid_columnconfigure(1, weight=1)

        tk.Label(
            card, text="CAPTURED", font=(self.ui_font, 8, "bold"),
            fg=MUTED, bg=CARD,
        ).grid(row=0, column=0, sticky="w")
        self.adv_label = tk.Label(
            card, text="Even", font=(self.ui_font, 8, "bold"),
            fg=MUTED, bg=CARD,
        )
        self.adv_label.grid(row=0, column=1, columnspan=2, sticky="e")

        tk.Label(
            card, text="By White", font=(self.ui_font, 9), fg=MUTED, bg=CARD, anchor="nw",
        ).grid(row=1, column=0, sticky="nw", pady=(7, 0), padx=(0, 8))
        self.cap_white = tk.Label(
            card, text="—", font=(self.ui_font, 10), fg="#6c778c", bg=CARD,
            anchor="nw", justify="left", wraplength=158,
        )
        self.cap_white.grid(row=1, column=1, columnspan=2, sticky="nw", pady=(6, 0))

        tk.Label(
            card, text="By Black", font=(self.ui_font, 9), fg=MUTED, bg=CARD, anchor="nw",
        ).grid(row=2, column=0, sticky="nw", pady=(4, 0), padx=(0, 8))
        self.cap_black = tk.Label(
            card, text="—", font=(self.ui_font, 10), fg="#6c778c", bg=CARD,
            anchor="nw", justify="left", wraplength=158,
        )
        self.cap_black.grid(row=2, column=1, columnspan=2, sticky="nw", pady=(4, 0))

    def _build_moves_panel(self, parent: tk.Frame) -> None:
        heading = tk.Frame(parent, bg=SIDEBAR_BG)
        heading.grid(row=3, column=0, sticky="ew", pady=(16, 6))
        tk.Label(
            heading, text="MOVES", font=(self.ui_font, 8, "bold"),
            fg=MUTED, bg=SIDEBAR_BG,
        ).pack(side="left")

        box = tk.Frame(parent, bg=CARD)
        box.grid(row=4, column=0, sticky="nsew")
        box.grid_rowconfigure(0, weight=1)
        box.grid_columnconfigure(0, weight=1)

        self.move_text = tk.Text(
            box, bg=CARD, fg=TEXT, bd=0, highlightthickness=0, padx=10, pady=8,
            wrap="none", font=(self.mono_font, 11), state="disabled",
            cursor="arrow", insertwidth=0, selectbackground="#39465c",
            selectforeground=TEXT, height=4,
        )
        self.move_text.grid(row=0, column=0, sticky="nsew")
        self.move_text.tag_configure("num", foreground="#7e8aa0")
        self.move_text.tag_configure("mv", foreground=TEXT)
        self.move_text.tag_configure("empty", foreground=MUTED)
        self.move_text.bind("<MouseWheel>", self._on_mouse_wheel)
        self.move_text.bind("<Button-4>", lambda _e: self._scroll_moves(-1))
        self.move_text.bind("<Button-5>", lambda _e: self._scroll_moves(1))

    def _build_buttons(self, parent: tk.Frame) -> None:
        buttons = tk.Frame(parent, bg=SIDEBAR_BG)
        buttons.grid(row=5, column=0, sticky="ew", pady=(14, 0))
        buttons.grid_columnconfigure(0, weight=1, uniform="button")
        buttons.grid_columnconfigure(1, weight=1, uniform="button")

        self.new_btn = tk.Button(
            buttons, text="New Game", command=self.new_game,
            bg=ACCENT, fg="#10170b", activebackground=ACCENT_HOVER,
            activeforeground="#10170b", relief="flat", bd=0,
            highlightthickness=0, cursor="hand2", font=(self.ui_font, 10, "bold"),
            pady=10,
        )
        self.new_btn.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self._bind_hover(self.new_btn, ACCENT, ACCENT_HOVER)

        self.undo_btn = tk.Button(
            buttons, text="Undo", command=self.undo,
            bg=BTN_SECONDARY, fg=TEXT, activebackground=BTN_SECONDARY_HOVER,
            activeforeground=TEXT, disabledforeground="#7b879c", relief="flat",
            bd=0, highlightthickness=0, cursor="hand2",
            font=(self.ui_font, 10), pady=8,
        )
        self.undo_btn.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        self._bind_hover(self.undo_btn, BTN_SECONDARY, BTN_SECONDARY_HOVER)

        self.flip_btn = tk.Button(
            buttons, text="Flip Board", command=self.flip_board,
            bg=BTN_SECONDARY, fg=TEXT, activebackground=BTN_SECONDARY_HOVER,
            activeforeground=TEXT, relief="flat", bd=0, highlightthickness=0,
            cursor="hand2", font=(self.ui_font, 10), pady=8,
        )
        self.flip_btn.grid(row=1, column=1, sticky="ew", padx=(4, 0))
        self._bind_hover(self.flip_btn, BTN_SECONDARY, BTN_SECONDARY_HOVER)

    @staticmethod
    def _bind_hover(button: tk.Button, normal: str, hover: str) -> None:
        def on_enter(_event):
            if str(button["state"]) != "disabled":
                button.configure(bg=hover)

        def on_leave(_event):
            if str(button["state"]) != "disabled":
                button.configure(bg=normal)

        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)

    def _bind_keys(self) -> None:
        self.root.bind("<Control-z>", lambda _e: self.undo())
        self.root.bind("<Control-n>", lambda _e: self.new_game())
        self.root.bind("<Escape>", lambda _e: self._clear_selection())

    # ----- game actions ----------------------------------------------------

    def new_game(self) -> None:
        if self.game.history and not self.status.over:
            if not messagebox.askyesno(
                "New Game", "Start a new game?\nThe current game will be lost.",
                parent=self.root,
            ):
                return
        self.game.reset()
        self.selected = None
        self._refresh()

    def undo(self) -> None:
        if self.game.undo():
            self.selected = None
            self._refresh()

    def flip_board(self) -> None:
        self.flipped = not self.flipped
        self._draw_board()

    def _clear_selection(self) -> None:
        if self.selected is not None:
            self.selected = None
            self._draw_board()

    def _scroll_moves(self, units: int) -> str:
        self.move_text.yview_scroll(units, "units")
        return "break"

    def _on_mouse_wheel(self, event) -> str:
        self.move_text.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    # ----- refreshing the display -----------------------------------------

    def _refresh(self) -> None:
        legal = self.game.legal_moves()
        self.status = self.game.status(legal)
        self.legal_moves = [] if self.status.over else legal
        if self.status.over:
            self.selected = None
        self._cursor = ""
        self.canvas.configure(cursor="")
        self._update_sidebar()
        self._update_buttons()
        self._draw_board()

    def _update_sidebar(self) -> None:
        game = self.game
        status = self.status

        # Turn card.
        if status.over:
            if status.winner:
                title = "Checkmate"
                sub = f"{'White' if status.winner == 'w' else 'Black'} wins the game"
                title_fg, sub_fg = GOLD, GOLD
            else:
                title = "Draw"
                sub = DRAW_REASONS.get(status.reason, "Game drawn")
                title_fg, sub_fg = GOLD, GOLD
        else:
            side = "White" if game.turn == "w" else "Black"
            if status.in_check:
                title = f"{side} is in check"
                sub = "You must move out of check"
                title_fg, sub_fg = GOLD, GOLD
            else:
                title = f"{side} to move"
                sub = f"Move {game.fullmove_number}  ·  Select a piece"
                title_fg, sub_fg = TEXT, MUTED

        self.turn_label.configure(text=title, fg=title_fg)
        self.turn_sub.configure(text=sub, fg=sub_fg)

        self.turn_dot.delete("all")
        if game.turn == "w":
            self.turn_dot.create_oval(2, 2, 18, 18, fill="#f7f3e6", outline="#c9cfdb")
        else:
            self.turn_dot.create_oval(2, 2, 18, 18, fill="#1a1e27", outline="#b7c0cf", width=2)

        # Captured pieces and material balance.
        white_caps = game.captured_pieces("w")
        black_caps = game.captured_pieces("b")
        self._set_captured_label(self.cap_white, white_caps)
        self._set_captured_label(self.cap_black, black_caps)

        diff = game.material_count("w") - game.material_count("b")
        if diff > 0:
            self.adv_label.configure(text=f"White +{diff}", fg=ACCENT)
        elif diff < 0:
            self.adv_label.configure(text=f"Black +{-diff}", fg=ACCENT)
        else:
            self.adv_label.configure(text="Even", fg=MUTED)

        # Move list.
        text = self.move_text
        text.configure(state="normal")
        text.delete("1.0", "end")
        history = game.history
        if not history:
            text.insert("end", "No moves yet.", "empty")
        else:
            for i in range(0, len(history), 2):
                number = i // 2 + 1
                white_san = history[i].san
                black_san = history[i + 1].san if i + 1 < len(history) else ""
                text.insert("end", f"{number:>3}. ", "num")
                text.insert("end", f"{white_san:<8}", "mv")
                text.insert("end", f"{black_san}\n", "mv")
        text.configure(state="disabled")
        text.yview_moveto(1.0)

    def _set_captured_label(self, label: tk.Label, pieces: list[str]) -> None:
        if pieces:
            glyphs = " ".join(PIECE_GLYPHS[p.upper()] for p in pieces)
            label.configure(text=glyphs, font=(self.piece_font, 13), fg=CAPTURED_GLYPH)
        else:
            label.configure(text="—", font=(self.ui_font, 10), fg="#6c778c")

    def _update_buttons(self) -> None:
        can_undo = bool(self.game.history)
        self.undo_btn.configure(
            state="normal" if can_undo else "disabled",
            bg=BTN_SECONDARY if can_undo else BTN_DISABLED,
            cursor="hand2" if can_undo else "arrow",
        )

    # ----- drawing the board ----------------------------------------------

    def _draw_board(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w <= 1 or h <= 1:
            self._layout = None
            return

        margin = 24
        available = min(w - 2 * margin, h - 2 * margin)
        sq = max(12, int(available // 8))
        board_px = sq * 8
        ox = (w - board_px) // 2
        oy = (h - board_px) // 2
        self._layout = (ox, oy, sq)

        board = self.game.board
        last = self.game.last_move
        checked = self.game.king_square(self.game.turn) if self.status.in_check else None

        def board_to_screen(r: int, c: int) -> tuple[int, int]:
            if self.flipped:
                r, c = 7 - r, 7 - c
            return r, c

        # Squares and highlights.
        for dr in range(8):
            for dc in range(8):
                r = 7 - dr if self.flipped else dr
                c = 7 - dc if self.flipped else dc
                x0, y0 = ox + dc * sq, oy + dr * sq
                light = (r + c) % 2 == 0
                fill = SQUARE_LIGHT if light else SQUARE_DARK
                if last is not None and (r, c) in (
                    (last.from_r, last.from_c), (last.to_r, last.to_c)
                ):
                    fill = LAST_LIGHT if light else LAST_DARK
                if checked == (r, c):
                    fill = CHECK
                if self.selected == (r, c):
                    fill = SELECTED
                canvas.create_rectangle(x0, y0, x0 + sq, y0 + sq, fill=fill, outline=fill)

        # Coordinates around the board.
        coord_font = (self.ui_font, 9, "bold")
        for dc in range(8):
            col = 7 - dc if self.flipped else dc
            canvas.create_text(
                ox + dc * sq + sq // 2, oy + board_px + 13,
                text=FILES[col], font=coord_font, fill=COORD,
            )
        for dr in range(8):
            row = 7 - dr if self.flipped else dr
            canvas.create_text(
                ox - 14, oy + dr * sq + sq // 2,
                text=str(8 - row), font=coord_font, fill=COORD,
            )

        # Pieces.
        piece_font = (self.piece_font, -max(12, int(sq * 0.72)))
        shadow = max(1, sq // 46)
        for dr in range(8):
            for dc in range(8):
                r = 7 - dr if self.flipped else dr
                c = 7 - dc if self.flipped else dc
                piece = board[r][c]
                if piece == ".":
                    continue
                cx = ox + dc * sq + sq / 2
                cy = oy + dr * sq + sq / 2
                glyph = PIECE_GLYPHS[piece.upper()]
                if piece.isupper():
                    canvas.create_text(
                        cx + shadow, cy + shadow + 1, text=glyph,
                        font=piece_font, fill=WHITE_PIECE_SHADOW,
                    )
                    canvas.create_text(cx, cy, text=glyph, font=piece_font, fill=WHITE_PIECE)
                else:
                    canvas.create_text(cx, cy, text=glyph, font=piece_font, fill=BLACK_PIECE)

        # Legal-move markers for the selected piece.
        if self.selected is not None and not self.status.over:
            targets: dict[tuple[int, int], bool] = {}
            for move in self.legal_moves:
                if (move.from_r, move.from_c) != self.selected:
                    continue
                dest = (move.to_r, move.to_c)
                capture = board[move.to_r][move.to_c] != "." or move.en_passant
                targets[dest] = targets.get(dest, False) or capture
            for (r, c), capture in targets.items():
                dr, dc = board_to_screen(r, c)
                cx = ox + dc * sq + sq / 2
                cy = oy + dr * sq + sq / 2
                if capture:
                    radius = sq * 0.43
                    canvas.create_oval(
                        cx - radius, cy - radius, cx + radius, cy + radius,
                        outline=DOT, width=max(3, sq // 15),
                    )
                else:
                    radius = max(4, sq * 0.135)
                    canvas.create_oval(
                        cx - radius, cy - radius, cx + radius, cy + radius,
                        fill=DOT, outline="",
                    )

    # ----- mouse interaction ----------------------------------------------

    def _square_at(self, x: int, y: int) -> tuple[int, int] | None:
        if self._layout is None:
            return None
        ox, oy, sq = self._layout
        if x < ox or y < oy:
            return None
        dc = int((x - ox) // sq)
        dr = int((y - oy) // sq)
        if not (0 <= dc < 8 and 0 <= dr < 8):
            return None
        if self.flipped:
            return 7 - dr, 7 - dc
        return dr, dc

    def _on_click(self, event) -> None:
        square = self._square_at(event.x, event.y)
        if square is None or self.status.over:
            return
        r, c = square

        # If a piece is selected and this square is one of its legal targets, move.
        if self.selected is not None:
            candidates = [
                m for m in self.legal_moves
                if (m.from_r, m.from_c) == self.selected and (m.to_r, m.to_c) == (r, c)
            ]
            if candidates:
                if len(candidates) > 1 and candidates[0].promotion:
                    choice = self._ask_promotion(self.game.turn)
                    if choice is None:
                        return
                    candidates = [m for m in candidates if m.promotion == choice]
                self.selected = None
                self.game.make_move(candidates[0])
                self._refresh()
                return

        piece = self.game.board[r][c]
        if piece != "." and piece_color(piece) == self.game.turn:
            self.selected = (r, c)
        else:
            self.selected = None
        self._draw_board()

    def _on_motion(self, event) -> None:
        square = self._square_at(event.x, event.y)
        cursor = ""
        if square is not None and not self.status.over:
            r, c = square
            piece = self.game.board[r][c]
            is_target = self.selected is not None and any(
                (m.from_r, m.from_c) == self.selected and (m.to_r, m.to_c) == (r, c)
                for m in self.legal_moves
            )
            if is_target or (piece != "." and piece_color(piece) == self.game.turn):
                cursor = "hand2"
        if cursor != self._cursor:
            self._cursor = cursor
            self.canvas.configure(cursor=cursor)

    # ----- promotion dialog ------------------------------------------------

    def _ask_promotion(self, color: str) -> str | None:
        """Ask which piece a pawn should become. Returns 'Q', 'R', 'B', 'N' or None."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Promote Pawn")
        dialog.configure(bg=SIDEBAR_BG)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        choice: dict[str, str | None] = {"piece": None}

        wrap = tk.Frame(dialog, bg=SIDEBAR_BG, padx=20, pady=16)
        wrap.pack()
        tk.Label(
            wrap, text="Choose a promotion piece", font=(self.ui_font, 11, "bold"),
            fg=TEXT, bg=SIDEBAR_BG,
        ).pack(pady=(0, 12))
        row = tk.Frame(wrap, bg=SIDEBAR_BG)
        row.pack()

        if color == "w":
            normal, hover, glyph_fg, name_fg = "#2e384a", "#40506b", "#fffdf5", "#c7cfdb"
        else:
            normal, hover, glyph_fg, name_fg = "#e7e2d4", "#f7f3e8", "#181b21", "#4e5562"

        for code, name in (("Q", "Queen"), ("R", "Rook"), ("B", "Bishop"), ("N", "Knight")):
            cell = tk.Frame(row, bg=normal, cursor="hand2", padx=6, pady=8)
            cell.pack(side="left", padx=4)
            glyph_lbl = tk.Label(
                cell, text=PIECE_GLYPHS[code], font=(self.piece_font, 30),
                fg=glyph_fg, bg=normal, cursor="hand2",
            )
            glyph_lbl.pack()
            name_lbl = tk.Label(
                cell, text=name, font=(self.ui_font, 8),
                fg=name_fg, bg=normal, cursor="hand2",
            )
            name_lbl.pack()
            parts = (cell, glyph_lbl, name_lbl)

            def choose(_event, piece=code):
                choice["piece"] = piece
                dialog.destroy()

            def enter(_event, widgets=parts):
                for widget in widgets:
                    widget.configure(bg=hover)

            def leave(_event, widgets=parts):
                for widget in widgets:
                    widget.configure(bg=normal)

            for widget in parts:
                widget.bind("<Button-1>", choose)
                widget.bind("<Enter>", enter)
                widget.bind("<Leave>", leave)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        dialog.update_idletasks()
        dw, dh = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
        px = self.root.winfo_rootx() + (self.root.winfo_width() - dw) // 2
        py = self.root.winfo_rooty() + (self.root.winfo_height() - dh) // 2
        dialog.geometry(f"+{max(0, px)}+{max(0, py)}")
        try:
            dialog.grab_set()
        except tk.TclError:
            pass
        dialog.focus_force()
        dialog.wait_window()
        return choice["piece"]


def main() -> None:
    root = tk.Tk()
    ChessApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

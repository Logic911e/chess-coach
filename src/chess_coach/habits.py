"""How a player plays, as measurable habits, from their stored games.

These are descriptions compared with the player's own games, not a personality type. There is no
reference population here, and published work does not give a validated definition of
"aggressive" or "positional" (see docs/style_research.md), so nothing is labelled. Each habit is
computed per game, then summarised overall, by time control, and for won against lost games.

A "swing" is a move that gave away at least 1.5 pawns (the engine's best move against the move
played). The share of swings that were the player's own tells wild games from self-inflicted ones.
"""

from __future__ import annotations

from statistics import median

import psycopg

from chess_coach.stats import _MINE, time_class

SWING_CP = 150
TENTATIVE_BELOW = 20  # fewer games than this and a number is shown but marked tentative


def _per_game(conn: psycopg.Connection, player: str) -> list[dict]:
    rows = conn.execute(_MINE + """
        SELECT mi.game_id, mi.side, mi.won, mi.drawn, mi.lost, mi.time_control,
               g.pgn ~* 'Termination "[^"]*(time forfeit|on time)' AS on_time,
               m.ply, m.color = mi.side AS mine, m.san, m.fen_before, m.phase,
               e.cp_best - e.cp_played AS given
        FROM mine mi JOIN games g ON g.id = mi.game_id
        JOIN moves m ON m.game_id = mi.game_id
        JOIN evaluations e ON e.move_id = m.id
        ORDER BY mi.game_id, m.ply""", {"p": player}).fetchall()
    games: dict[int, dict] = {}
    for gid, side, won, drawn, lost, tc, on_time, ply, mine, san, fen, phase, given in rows:
        g = games.setdefault(gid, {
            "game_id": gid, "side": side, "won": won, "drawn": drawn, "lost": lost,
            "time_class": time_class(tc), "lost_on_time": bool(lost and on_time), "plies": 0,
            "own_swings": 0, "opp_swings": 0, "captures": 0, "queens_off_ply": None,
            "endgame": False})
        g["plies"] = ply
        g["captures"] += "x" in san
        g["endgame"] |= phase == "endgame"
        if given >= SWING_CP:
            g["own_swings" if mine else "opp_swings"] += 1
        board = fen.split()[0]
        if g["queens_off_ply"] is None and "q" not in board and "Q" not in board:
            g["queens_off_ply"] = ply
    return list(games.values())


def _med(xs: list[float], places: int = 1) -> float | None:
    return round(median(xs), places) if xs else None


def _summary(gs: list[dict]) -> dict:
    """Every habit for one group of games."""
    n = len(gs)
    plies = sum(g["plies"] for g in gs)
    own = sum(g["own_swings"] for g in gs)
    opp = sum(g["opp_swings"] for g in gs)
    off = [(g["queens_off_ply"] + 1) // 2 for g in gs if g["queens_off_ply"] is not None]
    return {
        "games": n, "tentative": n < TENTATIVE_BELOW,
        "swings_per_100_moves": round(100 * (own + opp) / (plies / 2), 1) if plies else None,
        "own_swing_share": round(own / (own + opp), 2) if own + opp else None,
        "median_game_moves": _med([(g["plies"] + 1) // 2 for g in gs], 0),
        "ended_before_move_25": round(sum(1 for g in gs if g["plies"] < 49) / n, 2) if n else None,
        "captures_per_40_plies": round(40 * sum(g["captures"] for g in gs) / plies, 1) if plies else None,
        "queens_off_by_move_20": round(sum(1 for m in off if m <= 20) / n, 2) if n else None,
        "median_queens_off_move": _med(off, 0), "queens_stay_on": round(1 - len(off) / n, 2) if n else None,
        "reached_endgame": round(sum(g["endgame"] for g in gs) / n, 2) if n else None,
    }


def build_habits(conn: psycopg.Connection, player: str) -> dict | None:
    games = _per_game(conn, player)
    if not games:
        return None
    decided = [g for g in games if g["won"] or g["lost"]]
    classes = sorted({g["time_class"] for g in games})
    losses = [g for g in games if g["lost"]]
    return {
        "swing_cp": SWING_CP,
        "overall": _summary(games),
        "by_class": {c: _summary([g for g in games if g["time_class"] == c]) for c in classes},
        "in_wins": _summary([g for g in decided if g["won"]]),
        "in_losses": _summary([g for g in decided if g["lost"]]),
        "losses": {"games": len(losses), "on_time": sum(g["lost_on_time"] for g in losses)},
    }

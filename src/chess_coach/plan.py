"""Findings and a focus plan, decided by code from the stats and habits.

Nothing here calls a model. Each rule looks at numbers already computed and, when it fires, makes a
finding: a title, the evidence with its sample size, how many games it touches and one habit to
practise. Findings are ranked in two tiers. Tier 0 is about results (games lost on the clock, leads
thrown away) and goes first, by the share of games affected. Tier 1 is about skill (the phase or
piece where points are lost, openings that go badly) and is ranked by how far above the player's own
average it is. The ranking is a plain heuristic, not a measured effect. A finding resting on fewer
than 20 games is marked tentative, and tentative findings only fill the plan if there are too few
solid ones. Nothing compares the player with other players; everything is against their own games.

The actions are written by hand, below, so they can be reviewed and changed.
"""

from __future__ import annotations

SOLID_GAMES = 20
PLAN_SIZE = 3

ACTIONS = {
    "clock": {
        "title": "Treat the clock as part of the position",
        "steps": [
            ("Pick one time target and check it after each game, for example: at move 10, still have "
            "two thirds of the starting time left."),
            ("Play your first ten moves from memory so they cost no thought, and keep the openings "
            "you play small in number."),
            "When you are clearly ahead, trade pieces and simplify instead of looking for more.",
        ],
    },
    "lead": {
        "title": "Finish won positions",
        "steps": [
            "When ahead, name the opponent's best threat before every move.",
            "Prefer the move that keeps your lead over the move that looks strongest.",
            ("Review the games where a lead was lost on the board and find the first move that gave "
            "it back."),
        ],
    },
    "saves": {
        "title": "Keep fighting in worse positions",
        "steps": [
            ("In a worse position, look for the move that makes the game longest and messiest "
            "for the opponent instead of resigning in your head."),
            "Look for checks, captures and threats first.",
        ],
    },
    "phase": {
        "title": "Slow down where your moves lose most",
        "steps": [
            "Before each move in this phase, ask what changed with the opponent's last move.",
            ("Study positions from your own games in this phase where the engine's best move was "
            "different from yours."),
        ],
    },
    "piece": {
        "title": "Check this piece before you move it",
        "steps": [
            "Before moving this piece, check what it currently protects and what the move gives up.",
            "Replay the moves of this piece that lost the most points in your games.",
        ],
    },
    "slow": {
        "title": "Use thinking time where it is needed",
        "steps": [
            ("When a position is hard, finish your list of forcing moves (checks, captures, threats) "
            "for both sides before choosing."),
            "Practise tactics puzzles, which build the pattern recognition that shortens this.",
        ],
    },
    "opening": {
        "title": "Prepare one line against the opening that goes worst",
        "steps": [
            ("Look at your lost games in this opening and find the move where the evaluation first "
            "dropped."),
            "Choose one line for that spot and replay it until the first moves come quickly.",
        ],
    },
    "swings": {
        "title": "Reduce your own big mistakes",
        "steps": [
            ("Before each move, check whether it leaves a piece undefended or lets a check or "
            "capture through."),
            "Review the moves that gave away at least 1.5 pawns and look for a shared pattern.",
        ],
    },
}


def _finding(fid: str, tier: int, magnitude: float, games: int, of: int, title: str,
             evidence: list[str], sample: int) -> dict:
    return {
        "id": fid, "tier": tier, "magnitude": round(magnitude, 3), "games_affected": games,
        "of_games": of, "tentative": sample < SOLID_GAMES, "title": title, "evidence": evidence,
        "action": ACTIONS[fid.split(":")[0]],
    }


def _pct(n: int, d: int) -> str:
    return f"{round(100 * n / d)}%" if d else "0%"


def findings(stats: dict, habits: dict | None) -> list[dict]:
    out: list[dict] = []
    total = stats["overview"]["games"]
    sw = stats.get("swings") or {}
    h = habits or {}

    losses = h.get("losses", {})
    if losses.get("on_time", 0) >= 5 and losses["on_time"] >= 0.4 * losses["games"]:
        ev = [(f"{losses['on_time']} of your {losses['games']} losses "
              f"({_pct(losses['on_time'], losses['games'])}) were on time.")]
        w = (sw.get("winning") or {}).get("all")
        if w and w["lost_on_time"]:
            ev.append(f"{w['lost_on_time']} of the {w['games']} games where you were clearly "
                      f"winning were lost on time.")
        out.append(_finding("clock", 0, losses["on_time"] / total, losses["on_time"], total,
                            "Games are decided by the clock", ev, losses["games"]))

    w = (sw.get("winning") or {}).get("all")
    if w:
        board = w["lost"] - w["lost_on_time"]
        if board >= 3 and board >= 0.1 * w["games"]:
            out.append(_finding(
                "lead", 0, board / total, board, total, "Winning positions lost on the board",
                [(f"In {w['games']} games you were clearly winning (2 pawns or more for 3 moves). "
                 f"You lost {board} of them without being flagged.")], w["games"]))

    lo = (sw.get("losing") or {}).get("all")
    if lo and lo["games"] >= 10 and (lo["won"] + lo["drawn"]) < 0.25 * lo["games"]:
        out.append(_finding(
            "saves", 0, lo["lost"] / total, lo["lost"], total, "Few lost positions are saved",
            [(f"Of {lo['games']} games where you were at least 1.4 pawns behind for 3 moves, you won or drew "
             f"{lo['won'] + lo['drawn']}.")], lo["games"]))

    phases = [p for p in stats["phases"] if not p["small"] and (p["ratio"] or 0) >= 1.15]
    if phases:
        p = max(phases, key=lambda p: p["ratio"])
        out.append(_finding(
            f"phase:{p['key']}", 1, p["ratio"] - 1, total, total,
            f"Most points are lost in the {p['key']}",
            [(f"In the {p['key']} you lose {round(100 * p['avg_loss'], 1)}% win chance per move, "
             f"{round(100 * (p['ratio'] - 1))}% more than your own average, over {p['moves']} moves.")],
            stats["overview"]["games"]))

    pieces = [p for p in stats["pieces"] if not p["small"] and (p["ratio"] or 0) >= 1.3]
    if pieces:
        p = max(pieces, key=lambda p: p["ratio"])
        out.append(_finding(
            f"piece:{p['key']}", 1, p["ratio"] - 1, total, total,
            f"{p['key'].capitalize()} moves lose the most",
            [(f"Your {p['key']} moves lose {round(100 * p['avg_loss'], 1)}% win chance each, "
             f"{round(100 * (p['ratio'] - 1))}% more than your own average, over {p['moves']} moves.")],
            total))

    t = stats.get("time")
    if t:
        fast, slow = t["by_time"][0], t["by_time"][2]
        if (not slow["small"] and fast["errors_per_100"] and
                slow["errors_per_100"] >= 1.5 * fast["errors_per_100"]):
            out.append(_finding(
                "slow", 2, slow["errors_per_100"] / fast["errors_per_100"] - 1, total, total,
                "Your mistakes cluster in the moves you think longest over",
                [(f"Slow moves had {slow['errors_per_100']} mistakes and blunders per 100, fast moves "
                 f"{fast['errors_per_100']}. Hard positions take longer, so this is partly the "
                 f"position and not only the thinking.")], t["games"]))

    for side in ("white", "black"):
        for o in stats["openings"][side]:
            if o["games"] >= 5 and o["wins"] <= 0.35 * o["games"]:
                out.append(_finding(
                    f"opening:{side}:{o['name']}", 1, o["losses"] / o["games"], o["games"], total,
                    f"{o['name']} as {side} goes badly",
                    [(f"{o['wins']} wins, {o['draws']} draws and {o['losses']} losses in "
                     f"{o['games']} games as {side}.")], o["games"]))

    ov = h.get("overall")
    if ov and ov["own_swing_share"] is not None and ov["own_swing_share"] >= 0.6 and ov["games"] >= SOLID_GAMES:
        out.append(_finding(
            "swings", 1, ov["own_swing_share"] - 0.5, total, total,
            "Most big swings are your own mistakes",
            [(f"{round(100 * ov['own_swing_share'])}% of the moves that gave away 1.5 pawns or more "
             f"were yours.")], ov["games"]))
    return out


def style_lines(habits: dict) -> list[dict]:
    """Plain descriptions of how the player plays, each a number against their own games."""
    o = habits["overall"]
    lines = []

    def add(text: str, tentative: bool) -> None:
        lines.append({"text": text, "tentative": tentative})

    big = max(habits["by_class"].items(), key=lambda kv: kv[1]["games"])
    if big[1]["games"] >= 0.8 * o["games"]:
        add(f"Most of your games ({big[1]['games']} of {o['games']}) are {big[0]}, so this describes "
            f"{big[0]} play.", False)
    if o["swings_per_100_moves"] is not None:
        add(f"Your games contain {o['swings_per_100_moves']} swings per 100 moves (a move that gave "
            f"away 1.5 pawns or more), and {round(100 * (o['own_swing_share'] or 0))}% of them are your "
            f"own moves.", o["tentative"])
    add(f"A typical game lasts {int(o['median_game_moves'])} moves, and "
        f"{round(100 * o['ended_before_move_25'])}% end before move 25.", o["tentative"])
    add(f"Queens are traded off by move 20 in {round(100 * o['queens_off_by_move_20'])}% of your games; "
        f"in {round(100 * o['queens_stay_on'])}% they stay on the board to the end.", o["tentative"])
    add(f"{round(100 * o['reached_endgame'])}% of your games reach an endgame.", o["tentative"])
    w, lo = habits["in_wins"], habits["in_losses"]
    if w["games"] >= SOLID_GAMES and lo["games"] >= SOLID_GAMES:
        add(f"Games you lose run longer than games you win ({int(lo['median_game_moves'])} moves "
            f"against {int(w['median_game_moves'])}) and reach an endgame more often "
            f"({round(100 * lo['reached_endgame'])}% against {round(100 * w['reached_endgame'])}%).", False)
    return lines


def build_plan(stats: dict, habits: dict | None) -> dict:
    found = sorted(findings(stats, habits), key=lambda f: (f["tier"], -f["magnitude"]))
    solid = [f for f in found if not f["tentative"]]
    pick = solid[:PLAN_SIZE]
    pick += [f for f in found if f["tentative"]][:PLAN_SIZE - len(pick)]
    return {
        "findings": found, "plan": pick,
        "style": style_lines(habits) if habits else [],
        "notes": {
            "ranking": "Results come first (games lost on the clock or by throwing a lead away), then "
                       "skill. This is a heuristic, not a measured effect.",
            "compared_with": "your own games, not other players",
            "style": "These describe habits. Published work has no validated definition of an "
                     "aggressive or positional player, so no label is given.",
        },
    }

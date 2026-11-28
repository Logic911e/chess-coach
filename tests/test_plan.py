from chess_coach.plan import build_plan, findings, style_lines


def phase(key, ratio, small=False, moves=500):
    return {"key": key, "moves": moves, "avg_loss": 0.04 * ratio, "ratio": ratio, "small": small}


def stats(**over):
    base = {
        "overview": {"games": 100}, "phases": [phase("opening", 0.8), phase("middlegame", 1.0)],
        "pieces": [], "openings": {"white": [], "black": []}, "swings": None, "time": None,
    }
    base.update(over)
    return base


def habits(on_time=0, losses=0, share=0.5, games=100):
    o = {"games": games, "tentative": games < 20, "swings_per_100_moves": 20.0,
         "own_swing_share": share, "median_game_moves": 35, "ended_before_move_25": 0.2,
         "captures_per_40_plies": 9.0, "queens_off_by_move_20": 0.1, "median_queens_off_move": 25,
         "queens_stay_on": 0.6, "reached_endgame": 0.2}
    return {"overall": o, "by_class": {"bullet": o}, "in_wins": o, "in_losses": o,
            "losses": {"games": losses, "on_time": on_time}}


def ids(fs):
    return [f["id"] for f in fs]


def test_nothing_fires_for_an_unremarkable_player():
    assert findings(stats(), habits()) == []


def test_losing_on_the_clock_is_found_and_goes_first():
    s = stats(phases=[phase("opening", 0.8), phase("middlegame", 1.4)])
    plan = build_plan(s, habits(on_time=30, losses=40))
    assert ids(plan["plan"])[0] == "clock"  # results come before skill
    assert "middlegame" in ids(plan["plan"])[1] or ids(plan["plan"])[1].startswith("phase")
    assert "30 of your 40 losses (75%)" in plan["plan"][0]["evidence"][0]


def test_a_few_flags_among_many_losses_is_not_a_clock_problem():
    assert "clock" not in ids(findings(stats(), habits(on_time=4, losses=40)))
    assert "clock" not in ids(findings(stats(), habits(on_time=5, losses=40)))  # under 40%


def test_the_weakest_phase_and_piece_need_enough_moves_and_a_real_gap():
    s = stats(phases=[phase("middlegame", 1.4, small=True)],
              pieces=[phase("queen", 1.25), phase("rook", 1.5)])
    got = ids(findings(s, None))
    assert got == ["piece:rook"]  # the small phase is ignored, 1.25 is under the bar


def test_confounded_slow_thinking_ranks_below_skill_findings():
    t = {"games": 50, "by_time": [
        {"key": "fast", "moves": 900, "errors_per_100": 8.0, "small": False},
        {"key": "medium", "moves": 500, "errors_per_100": 12.0, "small": False},
        {"key": "slow", "moves": 100, "errors_per_100": 24.0, "small": False}]}
    s = stats(time=t, phases=[phase("middlegame", 1.2)])
    assert ids(build_plan(s, None)["plan"]) == ["phase:middlegame", "slow"]


def test_small_samples_are_marked_tentative_and_only_fill_a_short_plan():
    o = {"name": "Modern Defense", "games": 6, "wins": 1, "draws": 0, "losses": 5}
    s = stats(openings={"white": [], "black": [o]}, phases=[phase("middlegame", 1.3)])
    plan = build_plan(s, None)
    assert [f["tentative"] for f in plan["plan"]] == [False, True]
    assert plan["plan"][1]["id"] == "opening:black:Modern Defense"


def test_style_lines_describe_habits_without_a_label():
    text = " ".join(line["text"] for line in style_lines(habits()))
    assert "swings per 100 moves" in text and "Queens are traded off by move 20" in text
    for word in ("aggressive", "positional", "attacking"):
        assert word not in text.lower()
    assert all(line["tentative"] for line in style_lines(habits(games=5))[1:])

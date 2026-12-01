import { test } from "node:test";
import assert from "node:assert/strict";
import { timeText, endText, cardOf, openingFamily } from "../../src/chess_coach/web/js/games-view.js";

test("time controls read naturally and odd ones say nothing", () => {
  assert.equal(timeText("60+0"), "1 min");
  assert.equal(timeText("180+2"), "3 min + 2");
  assert.equal(timeText("30+0"), "30 s");
  assert.equal(timeText("90+0"), "1.5 min");
  assert.equal(timeText("1/86400"), null);
  assert.equal(timeText("-"), null);
  assert.equal(timeText(null), null);
});

test("endings come from the Termination text of either site", () => {
  assert.equal(endText("Logic911e won on time"), "On time");
  assert.equal(endText("Time forfeit"), "On time");
  assert.equal(endText("Rmolsa8 won by resignation"), "Resignation");
  assert.equal(endText("Bane won by checkmate"), "Checkmate");
  assert.equal(endText("Game drawn by agreement"), "Draw agreed");
  assert.equal(endText("Normal"), null);
  assert.equal(endText(null), null);
});

const G = { id: 1, white: "Rm", black: "Logic911e", result: "1-0", opening: "French Defense: Winawer Variation, Poisoned Pawn Variation", moves: 38,
  white_elo: 2184, black_elo: 2182, time_control: "60+0", time_class: "bullet", termination: "Rm won by resignation", played_on: "2026-11-30" };

test("a row is written from my side: the opponent, a loss, and the board turned to black", () => {
  const c = cardOf(G, "logic911e");
  assert.equal(c.outcome, "loss");
  assert.equal(c.outcomeText, "Lost");
  assert.deepEqual([c.first.name, c.first.elo, c.second.name, c.second.elo], ["Logic911e", 2182, "Rm", 2184]);
  assert.equal(c.flipped, true);
  assert.equal(c.time, "1 min · bullet");
  assert.deepEqual(c.facts, ["French Defense", "19 moves", "Resignation"]);
});

test("wins, draws and games not finished", () => {
  assert.equal(cardOf({ ...G, result: "0-1" }, "Logic911e").outcome, "win");
  assert.equal(cardOf({ ...G, result: "1/2-1/2" }, "Logic911e").outcome, "draw");
  assert.equal(cardOf({ ...G, result: "*" }, "Logic911e").outcome, "none");
  assert.equal(cardOf({ ...G, result: "1-0" }, "Rm").outcome, "win");
});

test("without a known player the row shows white against black and no verdict", () => {
  const c = cardOf(G, null);
  assert.equal(c.side, null);
  assert.equal(c.outcome, "none");
  assert.equal(c.first.name, "Rm");
  assert.equal(c.flipped, false);
});

test("missing details are left out, not shown as blanks", () => {
  const c = cardOf({ id: 2, white: "A", black: "B", result: "1-0", moves: 0, time_class: "unknown" }, "A");
  assert.equal(c.time, "");
  assert.deepEqual(c.facts, []);
  assert.equal(c.first.elo, undefined);
});

test("a long opening name is cut to its family for the card", () => {
  assert.equal(openingFamily("French Defense: Winawer Variation, Poisoned Pawn Variation"), "French Defense");
  assert.equal(openingFamily("Sicilian Defense"), "Sicilian Defense");
  assert.equal(openingFamily(null), null);
});

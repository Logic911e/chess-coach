import { test } from "node:test";
import assert from "node:assert/strict";
import {
  plural, pct, lossText, recordText, levelOf, barPercent, resultShares, rollingMean, trendGeometry,
  pickPlayer, storedMe, recentChange, focusMeta,
} from "../../src/chess_coach/web/js/stats-view.js";

test("plural and the record read naturally", () => {
  assert.equal(plural(1, "game"), "1 game");
  assert.equal(plural(2, "loss", "losses"), "2 losses");
  assert.equal(recordText({ wins: 29, draws: 1, losses: 19 }), "29 wins · 1 draw · 19 losses");
});

test("percentages and loss text handle empty values", () => {
  assert.equal(pct(5, 20), "25.0%");
  assert.equal(pct(0, 0), "–");
  assert.equal(lossText(0.0345), "3.5%");
  assert.equal(lossText(null), "–");
});

test("a group is compared with the player's own average, and small groups are not judged", () => {
  assert.equal(levelOf(0.6, false), "good");
  assert.equal(levelOf(1.0, false), "even");
  assert.equal(levelOf(1.4, false), "poor");
  assert.equal(levelOf(0.8, false), "good");
  assert.equal(levelOf(1.25, false), "poor");
  assert.equal(levelOf(0.5, true), "few");
  assert.equal(levelOf(null, false), "none");
  assert.equal(levelOf(NaN, false), "none");
});

test("bar length is relative to the longest, with a visible sliver for small non-zero values", () => {
  assert.equal(barPercent(50, 100), 50);
  assert.equal(barPercent(100, 100), 100);
  assert.equal(barPercent(0.1, 100), 3);
  assert.equal(barPercent(0, 100), 0);
  assert.equal(barPercent(5, 0), 0);
});

test("result shares are whole percents that always add to 100", () => {
  for (const r of [{ wins: 1, draws: 1, losses: 1 }, { wins: 8, draws: 0, losses: 3 }, { wins: 5, draws: 0, losses: 6 }]) {
    const s = resultShares(r);
    assert.equal(s.win + s.draw + s.loss, 100);
  }
  assert.deepEqual(resultShares({ wins: 0, draws: 0, losses: 0 }), { win: 0, draw: 0, loss: 0 });
});

test("the rolling mean looks back over the window and skips missing values", () => {
  assert.deepEqual(rollingMean([10, 20, 30], 2), [10, 15, 25]);
  assert.deepEqual(rollingMean([10, null, 30], 5), [10, 10, 20]);
  assert.deepEqual(rollingMean([null, null], 3), [null, null]);
});

test("the trend chart needs two games and keeps every dot inside the drawing", () => {
  assert.equal(trendGeometry([{ accuracy: 90, result: "win", game_id: 1 }]), null);
  const t = [80, 92, 85, 97].map((accuracy, i) => ({ accuracy, result: "win", game_id: i }));
  const g = trendGeometry(t, { width: 400, height: 100, pad: 10 });
  assert.equal(g.dots.length, 4);
  for (const d of g.dots) {
    assert.ok(d.x >= 10 && d.x <= 390, `x ${d.x}`);
    assert.ok(d.y >= 10 && d.y <= 90, `y ${d.y}`);
  }
  assert.ok(g.dots[3].y < g.dots[0].y, "a higher accuracy is drawn higher up");
  assert.equal(g.line.split(" ").length, 4);
});

test("the player shown is the query, else what the board page remembered, else the suggestion, else the first", () => {
  const players = [{ name: "Ann" }, { name: "Bo" }];
  assert.equal(pickPlayer({ query: "bo", stored: "Ann", players }), "Bo");
  assert.equal(pickPlayer({ query: "zzz", stored: "ann", players }), "Ann");
  assert.equal(pickPlayer({ stored: "nope", suggested: "Bo", players }), "Bo");
  assert.equal(pickPlayer({ players }), "Ann");
  assert.equal(pickPlayer({ players: [] }), null);
});

test("the remembered name is read safely", () => {
  assert.equal(storedMe('"Logic911e"'), "Logic911e");
  assert.equal(storedMe("null"), null);
  assert.equal(storedMe("not json"), null);
  assert.equal(storedMe(null), null);
});

test("recent accuracy against the games before it, with a word and an arrow", () => {
  const mk = (xs) => xs.map((accuracy, i) => ({ accuracy, result: "win", game_id: i }));
  assert.equal(recentChange(mk([70, 71, 72])), null);
  const up = recentChange(mk([...Array(5).fill(70), ...Array(10).fill(75)]));
  assert.equal(up.word, "up");
  assert.equal(up.tone, "good");
  assert.ok(up.text.startsWith("▲ up 5.0 points"), up.text);
  const down = recentChange(mk([...Array(5).fill(80), ...Array(10).fill(70)]));
  assert.equal(down.word, "down");
  assert.ok(down.text.startsWith("▼ down 10.0 points"), down.text);
  const flat = recentChange(mk([...Array(5).fill(70), ...Array(10).fill(70.5)]));
  assert.equal(flat.word, "steady");
  assert.ok(flat.text.startsWith("■ steady"), flat.text);
  const gaps = recentChange(mk([...Array(5).fill(70), null, ...Array(10).fill(75)]));
  assert.equal(gaps.word, "up");
});

test("a focus card names its kind, how many games it touches and how solid it is", () => {
  const m = focusMeta({ tier: 0, tentative: false, games_affected: 43, of_games: 55 });
  assert.deepEqual([m.kind, m.reach, m.status, m.tone], ["Result", "43 of 55 games", "Solid: enough games", "good"]);
  const t = focusMeta({ tier: 2, tentative: true, games_affected: 4, of_games: 9 });
  assert.deepEqual([t.kind, t.status, t.tone], ["Side effect?", "Tentative: few games", "few"]);
  assert.equal(focusMeta({ tier: 1, tentative: false, games_affected: 0, of_games: 0 }).reach, "");
});

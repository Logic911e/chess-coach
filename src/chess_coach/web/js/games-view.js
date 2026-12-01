// Pure helpers for the games list (no DOM, no window): they import cleanly in node and are tested there.

const same = (a, b) => !!a && !!b && String(a).toLowerCase() === String(b).toLowerCase();

/** "1 min", "30 s", "3 min + 2" from a PGN TimeControl like "60+0"; null when it is not a plain one. */
export function timeText(tc) {
  if (!tc || tc.includes("/") || tc === "-") return null;
  const [base, inc = "0"] = tc.split("+");
  const b = Number(base), i = Number(inc);
  if (!Number.isFinite(b) || !Number.isFinite(i) || b <= 0) return null;
  const main = b % 60 === 0 ? `${b / 60} min` : b < 60 ? `${b} s` : `${(b / 60).toFixed(1)} min`;
  return i ? `${main} + ${i}` : main;
}

/** How a game ended, from the PGN Termination text of Lichess or Chess.com; null when it says nothing useful ("Normal"). */
export function endText(termination) {
  const t = String(termination || "").toLowerCase();
  if (!t) return null;
  if (/on time|time forfeit/.test(t)) return "On time";
  if (/resign/.test(t)) return "Resignation";
  if (/checkmate/.test(t)) return "Checkmate";
  if (/abandon/.test(t)) return "Abandoned";
  if (/agreement/.test(t)) return "Draw agreed";
  if (/stalemate/.test(t)) return "Stalemate";
  if (/repetition/.test(t)) return "Repetition";
  if (/insufficient/.test(t)) return "Insufficient material";
  return null;
}

/** "French Defense" from "French Defense: Winawer Variation, ...": the family fits a narrow card, the full name goes in a tooltip. */
export const openingFamily = (name) => (name ? String(name).split(":")[0].trim() : null);

/**
 * What one row of the list shows. `me` is the stored player name (or null). With a known "me" the row is
 * written from that player's side: the opponent, the result as a win or loss, the board turned to their side.
 */
export function cardOf(g, me) {
  const side = same(g.white, me) ? "white" : same(g.black, me) ? "black" : null;
  const outcome = !side || g.result === "*" ? "none"
    : g.result === "1/2-1/2" ? "draw"
    : (g.result === "1-0") === (side === "white") ? "win" : "loss";
  const mine = side === "black" ? "black" : "white", theirs = mine === "white" ? "black" : "white";
  const plies = g.moves || 0;
  return {
    side,
    outcome,
    outcomeText: { win: "Won", loss: "Lost", draw: "Drew", none: "" }[outcome],
    first: { name: g[mine], elo: g[mine + "_elo"] },
    second: { name: g[theirs], elo: g[theirs + "_elo"] },
    versus: side ? "vs" : "",
    flipped: side === "black",
    time: [timeText(g.time_control), g.time_class && g.time_class !== "unknown" ? g.time_class : null].filter(Boolean).join(" · "),
    facts: [openingFamily(g.opening), plies ? `${Math.ceil(plies / 2)} moves` : null, endText(g.termination)].filter(Boolean),
    date: g.played_on || "",
  };
}

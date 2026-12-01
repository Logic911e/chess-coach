// The games list: one card per game, and a small board with the final position while a card is hovered or focused.
// Text goes in with textContent only. The preview is decorative (the card already says everything in words).
import { renderBoard } from "./board.js";
import { cardOf } from "./games-view.js";

const el = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  Object.assign(e, props);
  kids.forEach((k) => e.append(k));
  return e;
};

const PREVIEW = 224;

/** One floating board, shared by every list. show() puts it beside a row; hide() removes it. */
export function createPreview() {
  const box = el("div", { className: "game-preview", hidden: true });
  box.setAttribute("aria-hidden", "true");
  document.body.append(box);
  return {
    show(row, fen, flipped) {
      if (!fen) return;
      const board = el("div", { className: "game-preview-board" });
      box.replaceChildren(board);
      renderBoard(board, fen, { flipped });
      box.hidden = false;
      const r = row.getBoundingClientRect();
      const right = r.right + 10 + PREVIEW <= window.innerWidth;
      const top = Math.max(8, Math.min(r.top + r.height / 2 - PREVIEW / 2, window.innerHeight - PREVIEW - 8));
      box.style.left = `${right ? r.right + 10 : Math.max(8, r.left - 10 - PREVIEW)}px`;
      box.style.top = `${top}px`;
    },
    hide() { box.hidden = true; },
  };
}

const name = (p, side) => el("div", { className: "g-player" },
  el("span", { className: `g-side ${side}`, title: side === "white" ? "White" : "Black" }),
  el("span", { className: "g-name", textContent: p.name }),
  ...(p.elo ? [el("span", { className: "g-elo", textContent: `(${p.elo})` })] : []));

/** Fill a <ul> with one card per game. `me` turns each card into "my game against X". */
export function fillGames(ul, games, me, { onPick, preview }) {
  ul.replaceChildren(...games.map((g) => {
    const c = cardOf(g, me);
    const mineSide = c.flipped ? "black" : "white", otherSide = c.flipped ? "white" : "black";
    const extra = [c.time, c.date, g.errors || g.key_moments ? `${g.errors} ${g.errors === 1 ? "error" : "errors"}` : null].filter(Boolean);
    const b = el("button", { type: "button", className: "game-row", title: g.opening || "" },
      el("div", { className: `g-result outcome-${c.outcome}`, textContent: c.outcomeText || g.result }),
      el("div", { className: "g-main" },
        name(c.first, mineSide), name(c.second, otherSide),
        ...(c.facts.length ? [el("div", { className: "g-facts", textContent: c.facts.join(" · ") })] : []),
        ...(extra.length ? [el("div", { className: "g-facts", textContent: extra.join(" · ") })] : [])));
    b.dataset.id = g.id;
    b.setAttribute("aria-label", [c.outcomeText, `${c.first.name} against ${c.second.name}`, c.time, c.facts.join(", "), c.date].filter(Boolean).join(", "));
    const show = () => preview.show(b, g.final_fen, c.flipped);
    b.addEventListener("mouseenter", show);
    b.addEventListener("focus", show);
    b.addEventListener("mouseleave", preview.hide);
    b.addEventListener("blur", preview.hide);
    b.onclick = () => { preview.hide(); onPick(g.id); };
    return el("li", {}, b);
  }));
}

export function markSelected(id) {
  document.querySelectorAll(".game-list .game-row").forEach((b) => {
    const on = Number(b.dataset.id) === id;
    b.classList.toggle("sel", on);
    if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
  });
}

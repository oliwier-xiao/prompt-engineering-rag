"""Gradio UI: chat with a "Z RAG" / "Bez RAG" switch, collapsible sources, local sessions,
an animated robot and the joke paywall ("5 z projektu") after the 2nd prompt.

Usage: .venv/bin/python src/app.py
Sessions are saved in .rag_sessions/ (see src/sessions.py), styles in src/static/ui.css.
"""

import html

import config  # noqa: F401  (loads .env and disables telemetry before gradio import)
import gradio as gr

import robot
import sessions
from generate import answer

MODE_RAG = "Z RAG"
MODE_NO_RAG = "Bez RAG"
MODE_KEY = {MODE_RAG: "rag", MODE_NO_RAG: "no_rag"}
STATIC = config.ROOT / "src" / "static"
gr.set_static_paths(paths=[STATIC / "fonts"])

# Self-hosted Inter (variable WOFF2, one file per subset serves every weight).
_LATIN = "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"
_LATIN_EXT = "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF"
FONT_CSS = "".join(
    f'@font-face {{ font-family: "Inter"; font-style: normal; font-weight: 100 900; font-display: swap; '
    f'src: url("/gradio_api/file={STATIC / "fonts" / name}") format("woff2"); unicode-range: {rng}; }}\n'
    for name, rng in (("inter-latin-ext.woff2", _LATIN_EXT), ("inter-latin.woff2", _LATIN))
)

EXAMPLES = [
    ("ECTS: Programowanie w C", "Ile punktów ECTS ma Programowanie w języku C?"),
    ("Zaliczenie: Systemy operacyjne", "Jaka jest forma zaliczenia przedmiotu Systemy operacyjne?"),
    ("Treści: Grafika komputerowa", "Jakie treści obejmuje przedmiot Grafika komputerowa?"),
]


# --- message formatting (unchanged from v0) -------------------------------------

def _settings_line(settings: dict) -> str:
    return (
        f"Tryb: {settings['mode']} · model: `{settings['llm_model']}` · "
        f"temperatura: {settings['temperature']} · seed: {settings['seed']} · "
        f"prompt: {settings['prompt_version']} · top_k: {settings['top_k']}"
    )


def _sources_markdown(chunks: list[dict]) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        page = f", s. {c['page']}" if "page" in c else ""
        score = "dołączony (dane podstawowe)" if c.get("attached") else f"podobieństwo {c['score']}"
        parts.append(
            f"**[{i}] {c['source_file']}** · {c['section']}{page} · {score}\n\n"
            f"```text\n{c['text']}\n```"
        )
    return "\n\n".join(parts)


def _reply(text: str, settings: dict | None, chunks: list[dict]) -> list[gr.ChatMessage]:
    reply = [gr.ChatMessage(role="assistant", content=text)]
    if settings is None:  # error turn: no settings block
        return reply
    details = _settings_line(settings)
    if chunks:
        details += "\n\n" + _sources_markdown(chunks)
        title = f"Źródła ({len(chunks)})"
    else:
        title = "Ustawienia (bez źródeł)"
    reply.append(gr.ChatMessage(role="assistant", content=details, metadata={"title": title, "status": "done"}))
    return reply


def _history_from_events(events: list[dict]) -> list[gr.ChatMessage]:
    history = []
    for e in events:
        if e.get("type") == "user":
            history.append(gr.ChatMessage(role="user", content=e["content"]))
        elif e.get("type") == "assistant":
            history += _reply(e["content"], e.get("settings"), e.get("sources", []))
    return history


# --- small HTML views ----------------------------------------------------------

def _plural_questions(n: int) -> str:
    if n == 1:
        return "zostało 1 darmowe pytanie"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"zostały {n} darmowe pytania"
    return f"zostało {n} darmowych pytań"


def _status_html(state: dict, mode: str) -> str:
    pw = state["paywall"]
    if pw["unlocked"]:
        left, tone = "5 z projektu wpisane, bez limitu", "ok"
    elif sessions.is_locked(pw):
        left, tone = "Czat wstrzymany: czeka na 5 z projektu", "lock"
    elif pw["grace_used"]:
        left, tone = "Zostało 1 pytanie na słowo honoru", "warn"
    else:
        left, tone = _plural_questions(sessions.prompt_limit(pw) - pw["prompt_count"]).capitalize(), "free"
    return (
        f'<div class="st" data-tone="{tone}">'
        f'<span class="st-left">'
        f'<button class="st-bot" type="button" aria-label="Wróć na dół rozmowy" title="Wróć na dół">{robot.MINI_SVG}</button>'
        f'<span class="st-dot"></span>{html.escape(mode)} · {left}</span>'
        f'<span class="st-right">Sylabusy PRz · prompt {html.escape(config.PROMPT_VERSION)}</span>'
        f"</div>"
    )


def _paywall_html(pw: dict) -> str:
    extra = (
        "<p class='pw-note'>Opcja „Chyba dam” została już wykorzystana.</p>"
        if pw["grace_used"] else ""
    )
    return (
        "<div class='pw'>"
        "<h3 class='pw-title'>Dalej tylko za 5 z projektu</h3>"
        "<p class='pw-body'>Żeby czat ruszył dalej, Pan prowadzący musi wystawić 5 z projektu.</p>"
        "<p class='pw-q'>Czy Pan prowadzący wpisał już 5 z projektu?</p>"
        f"{extra}</div>"
    )


ICON_CHAT = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 1 1 3.2 6.4L4 20l1.1-3.3A7.9 7.9 0 0 1 4 12z"/></svg>'
)
ICON_TRASH = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/></svg>'
)


def _sessions_html(active_id: str | None) -> str:
    groups = sessions.group_by_day(sessions.load_index())
    if not groups:
        body = "<p class='sess-empty'>Brak zapisanych sesji. Pierwsze pytanie założy nową.</p>"
    else:
        parts = []
        for label, items in groups:
            rows = "".join(
                f"<li class='sess-item{' is-active' if s['id'] == active_id else ''}'>"
                f"<button class='sess-open' data-id='{s['id']}' title='{html.escape(s['title'], quote=True)}'>"
                f"{ICON_CHAT}<span>{html.escape(s['title'])}</span></button>"
                f"<button class='sess-del' data-id='{s['id']}' aria-label='Usuń sesję' title='Usuń (kliknij dwa razy)'>"
                f"{ICON_TRASH}</button></li>"
                for s in items
            )
            parts.append(f"<section class='sess-group'><h3>{label}</h3><ul>{rows}</ul></section>")
        body = "".join(parts)
    return f"<nav class='sess' aria-label='Historia sesji'><p class='sess-title'>Historia</p>{body}</nav>"


# Clicks inside the session list; trash needs a second click within 2.5 s.
SESSIONS_JS = """
element.addEventListener('click', (e) => {
  const del = e.target.closest('.sess-del');
  if (del) {
    if (del.dataset.armed === '1') { trigger('delete_session', {id: del.dataset.id}); return; }
    element.querySelectorAll('.sess-del[data-armed="1"]').forEach(b => { b.dataset.armed = '0'; });
    del.dataset.armed = '1';
    setTimeout(() => { del.dataset.armed = '0'; }, 2500);
    return;
  }
  const open = e.target.closest('.sess-open');
  if (open) trigger('open_session', {id: open.dataset.id});
});
"""

FOCUS_PROMPT_JS = "() => { document.querySelector('#prompt textarea')?.focus(); }"
# The reference is a light UI; Omarchy/OS dark mode makes Gradio add body.dark and swap its
# theme variables under our light surfaces (light text on white bubbles). Keep the page light.
APP_JS = """
() => {
  // remove() rewrites the class attribute even when 'dark' is absent, which would re-fire
  // the observer forever; only touch it when the class is really there.
  const keepLight = () => { if (document.body.classList.contains('dark')) document.body.classList.remove('dark'); };
  keepLight();
  new MutationObserver(keepLight).observe(document.body, {attributes: true, attributeFilter: ['class']});

  // Reading mode: scrolling up through the thread folds the robot and the chips away; reaching
  // the bottom (or the mini robot, or the prompt) brings them back. Hiding them makes the thread
  // taller, which moves the scroll position by itself, so switches only follow a real scroll
  // up and are ignored for 320 ms after each switch.
  const shell = () => document.getElementById('shell');
  const scroller = () => [...document.querySelectorAll('#thread *')].find(
    (n) => n.scrollHeight > n.clientHeight + 4 && /(auto|scroll)/.test(getComputedStyle(n).overflowY));
  const toBottom = (el) => { if (el) el.scrollTo({top: el.scrollHeight, behavior: 'auto'}); };
  let reading = false, lock = 0, lastTop = 0;
  const setReading = (on, el) => {
    reading = on;
    lock = performance.now() + 320;
    shell()?.classList.toggle('reading', on);
    if (!on) setTimeout(() => { toBottom(el || scroller()); lastTop = (el || scroller())?.scrollTop || 0; }, 260);
  };
  document.addEventListener('scroll', (e) => {
    const el = e.target;
    if (!(el instanceof Element) || !el.closest('#thread')) return;
    const top = el.scrollTop, up = top < lastTop - 2;
    lastTop = top;
    if (performance.now() < lock) return;
    const fromBottom = el.scrollHeight - top - el.clientHeight;
    if (!reading && up && fromBottom > 120) setReading(true, el);
    else if (reading && fromBottom < 24) setReading(false, el);
  }, true);
  document.addEventListener('click', (e) => {
    if (!e.target.closest) return;
    if (e.target.closest('.st-bot')) {
      if (reading) setReading(false); else toBottom(scroller());
    } else if (reading && e.target.closest('.sess-open, #rail-new')) {
      setReading(false);  // a different conversation starts at its own bottom, robot visible
    }
  });
  document.addEventListener('focusin', (e) => {
    if (reading && e.target.closest && e.target.closest('#prompt')) setReading(false);
  });
}
"""
TOGGLE_HISTORY_JS = (
    "() => { const s = document.getElementById('shell'); s.classList.remove('focus-mode');"
    " s.classList.toggle(window.innerWidth <= 900 ? 'history-open' : 'history-closed'); }"
)
# Focus mode: only the thread and the composer stay (history, header and robot step aside).
TOGGLE_FOCUS_JS = "() => { document.getElementById('shell').classList.toggle('focus-mode'); }"


# --- state ---------------------------------------------------------------------

def _new_state() -> dict:
    return {"id": None, "paywall": sessions.new_paywall()}


with gr.Blocks(title="Asystent sylabusów", fill_height=True) as demo:
    state = gr.State(_new_state())

    with gr.Row(elem_id="shell", equal_height=False):
        with gr.Column(elem_id="rail", scale=0, min_width=64):
            new_btn = gr.Button("Nowa sesja", elem_id="rail-new", elem_classes="rail-btn")
            hist_btn = gr.Button("Historia sesji", elem_id="rail-history", elem_classes="rail-btn")
            focus_btn = gr.Button("Tryb skupienia", elem_id="rail-focus", elem_classes="rail-btn")
            gr.HTML("<div class='rail-logo' aria-hidden='true'>S</div>", elem_id="rail-logo")

        with gr.Column(elem_id="history", scale=0, min_width=272):
            sessions_html = gr.HTML(_sessions_html(None), js_on_load=SESSIONS_JS, elem_id="sessions")

        with gr.Column(elem_id="main", scale=1):
            gr.HTML(
                "<header class='top'><h1>Asystent sylabusów</h1>"
                "<p>Pytania o karty zajęć: ECTS, zaliczenia, treści i literatura.</p></header>",
                elem_id="top",
            )
            chatbot = gr.Chatbot(
                elem_id="thread", show_label=False, container=False, height="100%",
                min_height=260, buttons=["copy"], feedback_options=None,
                placeholder="<p class='thread-empty'>Tu pojawi się rozmowa. Zacznij od pytania albo kliknij przykład pod polem.</p>",
            )
            robot_html = gr.HTML(robot.render("idle"), elem_id="robot")

            with gr.Group(elem_id="paywall", visible=False) as paywall_box:
                paywall_html = gr.HTML(_paywall_html(sessions.new_paywall()))
                with gr.Row(elem_id="paywall-actions"):
                    yes_btn = gr.Button("Tak", elem_classes="pw-btn pw-yes")
                    no_btn = gr.Button("Nie", elem_classes="pw-btn")
                    maybe_btn = gr.Button("Chyba dam", elem_classes="pw-btn")

            with gr.Column(elem_id="composer"):
                status_html = gr.HTML(_status_html(_new_state(), MODE_RAG), elem_id="composer-status")
                with gr.Row(elem_id="composer-field", equal_height=True):
                    textbox = gr.Textbox(
                        show_label=False, container=False, lines=1, max_lines=5, scale=1,
                        placeholder="Np.: „Ile punktów ECTS ma Programowanie w języku C?”",
                        elem_id="prompt", autofocus=True,
                    )
                    send_btn = gr.Button("Wyślij", elem_id="send", scale=0, min_width=44)
                with gr.Row(elem_id="chips"):
                    mode = gr.Radio(
                        [MODE_RAG, MODE_NO_RAG], value=MODE_RAG, show_label=False,
                        container=False, elem_id="mode",
                    )
                    example_btns = [
                        gr.Button(label, elem_classes="chip", size="sm", scale=0) for label, _ in EXAMPLES
                    ]

    # --- one place that maps state to every visible piece ----------------------

    def view(st: dict, mode_value: str, robot_kind: str, robot_line: str | None = None,
             busy: bool = False) -> dict:
        pw = st["paywall"]
        locked = sessions.is_locked(pw)
        out = {
            state: st,
            robot_html: robot.render(robot_kind, robot_line),
            status_html: _status_html(st, mode_value),
            paywall_box: gr.Group(visible=locked),
            paywall_html: _paywall_html(pw),
            maybe_btn: gr.Button(visible=sessions.can_choose_maybe(pw)),
            textbox: gr.Textbox(interactive=not (locked or busy)),
            send_btn: gr.Button(interactive=not (locked or busy)),
            sessions_html: _sessions_html(st["id"]),
        }
        return out

    OUTPUTS = [state, robot_html, status_html, paywall_box, paywall_html, maybe_btn,
               textbox, send_btn, sessions_html, chatbot, mode]

    def send(message: str, history: list, st: dict, mode_value: str):
        message = (message or "").strip()
        pw = st["paywall"]
        if sessions.is_locked(pw):  # server-side guard: Enter, API calls, stale tabs
            yield view(st, mode_value, "locked_send") | {chatbot: history}
            return
        if not message:
            yield view(st, mode_value, "idle") | {chatbot: history}
            return

        history = history + [gr.ChatMessage(role="user", content=message)]
        yield view(st, mode_value, "thinking", busy=True) | {chatbot: history, textbox: gr.Textbox(value="", interactive=False)}

        result, error = None, None
        try:
            result = answer(message, use_rag=(mode_value == MODE_RAG))
        except Exception as exc:  # shown to the user instead of a silent UI error
            error = str(exc)
        if result is not None:
            history = history + _reply(result["answer"], result["settings"], result["chunks"])
        else:
            history = history + _reply(f"Błąd: {error}", None, [])

        pw = sessions.count_prompt(pw)
        sid = sessions.save_turn(st["id"], message, result, error, MODE_KEY[mode_value], pw)
        st = {"id": sid, "paywall": pw}
        if sessions.is_locked(pw):
            kind = "paywall_again" if pw["grace_used"] else "paywall"
        else:
            kind = "happy" if result is not None else "error"
        yield view(st, mode_value, kind) | {chatbot: history}

    def choose(choice: str, st: dict, mode_value: str, history: list) -> dict:
        before = st["paywall"]
        if not sessions.is_locked(before):
            return view(st, mode_value, "idle") | {chatbot: history}
        pw = sessions.apply_choice(before, choice)
        st = {"id": st["id"], "paywall": pw}
        sessions.save_paywall(st["id"], pw)
        if choice == sessions.CHOICE_YES:
            kind = "yes"
        elif choice == sessions.CHOICE_MAYBE and pw["grace_used"] and not before["grace_used"]:
            kind = "maybe"
        else:
            kind = "no"
        return view(st, mode_value, kind) | {chatbot: history}

    def new_session(mode_value: str) -> dict:
        return view(_new_state(), mode_value, "idle") | {chatbot: [], textbox: gr.Textbox(value="", interactive=True)}

    def open_session(st: dict, mode_value: str, history: list, evt: gr.EventData) -> dict:
        sid = (evt._data or {}).get("id")
        meta = sessions.get_meta(sid) if sessions.valid_id(sid) else None
        if meta is None:
            return view(st, mode_value, "idle") | {chatbot: history}
        st = {"id": sid, "paywall": dict(meta.get("paywall") or sessions.new_paywall())}
        mode_value = MODE_RAG if meta.get("rag_mode") == "rag" else MODE_NO_RAG
        if sessions.is_locked(st["paywall"]):
            kind, line = ("paywall_again" if st["paywall"]["grace_used"] else "paywall"), None
        else:
            kind, line = "idle", f"Wczytałem sesję „{meta['title']}”. Pytaj dalej, pamiętam, na czym stanęło."
        history = _history_from_events(sessions.load_events(sid))
        return view(st, mode_value, kind, line) | {chatbot: history, mode: mode_value}

    def delete_session(st: dict, mode_value: str, history: list, evt: gr.EventData) -> dict:
        sid = (evt._data or {}).get("id")
        sessions.delete_session(sid)
        if sid == st["id"]:
            return new_session(mode_value)
        return view(st, mode_value, "idle", "Usunięte. Mniej historii, więcej miejsca na nowe pytania.") | {chatbot: history}

    def mode_changed(st: dict, mode_value: str) -> str:
        return _status_html(st, mode_value)

    submit_inputs = [textbox, chatbot, state, mode]
    textbox.submit(send, submit_inputs, OUTPUTS, show_progress="hidden")
    send_btn.click(send, submit_inputs, OUTPUTS, show_progress="hidden")
    for btn, choice in ((yes_btn, sessions.CHOICE_YES), (no_btn, sessions.CHOICE_NO),
                        (maybe_btn, sessions.CHOICE_MAYBE)):
        btn.click(lambda st, m, h, c=choice: choose(c, st, m, h), [state, mode, chatbot], OUTPUTS,
                  show_progress="hidden")
    new_btn.click(new_session, [mode], OUTPUTS, show_progress="hidden")
    hist_btn.click(None, js=TOGGLE_HISTORY_JS)
    focus_btn.click(None, js=TOGGLE_FOCUS_JS)
    sessions_html.open_session(open_session, [state, mode, chatbot], OUTPUTS, show_progress="hidden")
    sessions_html.delete_session(delete_session, [state, mode, chatbot], OUTPUTS, show_progress="hidden")
    mode.change(mode_changed, [state, mode], status_html, show_progress="hidden")
    for btn, (_, question) in zip(example_btns, EXAMPLES):
        btn.click(lambda q=question: q, None, textbox, show_progress="hidden").then(None, js=FOCUS_PROMPT_JS)
    demo.load(lambda: _sessions_html(None), None, sessions_html, show_progress="hidden")


THEME = gr.themes.Base(
    primary_hue="indigo",
    neutral_hue="slate",
    radius_size="lg",
    font=["Inter", "ui-sans-serif", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
)

if __name__ == "__main__":
    demo.launch(
        theme=THEME,
        css=FONT_CSS,
        css_paths=[STATIC / "ui.css"],
        footer_links=[],
        js=APP_JS,
    )

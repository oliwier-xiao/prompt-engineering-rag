"""Brand robot: hand-drawn inline SVG plus a speech bubble with short Polish lines.

The SVG markup never changes between updates, only `data-state` on the wrapper and the bubble
text. Gradio's gr.HTML patches the DOM node by node, so the CSS loops (float, blink, antenna)
keep running when the state switches. Styles live in static/ui.css (prefix `rb-`).
States: idle, thinking, happy, strict.
"""

import html
import itertools
import random

_swap = itertools.cycle(("rb-t0", "rb-t1"))  # alternating class replays the line-change fade

LINES = {
    "idle": [
        "Cześć! Pytaj o sylabusy, ECTS-y i zaliczenia. Wszystkie karty już przeczytałem, Ty nie musisz.",
        "Hej! Kolokwium zdasz sam, ale punkty ECTS policzę za Ciebie.",
        "Siemka! Sylabusy znam lepiej niż plan zajęć na ten tydzień.",
    ],
    "thinking": [
        "Kartkuję sylabusy… chwilka, szukam właściwej strony.",
        "Przeszukuję karty przedmiotów szybciej niż starosta odpisuje na grupie.",
        "Moment, liczę godziny laboratoriów. Na palcach, a mam tylko dwa.",
    ],
    "happy": [
        "Gotowe! Źródła są pod odpowiedzią, sprawdzaj śmiało.",
        "Fakty z karty, nie z korytarza. Zajrzyj w źródła.",
        "Znalazłem! Teraz tylko zdać, ale to już Twoja działka.",
        "Proszę bardzo. Gdyby sylabus był serialem, to był dobry odcinek.",
        "Odpowiedź jest. Prowadzący by mnie pochwalił. Chyba.",
    ],
    "error": [
        "Ups, coś się wysypało. Nawet roboty mają gorsze dni. Spróbuj za chwilę.",
    ],
    "paywall": [
        "Stop! Darmowe pytania się skończyły. Dalej wpuszczam tylko za 5 z projektu.",
    ],
    "paywall_again": [
        "Obiecane jedno pytanie wykorzystane. Teraz przekona mnie już tylko „Tak”.",
    ],
    "no": [
        "Nie? To ja tu poczekam. Mam czas, sesja poprawkowa też poczeka.",
        "Bez piątki ani rusz. Mogę za to pomrugać, tak na zachętę.",
        "Hmm, a może jednak? Pan prowadzący wygląda na kogoś, kto daje piątki.",
    ],
    "maybe": [
        "Nooo dobra, to jeszcze 1 raz poczekam i może Cię przekonam na 5!",
    ],
    "yes": [
        "Jest piątka! Czat odblokowany, pytaj, ile dusza zapragnie!",
    ],
    "locked_send": [
        "Najpierw piątka, potem pytania. Takie są zasady.",
    ],
}

# Which face goes with which line group.
FACE = {
    "idle": "idle", "thinking": "thinking", "happy": "happy", "error": "strict",
    "paywall": "strict", "paywall_again": "strict", "no": "strict", "maybe": "happy",
    "yes": "happy", "locked_send": "strict",
}

SVG = """
<svg class="rb-svg" viewBox="0 0 120 132" role="img" aria-label="Robot asystent sylabusów">
  <defs>
    <linearGradient id="rb-shell" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dfe5f2"/>
    </linearGradient>
    <linearGradient id="rb-glass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#232a4d"/><stop offset="1" stop-color="#0d1230"/>
    </linearGradient>
    <filter id="rb-glow" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="2.2"/>
    </filter>
  </defs>
  <ellipse class="rb-shadow" cx="60" cy="127" rx="26" ry="3.2"/>
  <g class="rb-float">
    <g class="rb-antenna">
      <line x1="60" y1="24" x2="60" y2="11" stroke="#c9d1e4" stroke-width="3" stroke-linecap="round"/>
      <circle class="rb-antenna-tip" cx="60" cy="9" r="4.2"/>
    </g>
    <g class="rb-arm rb-arm-l"><rect x="21" y="88" width="12" height="27" rx="6" fill="url(#rb-shell)" stroke="#cdd5e6"/></g>
    <g class="rb-arm rb-arm-r"><rect x="87" y="88" width="12" height="27" rx="6" fill="url(#rb-shell)" stroke="#cdd5e6"/></g>
    <rect x="51" y="80" width="18" height="9" rx="3" fill="#b8c2d8"/>
    <rect x="35" y="85" width="50" height="35" rx="16" fill="url(#rb-shell)" stroke="#cdd5e6"/>
    <circle class="rb-core" cx="60" cy="101" r="3.4"/>
    <rect x="10" y="44" width="10" height="22" rx="5" fill="#cdd5e6"/>
    <rect x="100" y="44" width="10" height="22" rx="5" fill="#cdd5e6"/>
    <rect x="17" y="22" width="86" height="62" rx="27" fill="url(#rb-shell)" stroke="#cdd5e6"/>
    <rect x="26" y="32" width="68" height="43" rx="19" fill="url(#rb-glass)"/>
    <path d="M36 38 Q48 34 62 35" stroke="#ffffff" stroke-opacity=".18" stroke-width="3" fill="none" stroke-linecap="round"/>
    <g class="rb-face">
      <g class="rb-eye rb-eye-l">
        <rect class="rb-eye-open rb-glow" x="42" y="46" width="10" height="14" rx="5" filter="url(#rb-glow)"/>
        <rect class="rb-eye-open" x="42" y="46" width="10" height="14" rx="5"/>
        <path class="rb-eye-happy" d="M41 55 Q47 47 53 55"/>
        <path class="rb-eye-strict" d="M41 50 L53 54"/>
      </g>
      <g class="rb-eye rb-eye-r">
        <rect class="rb-eye-open rb-glow" x="68" y="46" width="10" height="14" rx="5" filter="url(#rb-glow)"/>
        <rect class="rb-eye-open" x="68" y="46" width="10" height="14" rx="5"/>
        <path class="rb-eye-happy" d="M67 55 Q73 47 79 55"/>
        <path class="rb-eye-strict" d="M79 50 L67 54"/>
      </g>
      <path class="rb-mouth rb-mouth-idle" d="M55 66 Q60 70 65 66"/>
      <path class="rb-mouth rb-mouth-happy" d="M53 64 Q60 73 67 64 Z"/>
      <circle class="rb-mouth rb-mouth-thinking" cx="62" cy="67" r="2"/>
      <path class="rb-mouth rb-mouth-strict" d="M55 68 L65 68"/>
    </g>
  </g>
</svg>
"""

# Head only, for the composer's status strip in reading / focus mode.
MINI_SVG = (
    '<svg viewBox="12 18 96 68" aria-hidden="true">'
    '<rect x="17" y="22" width="86" height="62" rx="27" fill="#ffffff"/>'
    '<rect x="26" y="32" width="68" height="43" rx="19" fill="#141a33"/>'
    '<rect class="st-bot-eye" x="42" y="46" width="10" height="14" rx="5"/>'
    '<rect class="st-bot-eye" x="68" y="46" width="10" height="14" rx="5"/>'
    "</svg>"
)


def pick(kind: str, avoid: str | None = None) -> str:
    """A random line of the given kind, different from `avoid` when possible."""
    options = [line for line in LINES[kind] if line != avoid] or LINES[kind]
    return random.choice(options)


def render(kind: str, line: str | None = None) -> str:
    """Robot + bubble HTML for a line group (see LINES); the face follows FACE[kind]."""
    face = FACE[kind]
    text = html.escape(line or pick(kind))
    dots = '<span class="rb-dots" aria-hidden="true"><i></i><i></i><i></i></span>'
    return (
        f'<div class="rb-wrap" data-state="{face}">'
        f'<div class="rb-bot">{SVG}</div>'
        f'<div class="rb-bubble" role="status" aria-live="polite">'
        f'<p class="rb-text {next(_swap)}">{text}</p>{dots}</div>'
        f"</div>"
    )

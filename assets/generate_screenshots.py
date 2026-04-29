"""
Generate walkthrough screenshot images for the README.
Run: python assets/generate_screenshots.py
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys

OUT_DIR = Path(__file__).parent
W, H_BASE = 900, 600
BG = (248, 249, 250)
HEADER_BG = (30, 41, 59)
TAB_BG = (51, 65, 85)
TAB_ACTIVE = (99, 102, 241)
CARD_BG = (255, 255, 255)
CARD_BORDER = (226, 232, 240)
GREEN_BG = (240, 253, 244)
GREEN_BORDER = (34, 197, 94)
BLUE_BG = (239, 246, 255)
BLUE_BORDER = (59, 130, 246)
YELLOW_BG = (254, 252, 232)
YELLOW_BORDER = (202, 138, 4)
TEXT_DARK = (15, 23, 42)
TEXT_MED = (71, 85, 105)
TEXT_LIGHT = (148, 163, 184)
WHITE = (255, 255, 255)
RED = (239, 68, 68)
GREEN = (34, 197, 94)
INDIGO = (99, 102, 241)


def _font(size=14, bold=False):
    try:
        name = "Arial Bold" if bold else "Arial"
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


def _draw_rounded_rect(draw, xy, radius, fill, outline=None, width=1):
    x1, y1, x2, y2 = xy
    draw.rectangle([x1 + radius, y1, x2 - radius, y2], fill=fill)
    draw.rectangle([x1, y1 + radius, x2, y2 - radius], fill=fill)
    draw.ellipse([x1, y1, x1 + 2*radius, y1 + 2*radius], fill=fill)
    draw.ellipse([x2 - 2*radius, y1, x2, y1 + 2*radius], fill=fill)
    draw.ellipse([x1, y2 - 2*radius, x1 + 2*radius, y2], fill=fill)
    draw.ellipse([x2 - 2*radius, y2 - 2*radius, x2, y2], fill=fill)
    if outline:
        draw.arc([x1, y1, x1+2*radius, y1+2*radius], 180, 270, fill=outline, width=width)
        draw.arc([x2-2*radius, y1, x2, y1+2*radius], 270, 0, fill=outline, width=width)
        draw.arc([x1, y2-2*radius, x1+2*radius, y2], 90, 180, fill=outline, width=width)
        draw.arc([x2-2*radius, y2-2*radius, x2, y2], 0, 90, fill=outline, width=width)
        draw.line([x1+radius, y1, x2-radius, y1], fill=outline, width=width)
        draw.line([x1+radius, y2, x2-radius, y2], fill=outline, width=width)
        draw.line([x1, y1+radius, x1, y2-radius], fill=outline, width=width)
        draw.line([x2, y1+radius, x2, y2-radius], fill=outline, width=width)


def _header(draw, title, subtitle=""):
    draw.rectangle([0, 0, W, 70], fill=HEADER_BG)
    draw.text((20, 12), title, fill=WHITE, font=_font(18, bold=True))
    if subtitle:
        draw.text((20, 42), subtitle, fill=TEXT_LIGHT, font=_font(12))


def _tabs(draw, labels, active_idx):
    x = 20
    y = 75
    for i, label in enumerate(labels):
        bg = TAB_ACTIVE if i == active_idx else TAB_BG
        tw = len(label) * 8 + 24
        _draw_rounded_rect(draw, (x, y, x+tw, y+30), 6, bg)
        draw.text((x+12, y+7), label, fill=WHITE, font=_font(11, bold=(i==active_idx)))
        x += tw + 8


def _metric_card(draw, x, y, label, value, color=INDIGO):
    _draw_rounded_rect(draw, (x, y, x+160, y+70), 8, CARD_BG, CARD_BORDER)
    draw.text((x+12, y+10), label, fill=TEXT_MED, font=_font(11))
    draw.text((x+12, y+32), value, fill=color, font=_font(22, bold=True))


def _badge(draw, x, y, text, bg, fg):
    tw = len(text) * 7 + 16
    _draw_rounded_rect(draw, (x, y, x+tw, y+22), 6, bg)
    draw.text((x+8, y+4), text, fill=fg, font=_font(11, bold=True))
    return tw + 6


def _expander(draw, x, y, w, title, lines, icon="▼", bg=CARD_BG, border=CARD_BORDER):
    h = 28 + len(lines) * 18 + 8
    _draw_rounded_rect(draw, (x, y, x+w, y+h), 6, bg, border)
    draw.text((x+10, y+7), f"{icon} {title}", fill=TEXT_DARK, font=_font(12, bold=True))
    for i, line in enumerate(lines):
        draw.text((x+20, y+30 + i*18), line, fill=TEXT_MED, font=_font(11))
    return h + 6


# ──────────────────────────────────────────
# Screenshot 1 — RAG Retrieval tab
# ──────────────────────────────────────────

def make_rag_screenshot():
    img = Image.new("RGB", (W, 660), BG)
    draw = ImageDraw.Draw(img)

    _header(draw, "🎮 AI Game Bug Investigator", "Module 1 extended — RAG retrieval + agentic bug analysis + reliability testing")
    _tabs(draw, ["▶️  Play the Game", "🔍  AI Bug Analyzer", "📊  Reliability Evaluator"], 1)

    draw.text((20, 120), "AI Bug Analyzer", fill=TEXT_DARK, font=_font(18, bold=True))
    draw.text((20, 148), "Paste any Python game code below to retrieve matching bugs from the knowledge base.", fill=TEXT_MED, font=_font(12))

    # Code input area
    _draw_rounded_rect(draw, (20, 170, 880, 280), 6, WHITE, CARD_BORDER)
    draw.text((32, 182), "def check_guess(guess, secret):", fill=(99, 102, 241), font=_font(12))
    draw.text((32, 200), "    if guess == secret:", fill=TEXT_DARK, font=_font(12))
    draw.text((32, 218), "        return 'Win'", fill=TEXT_DARK, font=_font(12))
    draw.text((32, 236), "    if guess > secret:", fill=TEXT_DARK, font=_font(12))
    draw.text((32, 254), "        return 'Too Low'   # BUG: should be Too High", fill=(239, 68, 68), font=_font(12))

    # RAG button (highlighted as clicked)
    _draw_rounded_rect(draw, (20, 290, 200, 318), 6, INDIGO)
    draw.text((32, 298), "🗂 RAG Retrieval Only", fill=WHITE, font=_font(12, bold=True))
    _draw_rounded_rect(draw, (210, 290, 440, 318), 6, (100, 116, 139))
    draw.text((222, 298), "🤖 Full AI Analysis (RAG + Agent)", fill=WHITE, font=_font(12))

    draw.text((20, 334), "📚 Retrieved Bug Patterns", fill=TEXT_DARK, font=_font(14, bold=True))

    # Result cards
    y = 358
    y += _expander(draw, 20, y, 860, "Swapped High/Low Hints — relevance: 0.847", [
        "Category: Logic Error",
        "Description: The directional hints for 'Too High' and 'Too Low' are reversed,",
        "  so the player gets wrong feedback.",
        "Pattern:  if guess > secret: return 'Too Low'",
        "Fix: Ensure guess > secret maps to 'Too High' and guess < secret to 'Too Low'.",
    ], "▼", GREEN_BG, GREEN_BORDER)

    y += _expander(draw, 20, y, 860, "Score Adds Points on Wrong Guess — relevance: 0.341", [
        "Category: Logic Error",
        "Description: Score logic applies a bonus on even-numbered attempts for wrong guesses.",
    ], "▶", BG, CARD_BORDER)

    img.save(OUT_DIR / "screenshot_rag.png")
    print("✅ screenshot_rag.png")


# ──────────────────────────────────────────
# Screenshot 2 — Full AI analysis results
# ──────────────────────────────────────────

def make_agent_screenshot():
    img = Image.new("RGB", (W, 720), BG)
    draw = ImageDraw.Draw(img)

    _header(draw, "🎮 AI Game Bug Investigator", "Module 1 extended — RAG retrieval + agentic bug analysis + reliability testing")
    _tabs(draw, ["▶️  Play the Game", "🔍  AI Bug Analyzer", "📊  Reliability Evaluator"], 1)

    draw.text((20, 120), "AI Bug Analyzer — Analysis Results", fill=TEXT_DARK, font=_font(18, bold=True))

    # Metrics row
    _metric_card(draw, 20, 150, "Bugs Found", "1", RED)
    _metric_card(draw, 200, 150, "Confidence", "87%", GREEN)
    _metric_card(draw, 380, 150, "Analysis Time", "4.8s", INDIGO)

    # Retrieved patterns
    draw.text((20, 238), "📚 RAG — Retrieved Bug Patterns", fill=TEXT_DARK, font=_font(13, bold=True))
    y = 262
    y += _expander(draw, 20, y, 860, "Off-by-One Counter Initialization (score: 0.923)", [
        "A counter is initialized to 1 instead of 0, consuming the first action slot.",
        "Pattern:  attempts = 1",
        "Fix: Initialize the counter to 0 so the first real action is correctly counted.",
    ], "▼", GREEN_BG, GREEN_BORDER)

    # Agent steps
    draw.text((20, y + 6), "🔄 Agent Reasoning Steps", fill=TEXT_DARK, font=_font(13, bold=True))
    y += 28
    for step in [
        "Step 1: Tool call: retrieve_similar_bugs(['query'])",
        "Step 2: Tool call: analyze_code(['code', 'known_patterns'])",
        "Step 3: Tool call: generate_fix(['original_code', 'findings'])",
        "Step 4: Final answer: The code initializes `attempts = 1` which causes...",
    ]:
        _draw_rounded_rect(draw, (20, y, 860, y+22), 4, (241, 245, 249), CARD_BORDER)
        draw.text((28, y+5), step, fill=TEXT_MED, font=_font(11))
        y += 28

    # Bug finding
    draw.text((20, y + 8), "🐛 Bug Findings", fill=TEXT_DARK, font=_font(13, bold=True))
    y += 32
    y += _expander(draw, 20, y, 860, "🔴  Off-by-One Counter Initialization", [
        "Severity: high",
        "Line hint: attempts = 1",
        "The variable `attempts` starts at 1 instead of 0. This means the player loses",
        "their first attempt before making any guess.",
    ], "▼", (254, 242, 242), (239, 68, 68))

    # Fix
    draw.text((20, y + 6), "✅ Suggested Fix", fill=TEXT_DARK, font=_font(13, bold=True))
    y += 30
    _draw_rounded_rect(draw, (20, y, 860, y+60), 6, (15, 23, 42), None)
    draw.text((32, y+8), "attempts = 0   # fixed: start at 0, not 1", fill=(134, 239, 172), font=_font(12))
    draw.text((32, y+26), "max_attempts = 5", fill=(147, 197, 253), font=_font(12))
    draw.text((32, y+44), "while attempts < max_attempts:", fill=(147, 197, 253), font=_font(12))

    img.save(OUT_DIR / "screenshot_agent.png")
    print("✅ screenshot_agent.png")


# ──────────────────────────────────────────
# Screenshot 3 — Reliability Evaluator
# ──────────────────────────────────────────

def make_evaluator_screenshot():
    img = Image.new("RGB", (W, 680), BG)
    draw = ImageDraw.Draw(img)

    _header(draw, "🎮 AI Game Bug Investigator", "Module 1 extended — RAG retrieval + agentic bug analysis + reliability testing")
    _tabs(draw, ["▶️  Play the Game", "🔍  AI Bug Analyzer", "📊  Reliability Evaluator"], 2)

    draw.text((20, 120), "Reliability Evaluator", fill=TEXT_DARK, font=_font(18, bold=True))
    draw.text((20, 148), "Runs 6 predefined test cases and reports pass/fail, confidence, and latency.", fill=TEXT_MED, font=_font(12))

    _draw_rounded_rect(draw, (20, 170, 860, 196), 6, BLUE_BG, BLUE_BORDER)
    draw.text((32, 179), "ℹ  RAG-only mode is fast and free — no API key needed.", fill=(30, 64, 175), font=_font(12))

    # Run button
    _draw_rounded_rect(draw, (20, 204, 200, 230), 6, INDIGO)
    draw.text((32, 211), "▶️  Run Evaluation", fill=WHITE, font=_font(12, bold=True))

    # Metrics
    _metric_card(draw, 20, 244, "Tests Passed", "5/6", GREEN)
    _metric_card(draw, 200, 244, "Pass Rate", "83%", GREEN)
    _metric_card(draw, 380, 244, "Avg Confidence", "0.95", INDIGO)
    _metric_card(draw, 560, 244, "Total Time", "0.1s", (100, 116, 139))

    draw.text((20, 328), "Test Case Results", fill=TEXT_DARK, font=_font(14, bold=True))

    cases = [
        ("✅", "tc_off_by_one", "Off-by-one counter initialization", "confidence: 1.000", True),
        ("✅", "tc_swapped_hints", "Swapped high/low hints", "confidence: 1.000", True),
        ("✅", "tc_type_coercion", "Type coercion — secret to string", "confidence: 0.718", True),
        ("✅", "tc_hardcoded_range", "Hardcoded range ignoring difficulty", "confidence: 1.000", True),
        ("✅", "tc_incomplete_reset", "New game resets secret but not all", "confidence: 1.000", True),
        ("❌", "tc_clean_code", "Correct code — should report none", "confidence: 1.000 (false positive)", False),
    ]

    y = 352
    for icon, tid, desc, conf, passed in cases:
        row_bg = GREEN_BG if passed else (254, 242, 242)
        row_border = GREEN_BORDER if passed else RED
        _draw_rounded_rect(draw, (20, y, 860, y+38), 6, row_bg, row_border)
        draw.text((32, y+4), f"{icon}  [{tid}]", fill=TEXT_DARK, font=_font(11, bold=True))
        draw.text((200, y+4), desc, fill=TEXT_MED, font=_font(11))
        draw.text((650, y+4), conf, fill=TEXT_LIGHT, font=_font(10))
        y += 44

    img.save(OUT_DIR / "screenshot_evaluator.png")
    print("✅ screenshot_evaluator.png")


# ──────────────────────────────────────────
# Screenshot 4 — Play tab
# ──────────────────────────────────────────

def make_play_screenshot():
    img = Image.new("RGB", (W, 500), BG)
    draw = ImageDraw.Draw(img)

    _header(draw, "🎮 AI Game Bug Investigator", "Module 1 extended — RAG retrieval + agentic bug analysis + reliability testing")
    _tabs(draw, ["▶️  Play the Game", "🔍  AI Bug Analyzer", "📊  Reliability Evaluator"], 0)

    draw.text((20, 120), "Number Guessing Game", fill=TEXT_DARK, font=_font(18, bold=True))
    draw.text((20, 148), "The original game from Module 1 — fully debugged and playable.", fill=TEXT_MED, font=_font(12))

    _metric_card(draw, 20, 175, "Range", "1 – 100", INDIGO)
    _metric_card(draw, 200, 175, "Attempts allowed", "8", (100, 116, 139))

    draw.text((20, 264), "Guess a number between 1 and 100:", fill=TEXT_DARK, font=_font(12))
    _draw_rounded_rect(draw, (20, 284, 300, 312), 6, WHITE, CARD_BORDER)
    draw.text((32, 292), "42", fill=TEXT_DARK, font=_font(13))

    _draw_rounded_rect(draw, (20, 322, 300, 350), 6, BLUE_BG, BLUE_BORDER)
    draw.text((32, 330), "ℹ  Attempts left: 7", fill=(30, 64, 175), font=_font(12))

    _draw_rounded_rect(draw, (20, 358, 160, 386), 6, INDIGO)
    draw.text((32, 365), "Submit Guess 🚀", fill=WHITE, font=_font(12, bold=True))
    _draw_rounded_rect(draw, (170, 358, 310, 386), 6, (100, 116, 139))
    draw.text((182, 365), "New Game 🔁", fill=WHITE, font=_font(12))

    _draw_rounded_rect(draw, (20, 400, 860, 428), 6, YELLOW_BG, YELLOW_BORDER)
    draw.text((32, 409), "📈 Go HIGHER!", fill=(92, 69, 9), font=_font(13, bold=True))

    img.save(OUT_DIR / "screenshot_play.png")
    print("✅ screenshot_play.png")


if __name__ == "__main__":
    make_rag_screenshot()
    make_agent_screenshot()
    make_evaluator_screenshot()
    make_play_screenshot()
    print("\nAll screenshots saved to assets/")

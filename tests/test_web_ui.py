from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def read(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


def test_modal_helper_is_loaded_everywhere_modals_open():
    for page in ("index.html", "lite.html", "agents.html"):
        html = read(page)
        assert 'src="/modal.js' in html, page
        assert 'id="main"' in html and 'class="skip-link"' in html, page


def test_modal_helper_handles_escape_and_focus_trap():
    js = read("modal.js")
    assert 'event.key === "Escape"' in js
    assert "lastFocused.focus()" in js
    assert 'event.key !== "Tab"' in js


def test_modals_use_the_helper_in_pages():
    assert "GuiaModal.open(els.settingsModal)" in read("app.js")
    assert "GuiaModal.close(els.settingsModal)" in read("app.js")
    assert "GuiaModal.open(els.agentModal)" in read("agents.js")
    assert "GuiaModal.open(els.runModal)" in read("agents.js")


def test_keyboard_and_reduced_motion_styles_exist():
    css = read("styles.css")
    assert ":focus-visible" in css
    assert "prefers-reduced-motion" in css
    assert "min-width: 0" in css
    assert "overflow-y: auto" in css
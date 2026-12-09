from __future__ import annotations

import html
import textwrap
import streamlit as st

ACCENT = "#0F766E"
ACCENT_SOFT = "#F0FDFA"
BORDER = "#E2E8F0"
MUTED = "#64748B"
INK = "#1E293B"

def render_html(content: str) -> None:
    st.html(textwrap.dedent(content).strip())

def page_header(eyebrow: str, title: str, subtitle: str, chip_label: str | None = None, chip_value: str | None = None) -> None:
    chip = ""
    if chip_label and chip_value:
        chip = f"""
            <div class="em-chip">
                <span>{html.escape(chip_label)}</span>
                <strong>{html.escape(chip_value)}</strong>
            </div>
        """
    has_subtitle = bool((subtitle or "").strip())
    subtitle_html = f'<p class="em-subtitle">{html.escape(subtitle)}</p>' if has_subtitle else ""
    header_class = "em-page-header" + ("" if has_subtitle else " no-subtitle")
    render_html(
        f"""
        <div class="{header_class}">
            <div>
                <div class="em-eyebrow">{html.escape(eyebrow)}</div>
                <h1 class="em-title">{html.escape(title)}</h1>
                {subtitle_html}
            </div>
            {chip}
        </div>
        """
    )

def section_heading(eyebrow: str, title: str, subtitle: str = "") -> None:
    render_html(
        f"""
        <div class="em-section">
            <div class="em-section-eyebrow">{html.escape(eyebrow)}</div>
            <h2>{html.escape(title)}</h2>
            {f'<p>{html.escape(subtitle)}</p>' if subtitle else ''}
        </div>
        """
    )

def metric_card(label: str, value: str, note: str = "", tone: str = "teal") -> str:
    tone = tone if tone in {"teal", "slate", "amber", "rose"} else "teal"
    return f"""
        <div class="em-stat tone-{tone}">
            <div class="em-stat-label">{html.escape(label)}</div>
            <div class="em-stat-value">{html.escape(str(value))}</div>
            <div class="em-stat-note">{html.escape(note)}</div>
        </div>
    """

def empty_state(title: str, message: str) -> None:
    render_html(
        f"""
        <div class="em-empty">
            <div class="em-empty-mark"></div>
            <strong>{html.escape(title)}</strong>
            <p>{html.escape(message)}</p>
        </div>
        """
    )

def flash(message: str, kind: str = "success") -> None:
    st.session_state["_em_flash"] = {"message": message, "kind": kind}

def show_flash() -> None:
    data = st.session_state.pop("_em_flash", None)
    if not data:
        return
    kind = data.get("kind", "success")
    message = data.get("message", "")
    if kind == "success":
        st.success(message)
    elif kind == "warning":
        st.warning(message)
    elif kind == "error":
        st.error(message)
    else:
        st.info(message)

def status_badge(status: str) -> str:
    key = (status or "").strip().lower().replace(" ", "-")
    cls = {
        "active": "ok",
        "inactive": "muted",
    }.get(key, "muted")
    return f'<span class="em-badge {cls}">{html.escape(status or "-")}</span>'

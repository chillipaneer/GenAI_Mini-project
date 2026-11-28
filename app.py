"""AI Trip Planner - Streamlit app powered by Groq.

The API key is read server-side only (environment / .env / Streamlit secrets)
and is never rendered in the UI. Requests go through plain httpx, so no Groq
SDK (and no pandas-dependent import) is needed.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterator

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
REQUEST_TIMEOUT = httpx.Timeout(connect=10.0, read=90.0, write=10.0, pool=10.0)

SYSTEM_PROMPT = (
    "You are an expert travel planner. Create practical, well-structured, "
    "and realistic travel itineraries in clean Markdown."
)

BUDGETS = ["Budget", "Mid-range", "Luxury"]
PACES = ["Relaxed", "Balanced", "Packed"]
INTERESTS = ["Food", "Culture", "Nature", "Adventure", "Shopping", "Nightlife", "History"]

ERROR_MESSAGES = {
    401: "The API key was rejected. Check GROQ_API_KEY on the server.",
    403: "Access to the model was denied for this API key.",
    404: "The configured model was not found. Check GROQ_MODEL.",
    429: "Rate limit reached. Please wait a moment and try again.",
}


class PlannerError(Exception):
    """User-safe error (never contains secrets or raw upstream bodies)."""


@dataclass(frozen=True)
class TripRequest:
    origin: str
    destination: str
    start_date: date
    days: int
    travelers: int
    budget: str
    pace: str
    interests: tuple[str, ...]
    notes: str

    @property
    def title(self) -> str:
        return f"{self.days}-Day {self.destination.title()} Itinerary"

    @property
    def summary(self) -> str:
        return f"{self.travelers} traveler(s) · {self.budget} · {self.pace} pace"


# ---------------- Config ----------------
def get_api_key() -> str:
    """Server-side lookup only: env/.env first, then Streamlit secrets."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("GROQ_API_KEY", "")).strip()
    except Exception:
        return ""


# ---------------- Prompt ----------------
def build_prompt(trip: TripRequest) -> str:
    interests = ", ".join(trip.interests) or "general sightseeing"
    return f"""Create a detailed {trip.days}-day trip plan.

Trip details:
- From: {trip.origin or "Not specified"}
- Destination: {trip.destination}
- Start date: {trip.start_date.strftime("%A, %d %b %Y")}
- Duration: {trip.days} days
- Travelers: {trip.travelers}
- Budget level: {trip.budget}
- Pace: {trip.pace}
- Interests: {interests}
- Extra notes: {trip.notes or "None"}

Format the response in Markdown with these exact sections:
1. **Overview** - Why this trip is great, highlights, and weather/season notes for the dates.
2. **Getting There & Around** - Practical intercity and local transport options.
3. **Where to Stay** - 2-3 recommended areas or stay types matching the budget.
4. **Day-by-Day Itinerary** - Morning / Afternoon / Evening schedule for each day, grouping nearby spots with a food suggestion.
5. **Estimated Budget** - Rough per-person cost breakdown (stay, food, transport, activities) in INR (plus local currency if abroad).
6. **Packing & Safety Tips** - Short, practical advice.
7. **Local Etiquette & Must-Try Foods** - Cultural tips and signature dishes.

Be specific and realistic. Note that opening hours and prices are approximate and should be verified before travel."""


# ---------------- API ----------------
def stream_trip_plan(api_key: str, prompt: str) -> Iterator[str]:
    """Yield itinerary text chunks from Groq's streaming chat API."""
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": MODEL_NAME,
        "temperature": 0.7,
        "stream": True,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }

    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            with client.stream("POST", API_URL, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    raise PlannerError(
                        ERROR_MESSAGES.get(
                            resp.status_code,
                            f"The AI service returned an error (HTTP {resp.status_code}).",
                        )
                    )
                for line in resp.iter_lines():
                    if not line.startswith("data: "):
                        continue
                    data = line[6:].strip()
                    if data == "[DONE]":
                        return
                    try:
                        delta = json.loads(data)["choices"][0]["delta"].get("content")
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
                    if delta:
                        yield delta
    except httpx.TimeoutException as exc:
        raise PlannerError("The request timed out. Please try again.") from exc
    except httpx.HTTPError as exc:
        raise PlannerError("Could not reach the AI service. Check your connection.") from exc


def render_stream(chunks: Iterator[str]) -> str:
    """Render streamed Markdown live and return the full text."""
    placeholder = st.empty()
    text = ""
    for chunk in chunks:
        text += chunk
        placeholder.markdown(text + "▌")
    placeholder.markdown(text)
    return text


# ---------------- UI ----------------
def inject_styles() -> None:
    st.markdown(
        """
        <style>
            #MainMenu, footer {visibility: hidden;}
            .block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 780px;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def trip_form() -> TripRequest | None:
    with st.form("trip_form", border=True):
        col1, col2 = st.columns(2)
        with col1:
            origin = st.text_input("From", placeholder="e.g., Lucknow")
            start_date = st.date_input(
                "Start date",
                value=date.today() + timedelta(days=14),
                min_value=date.today(),
            )
            budget = st.selectbox("Budget", BUDGETS, index=1)
        with col2:
            destination = st.text_input("Destination", placeholder="e.g., Jaipur")
            days = st.number_input("Days", min_value=1, max_value=30, value=4)
            travelers = st.number_input("Travelers", min_value=1, max_value=20, value=2)

        pace = st.select_slider("Pace", options=PACES, value="Balanced")
        interests = st.multiselect("Interests", INTERESTS, default=["Food", "Culture"])
        notes = st.text_input(
            "Preferences or notes (optional)",
            placeholder="e.g., Vegetarian food only, family-friendly, avoid crowds",
        )
        submitted = st.form_submit_button(
            "✨ Plan My Trip", type="primary", use_container_width=True
        )

    if not submitted:
        return None
    if not destination.strip():
        st.error("Please enter a destination.")
        return None

    return TripRequest(
        origin=origin.strip(),
        destination=destination.strip(),
        start_date=start_date,
        days=int(days),
        travelers=int(travelers),
        budget=budget,
        pace=pace,
        interests=tuple(interests),
        notes=notes.strip(),
    )


def show_header(title: str, summary: str) -> None:
    st.divider()
    st.subheader(f"🗺️ {title}")
    st.caption(summary)


def generate(trip: TripRequest, api_key: str) -> None:
    show_header(trip.title, trip.summary)
    try:
        plan = render_stream(stream_trip_plan(api_key, build_prompt(trip)))
    except PlannerError as exc:
        st.error(f"Could not generate itinerary: {exc}")
        return
    if not plan.strip():
        st.error("The AI returned an empty response. Please try again.")
        return
    st.session_state["plan"] = {
        "text": plan,
        "title": trip.title,
        "summary": trip.summary,
        "slug": trip.destination.lower().replace(" ", "_"),
    }


def show_saved_plan() -> None:
    saved = st.session_state["plan"]
    show_header(saved["title"], saved["summary"])
    st.markdown(saved["text"])


def download_button() -> None:
    saved = st.session_state["plan"]
    st.download_button(
        "⬇️ Download Itinerary (.md)",
        data=saved["text"],
        file_name=f"{saved['slug']}_itinerary.md",
        mime="text/markdown",
        use_container_width=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="AI Trip Planner",
        page_icon="🧭",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    inject_styles()

    st.title("🧭 AI Trip Planner")
    st.write("Plan a personalized, day-by-day travel itinerary in seconds.")

    trip = trip_form()
    api_key = get_api_key()

    if trip:
        if api_key:
            generate(trip, api_key)
        else:
            st.error("The service isn't configured yet. Please contact the app owner.")
    elif "plan" in st.session_state:
        show_saved_plan()

    if "plan" in st.session_state:
        download_button()


main()
# 🧭 AI Trip Planner

A Generative AI web application built with **Python**, **Streamlit**, and the **Groq API** that generates personalized, day-by-day travel itineraries in seconds.

---

## ✨ Features

- **Custom Trip Configuration:** Tailor plans by origin city, destination, start date, trip duration, number of travelers, budget tier, travel pace, interests (e.g., Food, Culture), and extra notes (such as dietary preferences or family constraints).
- **Comprehensive 7-Section Travel Guide:** Generates structured Markdown itineraries covering:
  1. **Overview** — Trip highlights and seasonal/weather notes.
  2. **Getting There & Around** — Practical intercity and local transit options.
  3. **Where to Stay** — Recommended neighborhoods and stay types matched to your budget.
  4. **Day-by-Day Itinerary** — Morning, afternoon, and evening activities with nearby attractions and food suggestions.
  5. **Estimated Budget** — Per-person cost breakdown in **INR** (plus local currency when traveling abroad) across stay, food, transport, and activities.
  6. **Packing & Safety Tips** — Practical, destination-specific essentials.
  7. **Local Etiquette & Must-Try Foods** — Cultural tips and local dishes.
- **Interactive Model Controls:** Configure your Groq API key, model ID (defaulting to `openai/gpt-oss-120b`), and creativity (`temperature`) directly from the sidebar.
- **One-Click Markdown Export:** Download the generated itinerary directly as a `.md` file (e.g., `jaipur_itinerary.md`).

---

## 🛠️ Tech Stack

- **Frontend / App Framework:** [Streamlit](https://streamlit.io/)
- **LLM Inference:** [Groq Python SDK](https://console.groq.com/)
- **Environment Management:** `python-dotenv`
- **Language:** Python 3.10+

---

## 📁 Project Structure

```text
├── app.py              # Main Streamlit application & Groq integration
├── requirements.txt    # Python dependencies (streamlit, groq, python-dotenv)
├── .env                # Local environment variables (not tracked in Git)
└── .gitignore          # Excludes venv/, .env, and __pycache__/
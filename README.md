# 🧭 CareerCompass AI

An AI powered career development platform for students. It turns a student's profile (year, interests, skills, goal and available time) into career suggestions, a skill-gap analysis, a personalised study roadmap, project ideas and a progress dashboard.

## 🚀 Live app

**Try it here:** https://career-compass-ai-hack.streamlit.app/

## 🎥 Demo video

**Screen recording of the working project:** (https://drive.google.com/file/d/1kbgD6T5C12tmcq1cHtJ9zq9kMjJXJs0x/view)

## Features

1. **User onboarding**: profile with course, year, interests, skills, goal, hours per week and number of weeks.
2. **Skill assessment**: self-rating of each skill from 1 to 5.
3. **Career exploration**: AI suggests 4 career paths with a match %, why each fits, key skills and a first step.
4. **AI skill-gap analysis**: for a target role, shows readiness %, skills the student already has, gaps with priority, and what to develop.
5. **Personalised roadmap**: a phase-by-phase plan built around the student's hours per week and weeks available.
6. **Project recommendations**: 3 projects matched to the student's level.
7. **Progress dashboard**: tick off roadmap tasks and see overall and per-phase progress plus a skill chart.

Every AI answer is generated from the student's own profile, so two students get different results. Progress is saved locally in `data/user_data.json`.

## Tech stack

- Python 3.9+
- [Streamlit](https://streamlit.io) for the web UI
- Google Gemini API through the `google-genai` SDK
- `python-dotenv` for loading the API key, `pandas` for tables and charts

## AI tools, APIs and services used

| Tool | How it is used |
|---|---|
| Google Gemini API (`gemini-2.5-flash`, with fallbacks) | Powers career suggestions, skill-gap analysis, roadmap and project recommendations |
| Claude (Anthropic) | AI assistant used to help write and debug the code (vibe coding) |
| Streamlit | Open-source UI framework |
| Google AI Studio | Used to create the free Gemini API key |

## Setup

1. Install Python 3.9 or newer.
2. Open a terminal in this folder and install the requirements:
   ```
   pip install -r requirements.txt
   ```
3. Get a free Gemini API key at https://aistudio.google.com.
4. Copy `.env.example` to a new file named `.env` and paste your key:
   ```
   GEMINI_API_KEY=your_key_here
   ```
5. Run the app:
   ```
   streamlit run app.py
   ```
6. Open http://localhost:8501 if the browser doesn't open by itself.

## How to use

Go through the pages in the sidebar in order: Profile, Skill assessment, Career explorer, Skill-gap analysis, Roadmap & projects, Progress dashboard.

## Project structure

```
app.py             # the whole Streamlit app
requirements.txt   # Python dependencies
.env.example       # template for the API key (the real .env is not uploaded)
.gitignore         # keeps .env and local data out of GitHub
```

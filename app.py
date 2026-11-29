"""CareerCompass AI - an AI powered career development platform for students.

Features: onboarding, skill assessment, career exploration, AI skill-gap analysis,
personalised roadmap, project recommendations and a progress dashboard.
All AI answers come from Google Gemini and are built from the student's own profile.
"""
import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

st.set_page_config(page_title="CareerCompass AI", page_icon="🧭", layout="wide")

DATA_FILE = Path(__file__).parent / "data" / "user_data.json"
# Saving to a file is only turned on locally (SAVE_LOCALLY=true in .env).
# When hosted online it stays off, so visitors never see each other's data.
SAVE_LOCALLY = os.getenv("SAVE_LOCALLY", "").lower() == "true"
# The first model that works is used. Set GEMINI_MODEL in .env to force one.
MODELS = [
    m
    for m in [os.getenv("GEMINI_MODEL"), "gemini-2.5-flash", "gemini-3.5-flash", "gemini-2.5-flash-lite"]
    if m
]
YEARS = ["1st year", "2nd year", "3rd year", "4th year", "Graduate"]
PAGES = [
    "1. Profile",
    "2. Skill assessment",
    "3. Career explorer",
    "4. Skill-gap analysis",
    "5. Roadmap & projects",
    "6. Progress dashboard",
]

SYSTEM_PROMPT = (
    "You are CareerCompass, a friendly and practical career mentor for college students in India. "
    "Always personalise every answer to the student's profile: mention their actual skills, interests, "
    "year, target role and available time. Be specific and realistic, never generic. "
    "Reply with valid JSON only, with no markdown and no extra text."
)

# ----------------------------------------------------------------------------
# Data storage (saved to a local JSON file so progress is not lost)
# ----------------------------------------------------------------------------


def default_data():
    return {
        "profile": {},
        "skill_ratings": {},
        "careers": [],
        "target_role": "",
        "gap": None,
        "roadmap": None,
        "roadmap_id": 0,
        "done": {},
    }


def load_data():
    data = default_data()
    if not SAVE_LOCALLY:
        return data
    try:
        if DATA_FILE.exists():
            data.update(json.loads(DATA_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return data


def save_data():
    if not SAVE_LOCALLY:
        return
    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(st.session_state.data, indent=2), encoding="utf-8")
    except Exception:
        pass  # saving is a convenience, the app still works without it


if "data" not in st.session_state:
    st.session_state.data = load_data()
data = st.session_state.data

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def split_list(text):
    return [x.strip() for x in re.split(r"[,\n]", text or "") if x.strip()]


def get_api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["GEMINI_API_KEY"]  # used when hosted on Streamlit Cloud
    except Exception:
        return None


def parse_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    return json.loads(text)


def ask_ai(prompt):
    """Send a prompt to Gemini and return the parsed JSON answer (or None on failure)."""
    key = get_api_key()
    if not key:
        st.error("GEMINI_API_KEY is missing. Add it to your .env file (see README) and restart the app.")
        return None
    client = genai.Client(api_key=key)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        temperature=0.7,
    )
    errors = []
    for model in MODELS:
        for attempt in range(2):  # one retry helps with temporary Google errors
            try:
                response = client.models.generate_content(model=model, contents=prompt, config=config)
                return parse_json(response.text)
            except Exception as e:
                errors.append(f"{model}: {str(e)[:250]}")
                time.sleep(2)
    st.error("The AI request failed.\n\n" + "\n\n".join(errors))
    return None


def profile_summary():
    p = data["profile"]
    ratings = ", ".join(f"{s} ({r}/5)" for s, r in data["skill_ratings"].items()) or "not rated yet"
    return (
        f"Name: {p.get('name', 'Student')}\n"
        f"Course: {p.get('course', '')}, {p.get('year', '')}\n"
        f"Interests: {p.get('interests', '')}\n"
        f"Current skills: {p.get('skills', '')}\n"
        f"Self-rated skill levels: {ratings}\n"
        f"Career goal: {p.get('goal', 'not sure')}\n"
        f"Time available: {p.get('hours', 10)} hours per week for {p.get('weeks', 12)} weeks"
    )


def require_profile():
    if not data["profile"].get("name"):
        st.warning("Please complete your profile first (page 1).")
        return False
    return True


def all_tasks():
    """Flat list of (task_id, phase_index, text) for the current roadmap."""
    tasks = []
    roadmap = data.get("roadmap")
    if roadmap:
        for pi, phase in enumerate(roadmap.get("phases", [])):
            for ti, task in enumerate(phase.get("tasks", [])):
                tasks.append((f"{pi}-{ti}", pi, task))
    return tasks


def progress_percent():
    tasks = all_tasks()
    if not tasks:
        return 0
    done = sum(1 for tid, _, _ in tasks if data["done"].get(tid))
    return round(100 * done / len(tasks))


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------


def page_profile():
    st.header("👋 Welcome! Tell us about yourself")
    st.caption("Everything the AI suggests is built from this profile.")
    p = data["profile"]
    with st.form("profile_form"):
        name = st.text_input("Your name", p.get("name", ""))
        c1, c2 = st.columns(2)
        course = c1.text_input("Course / branch", p.get("course", "B.Tech CSE"))
        year = c2.selectbox("Year", YEARS, index=YEARS.index(p["year"]) if p.get("year") in YEARS else 1)
        interests = st.text_area(
            "Interests (comma separated)", p.get("interests", ""), placeholder="AI, problem solving, design"
        )
        skills = st.text_input(
            "Your current skills (comma separated)", p.get("skills", ""), placeholder="Python, basic maths, HTML"
        )
        goal = st.text_input("Career goal (or write 'not sure')", p.get("goal", "not sure"))
        c3, c4 = st.columns(2)
        hours = c3.slider("Hours you can study per week", 2, 40, int(p.get("hours", 10)))
        weeks = c4.slider("Weeks you have", 2, 24, int(p.get("weeks", 12)))
        submitted = st.form_submit_button("💾 Save profile", type="primary")
    if submitted:
        if not name.strip():
            st.error("Please enter your name.")
        else:
            data["profile"] = {
                "name": name.strip(),
                "course": course,
                "year": year,
                "interests": interests,
                "skills": skills,
                "goal": goal,
                "hours": hours,
                "weeks": weeks,
            }
            save_data()
            st.success("Profile saved! Next: rate your skills on page 2.")


def page_assessment():
    st.header("📝 Skill assessment")
    if not require_profile():
        return
    skills = split_list(data["profile"].get("skills", ""))
    if not skills:
        st.info("Add some skills in your profile first.")
        return
    st.caption("Rate yourself honestly: 1 = beginner, 5 = advanced. This makes the AI analysis more accurate.")
    with st.form("ratings_form"):
        ratings = {s: st.slider(s, 1, 5, int(data["skill_ratings"].get(s, 3))) for s in skills}
        submitted = st.form_submit_button("💾 Save ratings", type="primary")
    if submitted:
        data["skill_ratings"] = ratings
        save_data()
        st.success("Ratings saved!")
    if data["skill_ratings"]:
        df = pd.DataFrame({"Skill": list(data["skill_ratings"]), "Level (1-5)": list(data["skill_ratings"].values())})
        st.bar_chart(df.set_index("Skill"))


def page_careers():
    st.header("🔍 Career explorer")
    if not require_profile():
        return
    st.caption("The AI suggests careers that fit your interests, skills and goals.")
    if st.button("✨ Suggest careers for me", type="primary"):
        prompt = (
            f"Student profile:\n{profile_summary()}\n\n"
            "Suggest 4 realistic career paths that fit this student. Return JSON in exactly this shape:\n"
            '{"careers": [{"title": "...", "match_percent": 0-100, "why_fit": "2 sentences that mention '
            'the student\'s own skills or interests", "key_skills": ["..."], "first_step": "one concrete next step"}]}'
        )
        with st.spinner("Finding careers that fit you..."):
            result = ask_ai(prompt)
        if result and result.get("careers"):
            data["careers"] = result["careers"]
            save_data()
    for i, c in enumerate(data["careers"]):
        with st.container(border=True):
            match = max(0, min(100, int(c.get("match_percent", 0))))
            st.subheader(c.get("title", "Career"))
            st.progress(match, text=f"{match}% match")
            st.write(c.get("why_fit", ""))
            st.markdown("**Key skills:** " + ", ".join(c.get("key_skills", [])))
            st.markdown("**First step:** " + c.get("first_step", ""))
            if st.button("🎯 Make this my target role", key=f"pick_{i}"):
                data["target_role"] = c.get("title", "")
                data["gap"] = None
                save_data()
                st.success(f"Target role set to {data['target_role']}. Go to page 4 for the skill-gap analysis.")


def page_gap():
    st.header("📊 AI skill-gap analysis")
    if not require_profile():
        return
    target = st.text_input(
        "Target role", value=data.get("target_role", ""), placeholder="e.g. Full Stack Developer"
    )
    if st.button("🧠 Analyse my skill gap", type="primary"):
        if not target.strip():
            st.error("Enter a target role first.")
        else:
            data["target_role"] = target.strip()
            prompt = (
                f"Student profile:\n{profile_summary()}\n\nTarget role: {target}\n\n"
                "Compare the student's skills with what this role needs. Return JSON in exactly this shape:\n"
                '{"readiness_percent": 0-100, "summary": "2 sentences", '
                '"you_have": ["skills the student already has that help"], '
                '"gaps": [{"skill": "...", "priority": "High|Medium|Low", "why": "why it matters for this role"}], '
                '"to_develop": [{"topic": "...", "how": "a concrete way to learn it"}]}'
            )
            with st.spinner("Analysing your skills..."):
                result = ask_ai(prompt)
            if result:
                data["gap"] = result
                data["roadmap"] = None
                data["done"] = {}
                save_data()
    gap = data.get("gap")
    if gap:
        st.progress(max(0, min(100, int(gap.get("readiness_percent", 0)))), text="Readiness for " + data["target_role"])
        st.write(gap.get("summary", ""))
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("✅ You already have")
            for s in gap.get("you_have", []):
                st.write("• " + s)
        with c2:
            st.subheader("⚠️ Gaps to close")
            for g in gap.get("gaps", []):
                st.write(f"• **{g.get('skill', '')}** ({g.get('priority', '')}): {g.get('why', '')}")
        st.subheader("📚 What to develop")
        for d in gap.get("to_develop", []):
            st.write(f"• **{d.get('topic', '')}**: {d.get('how', '')}")


def page_roadmap():
    st.header("🗺️ Personalised roadmap & projects")
    if not require_profile():
        return
    if not data.get("gap"):
        st.warning("Run the skill-gap analysis first (page 4).")
        return
    p = data["profile"]
    st.caption(f"Built for {p.get('hours', 10)} hours/week over {p.get('weeks', 12)} weeks, targeting {data['target_role']}.")
    if st.button("🚀 Generate my roadmap", type="primary"):
        gaps = ", ".join(g.get("skill", "") for g in data["gap"].get("gaps", []))
        prompt = (
            f"Student profile:\n{profile_summary()}\n\nTarget role: {data['target_role']}\n"
            f"Skill gaps to close: {gaps}\n\n"
            f"Create a roadmap that fits exactly {p.get('weeks', 12)} weeks at {p.get('hours', 10)} hours per week. "
            "Use 4 phases covering all the weeks, each with 3 or 4 short, concrete tasks. Also suggest 3 projects "
            "that match the student's level. Return JSON in exactly this shape:\n"
            '{"phases": [{"name": "...", "weeks": "1-3", "focus": "...", "tasks": ["..."]}], '
            '"projects": [{"title": "...", "description": "...", "difficulty": "Beginner|Intermediate|Advanced", '
            '"skills_practised": ["..."]}]}'
        )
        with st.spinner("Building your roadmap..."):
            result = ask_ai(prompt)
        if result and result.get("phases"):
            data["roadmap"] = result
            data["roadmap_id"] = data.get("roadmap_id", 0) + 1
            data["done"] = {}
            save_data()
    roadmap = data.get("roadmap")
    if roadmap:
        table = pd.DataFrame(
            [{"Weeks": ph.get("weeks", ""), "Learning focus": ph.get("focus", ph.get("name", "")),
              "Suggested activity": "; ".join(ph.get("tasks", []))} for ph in roadmap["phases"]]
        )
        st.dataframe(table, use_container_width=True, hide_index=True)
        st.subheader("💡 Recommended projects")
        for pr in roadmap.get("projects", []):
            with st.container(border=True):
                st.markdown(f"**{pr.get('title', '')}** · {pr.get('difficulty', '')}")
                st.write(pr.get("description", ""))
                st.caption("Skills practised: " + ", ".join(pr.get("skills_practised", [])))
        st.info("Track your progress on page 6.")


def page_dashboard():
    st.header("📈 Progress dashboard")
    if not require_profile():
        return
    roadmap = data.get("roadmap")
    if not roadmap:
        st.warning("Generate your roadmap first (page 5).")
        return
    rid = data.get("roadmap_id", 0)

    def toggle(tid, key):
        data["done"][tid] = st.session_state[key]
        save_data()

    tasks = all_tasks()
    done = sum(1 for tid, _, _ in tasks if data["done"].get(tid))
    c1, c2, c3 = st.columns(3)
    c1.metric("Target role", data["target_role"])
    c2.metric("Tasks completed", f"{done} / {len(tasks)}")
    c3.metric("Overall progress", f"{progress_percent()}%")
    st.progress(progress_percent())

    for pi, phase in enumerate(roadmap["phases"]):
        phase_tasks = [(tid, t) for tid, idx, t in tasks if idx == pi]
        phase_done = sum(1 for tid, _ in phase_tasks if data["done"].get(tid))
        with st.expander(f"Weeks {phase.get('weeks', '')}: {phase.get('name', '')}  ({phase_done}/{len(phase_tasks)})", expanded=True):
            for tid, text in phase_tasks:
                key = f"task_{rid}_{tid}"
                st.checkbox(text, value=bool(data["done"].get(tid)), key=key, on_change=toggle, args=(tid, key))

    if data["skill_ratings"]:
        st.subheader("Your skill levels")
        df = pd.DataFrame({"Skill": list(data["skill_ratings"]), "Level (1-5)": list(data["skill_ratings"].values())})
        st.bar_chart(df.set_index("Skill"))


# ----------------------------------------------------------------------------
# Layout
# ----------------------------------------------------------------------------

st.sidebar.title("🧭 CareerCompass AI")
st.sidebar.caption("Your personal AI career mentor")
page = st.sidebar.radio("Go to", PAGES)
if data["profile"].get("name"):
    st.sidebar.markdown(f"Hi, **{data['profile']['name']}**!")
if data.get("roadmap"):
    st.sidebar.progress(progress_percent(), text=f"Roadmap progress: {progress_percent()}%")
st.sidebar.divider()
if st.sidebar.button("🗑️ Reset all my data"):
    st.session_state.data = default_data()
    save_data()
    st.rerun()

{
    PAGES[0]: page_profile,
    PAGES[1]: page_assessment,
    PAGES[2]: page_careers,
    PAGES[3]: page_gap,
    PAGES[4]: page_roadmap,
    PAGES[5]: page_dashboard,
}[page]()

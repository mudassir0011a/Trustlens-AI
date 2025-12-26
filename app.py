import streamlit as st
import os
from openai import OpenAI

# ---------------- CONFIG ----------------
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

st.set_page_config(
    page_title="TrustLens",
    page_icon="🔍",
    layout="centered"
)

# ---------------- UI HEADER ----------------
st.title("🔍 TrustLens")
st.write(
    "Analyze LinkedIn posts for credibility and context. "
    "TrustLens explains what is missing so users can make informed career decisions."
)

# ---------------- INPUT ----------------
post_text = st.text_area(
    "Paste LinkedIn post here",
    height=180,
    placeholder="Example: I cracked X company in 3 months without DSA..."
)

# ---------------- ANALYSIS ----------------
if st.button("Analyze Credibility"):
    if not post_text.strip():
        st.warning("Please paste a LinkedIn post.")
    else:
        with st.spinner("Analyzing post intent and credibility..."):

            # -------- STEP 1: CATEGORY DETECTION --------
            category_prompt = f"""
Classify the following LinkedIn post into ONE category only.

Categories:
- Achievement
- Roadmap
- Experience
- Motivation
- Informational

Return ONLY the category name.

Post:
{post_text}
"""

            category_response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You classify LinkedIn post intent."},
                    {"role": "user", "content": category_prompt}
                ],
                temperature=0
            )

            post_category = category_response.choices[0].message.content.strip()

            # Risk mapping
            risk_map = {
                "Roadmap": "High",
                "Achievement": "Medium",
                "Motivation": "Medium",
                "Experience": "Low",
                "Informational": "Very Low"
            }

            risk_level = risk_map.get(post_category, "Medium")

            # -------- STEP 2: CATEGORY-AWARE ANALYSIS --------
            analysis_prompt = f"""
You are an assistant that analyzes LinkedIn posts for credibility.

Post Category: {post_category}

Analyze ONLY the given post text and return the result
in the following strict structure:

### Claims Detected
- List the main claims made in the post.

### Timeline Reality Check
- Comment on timeline realism only if applicable.

### Missing Context
- List important details not mentioned that could affect interpretation.

Rules:
- Do NOT accuse the author of lying.
- Do NOT judge intentions.
- Adjust strictness based on category:
  - Roadmap: strict
  - Achievement: medium
  - Experience: light
  - Motivation: light
  - Informational: minimal
- No extra sections.

Post:
{post_text}
"""

            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You analyze LinkedIn posts responsibly."},
                    {"role": "user", "content": analysis_prompt}
                ],
                temperature=0.1
            )

            analysis_text = response.choices[0].message.content

        # -------- STEP 3: SCORING --------
        score = 90
        text = analysis_text.lower()

        if "unrealistic" in text or "aggressive" in text:
            score -= 30
        # Context severity penalties
        if "prior experience" in text or "background" in text:
            score -= 20   # major context gap

        if "company" in text or "role" in text:
            score -= 10   # medium context gap

        if "definition" in text or "clarify" in text:
            score -= 5    # minor context gap

        if post_category == "Roadmap":
            score -= 10

        score = max(10, score)

        # -------- OUTPUT --------
        st.divider()

        st.metric("Credibility Score", f"{score}/100")

        st.write(f"**Post Type:** {post_category}")
        st.write(f"**Misleading Risk Level:** {risk_level}")

        sections = {
            "Claims Detected": [],
            "Timeline Reality Check": [],
            "Missing Context": []
        }

        current = None
        for line in analysis_text.split("\n"):
            line = line.strip()
            if "### Claims Detected" in line:
                current = "Claims Detected"
            elif "### Timeline Reality Check" in line:
                current = "Timeline Reality Check"
            elif "### Missing Context" in line:
                current = "Missing Context"
            elif line.startswith("-") and current:
                sections[current].append(line[1:].strip())

        with st.expander("🟦 Claims Detected", expanded=True):
            for item in sections["Claims Detected"]:
                st.write(f"• {item}")

        with st.expander("🟨 Timeline Reality Check", expanded=True):
            for item in sections["Timeline Reality Check"]:
                st.write(f"• {item}")

        with st.expander("🟥 Missing Context", expanded=True):
            for item in sections["Missing Context"]:
                st.write(f"• {item}")

        st.info(
            "💡 TrustLens adapts its analysis based on post intent. "
            "Advice-heavy posts are evaluated more strictly than experience-sharing posts."
        )

# ---------------- FOOTER ----------------
st.divider()
st.caption(
    "TrustLens analyzes visible content only. "
    "It does not verify individuals, profiles, or documents."
)

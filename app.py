import json
import os
from dotenv import load_dotenv
from groq import Groq
import streamlit as st

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq Free-Tier Models")

# Sidebar settings
with st.sidebar:
  st.header("Configuration")
  env_key = os.getenv("GROQ_API_KEY", "")
  api_key = st.text_input(
      "Groq API Key",
      value=env_key,
      type="password",
      help="Get a free API key without a credit card at console.groq.com",
  )
  model = st.selectbox(
      "Groq Free Model",
      options=[
          "openai/gpt-oss-20b",
          "openai/gpt-oss-120b",
          "qwen/qwen3.8-27b",
      ],
      index=0,
      help="openai/gpt-oss-20b is the fastest lightweight free model (~1,000 tok/s).",
  )
  num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
  difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

topic = st.text_input(
    "Enter a topic or paste study notes",
    placeholder="e.g., Operating Systems Deadlocks or Python OOP",
)


def generate_quiz(client: Groq, model_name: str, quiz_topic: str, count: int, level: str) -> list[dict]:
  prompt = f"""
    Create {count} multiple-choice quiz questions on the topic: "{quiz_topic}".
    Difficulty level: {level}.

    Return ONLY a valid JSON object matching this exact schema:
    {{
      "questions": [
        {{
          "question": "Question text",
          "options": ["Option A", "Option B", "Option C", "Option D"],
          "answer": "Exact string of the correct option from options",
          "explanation": "Brief explanation of why the answer is correct"
        }}
      ]
    }}
    """

  response = client.chat.completions.create(
      model=model_name,
      messages=[
          {
              "role": "system",
              "content": "You are a precise quiz generator that outputs strictly valid JSON.",
          },
          {"role": "user", "content": prompt},
      ],
      response_format={"type": "json_object"},
      temperature=0.4,
  )

  content = response.choices[0].message.content
  data = json.loads(content)
  return data.get("questions", [])


if st.button("Generate Quiz", type="primary"):
  if not api_key:
    st.error("Please enter your Groq API key in the sidebar or set `GROQ_API_KEY` in a `.env` file.")
  elif not topic.strip():
    st.warning("Please enter a topic first.")
  else:
    with st.spinner(f"Generating quiz with {model}..."):
      try:
        client = Groq(api_key=api_key)
        questions = generate_quiz(client, model, topic.strip(), num_questions, difficulty)
        if not questions:
          st.error("No questions were returned. Try a clearer topic or click Generate Quiz again.")
        else:
          st.session_state["quiz_questions"] = questions
          st.session_state["submitted"] = False
      except Exception as e:
        st.error(f"Error generating quiz: {e}")

# Render quiz if available
if "quiz_questions" in st.session_state and st.session_state["quiz_questions"]:
  questions = st.session_state["quiz_questions"]
  user_answers = {}

  with st.form("quiz_form"):
    for idx, q in enumerate(questions):
      st.subheader(f"Q{idx + 1}. {q['question']}")
      user_answers[idx] = st.radio(
          "Choose one:",
          options=q["options"],
          key=f"q_{idx}",
          index=None,
      )
      st.divider()

    submitted = st.form_submit_button("Submit Quiz")
    if submitted:
      st.session_state["submitted"] = True
      st.session_state["user_answers"] = user_answers

  if st.session_state.get("submitted"):
    saved_answers = st.session_state.get("user_answers", {})
    score = 0

    for idx, q in enumerate(questions):
      chosen = saved_answers.get(idx)
      correct = q["answer"]
      if chosen == correct:
        score += 1
        st.success(f"Q{idx + 1}: Correct! — {q['explanation']}")
      else:
        st.error(f"Q{idx + 1}: Your answer: `{chosen or 'None'}` | Correct: `{correct}` — {q['explanation']}")

    st.info(f"**Final Score:** {score} / {len(questions)}")

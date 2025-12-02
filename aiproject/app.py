import streamlit as st
import cv2
import mediapipe as mp
import numpy as np
import time
import streamlit.components.v1 as components

from utils import landmarks_to_np, draw_text_overlay, draw_landmarks_on_frame, FPSCounter
from exercises import BicepCurl, Squat, PushUp, ShoulderPress, Lunge


# -----------------------------------------------------
# Browser Text-to-Speech
# -----------------------------------------------------
def speak_js(text):
    safe = text.replace('"', "'")
    js = f"""
    <script>
        var u = new SpeechSynthesisUtterance("{safe}");
        u.lang = "en-US";
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(u);
    </script>
    """
    components.html(js, height=0)


# -----------------------------------------------------
# Streamlit UI
# -----------------------------------------------------
st.set_page_config(page_title="Exercise Correction", layout="wide")
st.title("AI Exercise Correction System (Front View)")

st.sidebar.header("Controls")
exercise_choice = st.sidebar.selectbox("Choose Exercise", 
    ["Bicep Curls", "Squats", "Push-ups", "Shoulder Press", "Lunges"])

start = st.sidebar.button("Start Camera")
stop = st.sidebar.button("Stop Camera")

voice_toggle = st.sidebar.checkbox("Enable Voice Feedback", True)
feedback_cool = st.sidebar.slider("Feedback Cooldown (sec)", 0.5, 3.0, 1.2, 0.1)

col1, col2 = st.columns([2,1])
frame_placeholder = col1.empty()
dashboard = col2.container()

rep_metric = st.sidebar.empty()
stage_metric = st.sidebar.empty()
score_metric = st.sidebar.empty()


# factory
def exercise_factory(name):
    n = name.lower()
    if "bicep" in n: return BicepCurl()
    if "squat" in n: return Squat()
    if "push" in n: return PushUp()
    if "shoulder" in n: return ShoulderPress()
    if "lunge" in n: return Lunge()


# -----------------------------------------------------
# Main Logic
# -----------------------------------------------------
if start:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("Cannot access camera")
    else:
        mp_pose = mp.solutions.pose
        pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)

        exercise = exercise_factory(exercise_choice)
        exercise.feedback_cooldown = feedback_cool

        last_voice_time = 0
        voice_gap = 1.0

        # Setup dashboard ONCE
        with dashboard:
            st.markdown("### Dashboard")
            dash_exercise = st.empty()
            dash_reps = st.empty()
            dash_stage = st.empty()
            dash_feedback = st.empty()
            dash_angles = st.empty()

        running = True
        while running:
            if stop:
                running = False
                break

            ret, frame = cap.read()
            if not ret:
                continue

            frame = cv2.flip(frame, 1)
            h,w,_ = frame.shape

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb)

            lm = None
            if results.pose_landmarks:
                lm = landmarks_to_np(results.pose_landmarks.landmark, w, h)

            info = exercise.update(lm) if lm is not None else {
                "count": exercise.count,
                "stage": "none",
                "feedback": ["No person detected"],
                "angles": {}
            }

            # Voice
            if voice_toggle and info["feedback"]:
                fb = info["feedback"][0]
                if time.time() - last_voice_time > voice_gap:
                    if ("Good" in fb or "rep" in fb.lower() 
                        or "Keep" in fb or "Don't" in fb):
                        speak_js(fb)
                        last_voice_time = time.time()

            # Draw
            if lm is not None:
                draw_landmarks_on_frame(frame, lm)

            draw_text_overlay(frame, f"Exercise: {exercise_choice}", pos=(10,20))
            draw_text_overlay(frame, f"Reps: {info['count']}", pos=(10,50), color=(0,255,0))
            draw_text_overlay(frame, f"Stage: {info['stage']}", pos=(10,80))

            # frame output
            frame_placeholder.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
                                    channels="RGB", use_column_width=True)

            # ---------------- Dashboard Update ----------------
            dash_exercise.metric("Exercise", exercise_choice)
            dash_reps.metric("Reps", info["count"])
            dash_stage.metric("Stage", info["stage"])

            with dash_feedback:
                st.write("### Feedback")
                for fb in info["feedback"]:
                    if "Good" in fb:
                        st.success(fb)
                    else:
                        st.error(fb)

            with dash_angles:
                st.write("### Angles")
                st.json(info["angles"])

            # Sidebar short metrics
            rep_metric.metric("Reps", info["count"])
            stage_metric.metric("Stage", info["stage"])

            score = 90 if any("Good" in f for f in info["feedback"]) else 60
            score_metric.metric("Posture Score", score)

            time.sleep(0.03)

        cap.release()
        pose.close()
        frame_placeholder.empty()
        st.success("Camera stopped.")

else:
    frame_placeholder.info("Click Start Camera to begin.")

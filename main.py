import cv2
from deepface import DeepFace
import win32com.client
import threading
import os


# ==========================================
# 1. Background Text-to-Speech Engine
# ==========================================
def speak_emotion(text):
    def worker():
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Speak(text)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()


# ==========================================
# 2. UI Drawing Helper (Sci-Fi Reticle)
# ==========================================
def draw_sci_fi_box(img, x, y, w, h, color, thickness=2, length=25):
    # Top-Left
    cv2.line(img, (x, y), (x + length, y), color, thickness)
    cv2.line(img, (x, y), (x, y + length), color, thickness)
    # Top-Right
    cv2.line(img, (x + w, y), (x + w - length, y), color, thickness)
    cv2.line(img, (x + w, y), (x + w, y + length), color, thickness)
    # Bottom-Left
    cv2.line(img, (x, y + h), (x + length, y + h), color, thickness)
    cv2.line(img, (x, y + h), (x, y + h - length), color, thickness)
    # Bottom-Right
    cv2.line(img, (x + w, y + h), (x + w - length, y + h), color, thickness)
    cv2.line(img, (x + w, y + h), (x + w, y + h - length), color, thickness)


# ==========================================
# 3. Setup Webcam and Tracking Variables
# ==========================================
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

frame_count = 0
FRAME_SKIP = 5  # Adjusted slightly for snappier real-time response
last_emotion = "SCANNING..."
recognized_name = "UNKNOWN"
voice_memory = ""
face_coords = None

# UI Colors (BGR Format)
CYAN = (255, 255, 0)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Verify database directory exists so DeepFace doesn't throw an error
if not os.path.exists("vip_faces"):
    os.makedirs("vip_faces")

# ==========================================
# 4. Main Video Loop
# ==========================================
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)

    if frame_count % FRAME_SKIP == 0:
        try:
            # Step 1: Run Recognition first (it provides face region AND identity)
            match_result = DeepFace.find(
                img_path=frame,
                db_path="vip_faces",
                enforce_detection=True,
                silent=True,
                detector_backend='opencv'
            )

            # If a valid face match structure is found
            if len(match_result) > 0 and not match_result[0].empty:
                # Extract coordinates from the recognition dataframe
                df = match_result[0]
                x_coord = int(df['source_x'].iloc[0])
                y_coord = int(df['source_y'].iloc[0])
                w_coord = int(df['source_w'].iloc[0])
                h_coord = int(df['source_h'].iloc[0])
                face_coords = {'x': x_coord, 'y': y_coord, 'w': w_coord, 'h': h_coord}

                # Extract Identity Path
                identity_path = df['identity'].iloc[0]
                parent_folder = os.path.dirname(identity_path)
                recognized_name = os.path.basename(parent_folder).title()
            else:
                # Face detected but not in database (Guest)
                recognized_name = "Guest"
                face_coords = None

            # Step 2: Run Emotion analysis on the frame
            emotion_result = DeepFace.analyze(
                frame,
                actions=['emotion'],
                enforce_detection=True,
                silent=True,
                detector_backend='opencv'
            )

            if emotion_result and len(emotion_result) > 0:
                # Fallback to emotion region if recognition didn't capture coordinates
                if not face_coords:
                    face_coords = emotion_result[0]['region']

                raw_emotion = emotion_result[0]['dominant_emotion']

                # Custom Overrides for Exhibit Moods
                if raw_emotion == "neutral":
                    raw_emotion = "serious"
                elif raw_emotion == "fear":
                    raw_emotion = "startled"

                last_emotion = raw_emotion.upper()

                # Step 3: Trigger Voice Engine
                current_state = f"{recognized_name}_{last_emotion}"
                if current_state != voice_memory:
                    if recognized_name == "Guest":
                        greeting = f"Welcome to Makers Fair 2026! You look nice and {last_emotion.lower()}."
                    else:
                        greeting = f"Welcome back, {recognized_name}! You look nice and {last_emotion.lower()}."

                    speak_emotion(greeting)
                    voice_memory = current_state
            else:
                raise Exception("No emotion metrics computed")

        except Exception:
            # Strict reset when subject leaves the frame or scanning fails
            last_emotion = "SCANNING..."
            recognized_name = "UNKNOWN"
            face_coords = None
            voice_memory = ""

    # ==========================================
    # 5. Draw the Futuristic UI
    # ==========================================
    cv2.putText(frame, "SYS.OPTICS // MAKER FAIR 2026 // LIVE", (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, CYAN, 2)

    if face_coords and last_emotion != "SCANNING..." and recognized_name != "UNKNOWN":
        x, y, w, h = face_coords['x'], face_coords['y'], face_coords['w'], face_coords['h']

        # 1. Draw Sci-Fi Bracket Reticle
        draw_sci_fi_box(frame, x, y, w, h, CYAN, thickness=3, length=30)

        # 2. Render Name/ID Block
        id_text = f" ID: {recognized_name.upper()} "
        (id_w, id_h), _ = cv2.getTextSize(id_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(frame, (x, y - id_h - 35), (x + id_w, y - 25), CYAN, -1)
        cv2.putText(frame, id_text, (x, y - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, BLACK, 2)

        # 3. Render Emotion Target Block
        label_text = f" TARGET: {last_emotion} "
        (text_w, text_h), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(frame, (x, y - text_h - 5), (x + text_w, y + 5), CYAN, -1)
        cv2.putText(frame, label_text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, BLACK, 2)

        # 4. Dimension Specs
        cv2.putText(frame, f"W: {w}px H: {h}px", (x, y + h + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, CYAN, 1)
    else:
        cv2.putText(frame, "AWAITING SUBJECT...", (30, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 2)

    cv2.imshow("Maker Fair 2026 Optics", frame)
    frame_count += 1

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
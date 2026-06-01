import cv2
from deepface import DeepFace

# Use webcam
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Analyze emotion (using lightweight detector to avoid errors)
    try:
        result = DeepFace.analyze(
            frame,
            actions=['emotion'],
            enforce_detection=False,
            detector_backend='opencv'  # IMPORTANT: avoids RetinaFace issues
        )

        emotion = result[0]['dominant_emotion']

        # Draw rectangle + label
        cv2.rectangle(frame, (50, 50), (600, 500), (0, 255, 0), 2)
        cv2.putText(
            frame,
            f"Emotion: {emotion}",
            (60, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

    except Exception as e:
        cv2.putText(
            frame,
            "Detecting...",
            (60, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (255, 0, 0),
            2
        )

    cv2.imshow("Emotion Detector", frame)

    # Press Q to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
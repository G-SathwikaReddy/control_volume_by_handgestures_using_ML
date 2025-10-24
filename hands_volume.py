import cv2
import mediapipe as mp
import numpy as np
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
import math
try:
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(
        IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    minVol, maxVol, _ = volume.GetVolumeRange()
    print("✅ Audio control initialized")
except Exception as e:
    print(f"❌ Error initializing audio: {e}")
    exit()
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)
mp_drawing = mp.solutions.drawing_utils
def calculate_distance(p1, p2):
    """Calculate Euclidean distance between two points"""
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print(" Error: Cannot open camera")
    exit()

wCam, hCam = 640, 480
cap.set(cv2.CAP_PROP_FRAME_WIDTH, wCam)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, hCam)
print("Starting camera... Press 'q' to quit")
print(" Pinch thumb and index finger together/apart to control volume")
smoothing_frames = 5
volume_history = []
try:
    while True:
        success, frame = cap.read()
        if not success:
            print(" Failed to read frame")
            break

        frame = cv2.flip(frame, 1)
        h, w, c = frame.shape
        imgRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(imgRGB)

        # Get current volume
        try:
            current_vol = volume.GetMasterVolumeLevelScalar()
        except Exception as e:
            print(f"Volume read error: {e}")
            current_vol = 0.5

        status = " No Hand Detected"
        
        if results.multi_hand_landmarks:
            for handLms in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    frame, handLms, mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=3),
                    mp_drawing.DrawingSpec(color=(255, 0, 255), thickness=2)
                )
                lm_list = []
                for id, lm in enumerate(handLms.landmark):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lm_list.append([id, cx, cy])

                if len(lm_list) >= 21:
                    thumb_tip = lm_list[4][1:]
                    index_tip = lm_list[8][1:]
                    mid_x = (thumb_tip[0] + index_tip[0]) // 2
                    mid_y = (thumb_tip[1] + index_tip[1]) // 2
                    cv2.circle(frame, tuple(thumb_tip), 10, (255, 0, 255), cv2.FILLED)
                    cv2.circle(frame, tuple(index_tip), 10, (255, 0, 255), cv2.FILLED)
                    cv2.line(frame, tuple(thumb_tip), tuple(index_tip), (255, 0, 255), 3)
                    cv2.circle(frame, (mid_x, mid_y), 8, (0, 255, 0), cv2.FILLED)
                    distance = calculate_distance(thumb_tip, index_tip)
                    min_distance = 20
                    max_distance = 200
                    vol = np.interp(distance, [min_distance, max_distance], [0.0, 1.0])
                    vol = max(0.0, min(1.0, vol)) 
                    volume_history.append(vol)
                    if len(volume_history) > smoothing_frames:
                        volume_history.pop(0)
                    
                    smooth_vol = sum(volume_history) / len(volume_history)
                    volume.SetMasterVolumeLevelScalar(smooth_vol, None)
                    if distance < 40:
                        cv2.circle(frame, (mid_x, mid_y), 15, (0, 0, 255), cv2.FILLED)
                        status = " Pinched - Low Volume"
                    else:
                        status = " Adjusting Volume"
                    cv2.putText(frame, f'Distance: {int(distance)}px', (150, 130),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        try:
            current_vol = volume.GetMasterVolumeLevelScalar()
            volBar = np.interp(current_vol, [0, 1], [400, 150])
            volPer = int(current_vol * 100)
        except:
            volBar = 275
            volPer = 50
        cv2.rectangle(frame, (50, 150), (85, 400), (200, 200, 200), cv2.FILLED)
        # Border
        cv2.rectangle(frame, (50, 150), (85, 400), (0, 0, 0), 3)
        if volPer > 66:
            bar_color = (0, 255, 0)  # Green
        elif volPer > 33:
            bar_color = (0, 255, 255)  # Yellow
        else:
            bar_color = (0, 0, 255)  
        cv2.rectangle(frame, (50, int(volBar)), (85, 400), bar_color, cv2.FILLED)
        cv2.putText(frame, f'{volPer}%', (35, 440),
                    cv2.FONT_HERSHEY_COMPLEX, 1, (255, 255, 255), 3)
        cv2.putText(frame, f'{volPer}%', (35, 440),
                    cv2.FONT_HERSHEY_COMPLEX, 1, (0, 0, 0), 2)
        text_size = cv2.getTextSize(status, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
        cv2.rectangle(frame, (140, 35), (150 + text_size[0], 70), (0, 0, 0), cv2.FILLED)
        cv2.putText(frame, status, (150, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(frame, "Pinch fingers to control volume", (150, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        cv2.imshow(" Hand Gesture Volume Control", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n Interrupted by user")
except Exception as e:
    print(f" Runtime error: {e}")
    import traceback
    traceback.print_exc()
finally:
    cap.release()
    cv2.destroyAllWindows()
    hands.close()
    print("Exited successfully.")
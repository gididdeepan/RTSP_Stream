import os
import cv2
import time 

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"

cap = cv2.VideoCapture(
    "rtsp://192.168.68.109:8554/live",
    cv2.CAP_FFMPEG
)

while True:
    ret, frame = cap.read()
    recv_time = time.time()
    
    if not ret:
        break

    cv2.imshow("RTSP Stream", frame)

    if cv2.waitKey(1) == 27:
        break
    
cap.release()
cv2.destroyAllWindows()

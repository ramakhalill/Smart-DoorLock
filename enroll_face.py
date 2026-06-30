import cv2
import os

dataset_dir = "dataset"
os.makedirs(dataset_dir, exist_ok=True)

cam = cv2.VideoCapture(0)

if not cam.isOpened():
    print("[ERROR] Camera not found.")
    exit()

name = input("Enter name for new face: ").strip()
file_path = os.path.join(dataset_dir, f"{name}.jpg")

print("[INFO] Press 's' to capture face, 'q' to quit.")
while True:
    ret, frame = cam.read()
    if not ret:
        continue

    cv2.imshow("Face Enrollment", frame)
    key = cv2.waitKey(1) & 0xFF

    if key == ord('s'):
        cv2.imwrite(file_path, frame)
        print(f"[INFO] Saved to {file_path}")
        break
    elif key == ord('q'):
        print("[INFO] Enrollment canceled.")
        break

cam.release()
cv2.destroyAllWindows()

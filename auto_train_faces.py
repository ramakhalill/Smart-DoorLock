import face_recognition
import pickle
import cv2
import os

dataset_path = "dataset"
encoding_file = "encodings.pickle"
known_encodings = []
known_names = []

print("[INFO] Training faces from dataset...")

for filename in os.listdir(dataset_path):
    name = os.path.splitext(filename)[0]
    image_path = os.path.join(dataset_path, filename)
    image = cv2.imread(image_path)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    boxes = face_recognition.face_locations(rgb, model='hog')
    encodings = face_recognition.face_encodings(rgb, boxes)

    for encoding in encodings:
        known_encodings.append(encoding)
        known_names.append(name)

data = {"encodings": known_encodings, "names": known_names}
with open(encoding_file, "wb") as f:
    pickle.dump(data, f)

print("[✅] Encoding complete. Updated encodings saved.")

# face landmarks (MediaPipe FaceLandmarker, 478 points) -> json
import sys, json, numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
opt = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/fl.task'), num_faces=1, min_face_detection_confidence=.2, min_face_presence_confidence=.2)
det = vision.FaceLandmarker.create_from_options(opt)
def landmarks(path):
    img = mp.Image.create_from_file(path); r = det.detect(img)
    if not r.face_landmarks: return None
    return [[p.x * img.width, p.y * img.height] for p in r.face_landmarks[0]]
if __name__ == '__main__':
    out = {p: landmarks(p) for p in sys.argv[1:]}
    for p, v in out.items(): print(p, None if v is None else len(v))
    old = json.load(open('lm_card.json')) if __import__('os').path.exists('lm_card.json') else {}; old.update(out); json.dump(old, open('lm_card.json', 'w'))

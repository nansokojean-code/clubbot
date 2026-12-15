"""keep only the people of a 1080x1920 video: person segmentation per frame (MediaPipe selfie + multiclass),
temporal smoothing that resets on cuts; writes a black-background and a green-screen version, audio kept."""
import sys, os, subprocess, numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
ASSETS = sys.argv[4]
src, out_black, out_green = sys.argv[1:4]
W, H = 1080, 1920
Y0, Y1 = 552, 1368                         # picture band of this video (black above and below)
mk = lambda f: vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=os.path.join(ASSETS, f)), output_confidence_masks=True))
single, multi = mk('selfie.tflite'), mk('selfie_multiclass.tflite')
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                       stdout=subprocess.PIPE)
def enc(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30',
                             '-i', '-', '-i', src, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium',
                             '-crf', '14', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', '-shortest', path],
                            stdin=subprocess.PIPE)
eb, eg = enc(out_black), enc(out_green)
prev = prev_small = None
n = 0
bh = Y1 - Y0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    band = fr[Y0:Y1]
    small = cv2.resize(band, (512, int(512 * bh / W)), interpolation=cv2.INTER_AREA)
    # cut detection -> no smoothing across a cut
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
    cut = prev_small is None or np.abs(g - prev_small).mean() > 18
    prev_small = g
    x = (np.clip(small.astype(np.float32) / 255, 0, 1) ** 0.5 * 255).astype(np.uint8)   # lift the dark scenes
    im = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(x[..., ::-1]))
    a = np.squeeze(single.segment(im).confidence_masks[0].numpy_view()).astype(np.float32)
    b = 1 - np.squeeze(multi.segment(im).confidence_masks[0].numpy_view()).astype(np.float32)
    m = np.maximum(cv2.resize(a, (small.shape[1], small.shape[0])), cv2.resize(b, (small.shape[1], small.shape[0])))
    m = np.clip((m - 0.35) / 0.35, 0, 1)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    if prev is not None and not cut:
        m = 0.65 * m + 0.35 * prev
    prev = m
    mm = cv2.GaussianBlur(cv2.resize(m, (W, bh), interpolation=cv2.INTER_LINEAR), (0, 0), 1.5)[..., None]
    full = np.zeros((H, W, 1), np.float32)
    full[Y0:Y1] = mm
    f32 = fr.astype(np.float32)
    eb.stdin.write((f32 * full + 0.5).astype(np.uint8).tobytes())
    green = np.array([0, 255, 0], np.float32)
    eg.stdin.write((f32 * full + green * (1 - full) + 0.5).astype(np.uint8).tobytes())
    n += 1
    if n % 150 == 0:
        print(n, file=sys.stderr, flush=True)
for e in (eb, eg):
    e.stdin.close(); e.wait()
print('frames', n)

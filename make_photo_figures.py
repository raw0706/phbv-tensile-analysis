"""
Builds the two photo figures for the dissertation from your own photos.
1) Put this script in a folder together with your photos.
2) Change the file names in PHOTOS below to match your files.
3) Run:  python make_photo_figures.py
Needs:  pip install matplotlib pillow   (and  pip install pillow-heif  if your photos are .HEIC)
"""
import matplotlib.pyplot as plt
from PIL import Image

try:                                   # lets Pillow open iPhone .HEIC photos
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

# ----------------------------- SETTINGS -----------------------------
# file name, crop box as fractions of the photo (left, top, right, bottom), panel title
# Crop: 0 = left/top edge, 1 = right/bottom edge. Adjust if the framing looks off.
PHOTOS = {
    "a": ("aligned_drum.jpg",     (0.00, 0.33, 1.00, 0.61), "(a) Aligned: grooved drum, 1000 rpm"),
    "b": ("random_drum.jpg",      (0.00, 0.33, 1.00, 0.61), "(b) Random: smooth drum, 100 rpm"),
    "c": ("thickness_gauge.jpg",  (0.09, 0.29, 0.74, 0.78), "(c) Contact thickness gauge"),
    "d": ("grip_correct.jpg",     (0.17, 0.21, 0.79, 0.68), "(d) Correct gripping"),
    "e": ("grip_wrong.jpg",       (0.31, 0.16, 0.90, 0.60), "(e) Incorrect gripping"),
}
FAILURE = {
    "a": ("aligned_failure.png",  (0, 0, 1, 1), "(a) Aligned mat: progressive fibre breakage"),
    "b": ("random_failure.png",   (0, 0, 1, 1), "(b) Random mat: necking of the network"),
}
# --------------------------------------------------------------------

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"]})


def load(name, box):
    im = Image.open(name).convert("RGB")
    w, h = im.size
    l, t, r, b = box
    return im.crop((int(l * w), int(t * h), int(r * w), int(b * h)))


def show(ax, item):
    name, box, title = item
    ax.imshow(load(name, box))
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(title, loc="left", fontsize=8.5)
    for s in ax.spines.values():
        s.set_visible(False)


# Figure 1: fabrication and testing set-up (2 photos on top, 3 below)
fig = plt.figure(figsize=(7.4, 5.6))
gs = fig.add_gridspec(2, 6, height_ratios=[1, 1.35], hspace=0.12, wspace=0.12)
slots = [gs[0, 0:3], gs[0, 3:6], gs[1, 0:2], gs[1, 2:4], gs[1, 4:6]]
for slot, key in zip(slots, "abcde"):
    show(fig.add_subplot(slot), PHOTOS[key])
fig.savefig("fig_methods.png", dpi=300, bbox_inches="tight")

# Figure 2: failure behaviour (side by side)
fig, ax = plt.subplots(1, 2, figsize=(7.0, 3.1))
for axis, key in zip(ax, "ab"):
    show(axis, FAILURE[key])
fig.tight_layout()
fig.savefig("fig_failure.png", dpi=300, bbox_inches="tight")

print("Saved fig_methods.png and fig_failure.png")

---
name: art-direction-analysis
description: Analyze and compare game art style, palette, value structure, silhouette readability, and visual positioning against a named reference corpus. Use this Skill for questions about visual direction, style consistency across assets, how a game's look compares to competitors, or whether key art reads at thumbnail size. Separates objectively measurable image properties from subjective taste, and forbids claims that an art style predicts commercial success.
---

# Art Direction Analysis

Art analysis is where an agent most easily produces confident nonsense, because visual language
is subjective and the vocabulary sounds authoritative regardless of whether anything was
measured.

This skill enforces one discipline: **separate what was measured from what is judgment.**

Read `evidence-discipline` first.

## The hard boundary

| Measurable — objective and reproducible | Not measurable — judgment or unknowable |
|---|---|
| Palette composition, hue/saturation/value distribution | Whether a style is "appealing" |
| Contrast ratios, value grouping | Whether it will sell |
| Silhouette readability at reduced resolution | Whether it is "high quality" |
| Edge density, visual complexity | Whether it fits an audience's taste |
| Color-harmony relationships | Artistic merit |
| Embedding-space proximity to a reference corpus | Whether it is derivative or original |
| Consistency across an asset set | Emotional impact |

Left column: compute it, report numbers, show the method.
Right column: label as opinion, or decline.

**The forbidden claim**: no public dataset links art style to commercial outcome with
controlled confounders. Games differ in genre, marketing spend, platform, timing, IP, and
production scale simultaneously. Any "this style sells better" claim is confounded beyond
rescue. Never make it. You may report that successful titles in a corpus *share* a visual
property — that is a description of a correlation in a biased sample, and must be labeled so.

## Measurable analyses

### Palette extraction

Cluster pixels in a perceptually uniform space (CIELAB), not RGB. RGB distance does not match
human perception and will group colors that look nothing alike.

```python
import numpy as np
from PIL import Image
from skimage import color
from sklearn.cluster import KMeans

def extract_palette(path, k=6, sample=20000, seed=0):
    """Dominant palette via k-means in CIELAB. Returns hex + coverage share."""
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img).reshape(-1, 3)

    rng = np.random.default_rng(seed)          # seeded: reproducible
    if len(arr) > sample:
        arr = arr[rng.choice(len(arr), sample, replace=False)]

    lab = color.rgb2lab(arr.reshape(-1, 1, 3) / 255.0).reshape(-1, 3)
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(lab)

    out = []
    for i, centre in enumerate(km.cluster_centers_):
        rgb = color.lab2rgb(centre.reshape(1, 1, 3)).reshape(3)
        rgb255 = (rgb * 255).clip(0, 255).astype(int)
        out.append({
            "hex": "#{:02x}{:02x}{:02x}".format(*rgb255),
            "share": float((km.labels_ == i).mean()),
            "lab": centre.tolist(),
        })
    return sorted(out, key=lambda d: -d["share"])
```

Always report the random seed and sample size. Unreproducible numbers are not measurements.

### Value structure and silhouette readability

Value (luminance) structure determines whether an image reads before color is processed. This
is directly testable and one of the most actionable art analyses available.

```python
import numpy as np
from PIL import Image, ImageFilter

def value_structure(path):
    """Luminance distribution + a proxy for silhouette readability."""
    img = Image.open(path).convert("L")

    v = np.asarray(img, dtype=float) / 255.0
    hist, _ = np.histogram(v, bins=10, range=(0, 1))
    hist = hist / hist.sum()

    # Thumbnail legibility: does structure survive at store-icon scale?
    thumb = np.asarray(img.resize((32, 32), Image.LANCZOS), dtype=float) / 255.0

    # Edge density as a complexity proxy
    edges = np.asarray(img.filter(ImageFilter.FIND_EDGES), dtype=float) / 255.0

    return {
        "value_histogram_10bin": hist.tolist(),
        "mean_value": float(v.mean()),
        "value_std": float(v.std()),          # low => flat/muddy
        "thumbnail_contrast": float(thumb.std()),  # low => illegible small
        "edge_density": float((edges > 0.2).mean()),
        "dynamic_range": float(v.max() - v.min()),
    }
```

**Interpretation guidance** — state these as heuristics, not thresholds of truth:

- Low `value_std` with high `edge_density` → detail without structure. Typically reads as
  "busy but flat"; the fix is value grouping, not more detail.
- Low `thumbnail_contrast` → the image will not read as a store icon or in a feed. This is a
  concrete commercial problem with a concrete fix, and it is genuinely measurable.
- Value histogram concentrated in one third → intentional key (high/low), or unintentional
  muddiness. Distinguishing the two requires human judgment; say so.

### Style proximity to a reference corpus

CLIP or DINO embeddings measure **visual proximity**, not quality. Cosine similarity against a
named corpus answers "what does this look like", which is a legitimate positioning question.

```python
import torch, open_clip
from PIL import Image

def embed_images(paths, model_name="ViT-B-32", pretrained="laion2b_s34b_b79k"):
    """L2-normalized CLIP image embeddings for cosine comparison."""
    model, _, preprocess = open_clip.create_model_and_transforms(
        model_name, pretrained=pretrained)
    model.eval()
    batch = torch.stack([preprocess(Image.open(p).convert("RGB")) for p in paths])
    with torch.no_grad():
        feats = model.encode_image(batch)
        feats /= feats.norm(dim=-1, keepdim=True)
    return feats
```

Report the model and checkpoint. Different checkpoints give different neighbors; an unstated
model makes the result unreproducible.

**What this legitimately answers**: "Our key art sits closest to titles A, C, F in the
reference set and far from B, D." That is a positioning fact.

**What it cannot answer**: whether that position is good. A crowded neighborhood may mean
genre-legible (good for discovery) or undifferentiated (bad for standing out). Which one it is
depends on strategy, and that is a judgment call to hand to a human.

For aesthetic scoring specifically, CLIP-based image aesthetic assessment has peer-reviewed
support (Hentschel et al., 2022, *CLIP knows image aesthetics*) for predicting **average human
aesthetic ratings**. It does not predict commercial performance, and it is trained largely on
photography — its calibration on stylized game art is unvalidated. Report it with both caveats
or not at all.

### Consistency across an asset set

Highly actionable for production. Embed every asset, compute the centroid, and flag outliers
by distance.

This finds assets that drifted from the established direction — a real, common, expensive
problem on distributed art teams. Report the outlier list with distances and let an art
director judge; do not declare assets "wrong".

## Comparative positioning

Never analyze a single image in isolation and pronounce on it. Always compare against a
**named corpus with stated selection criteria**.

```
## Visual positioning: <title> key art

Corpus: <N> titles, selected by <written criteria>, assembled <date>
Method: CLIP ViT-B-32 (laion2b_s34b_b79k), cosine similarity on key art
Reproducibility: seed <x>, images at <resolution>

### Measured
Palette: <top clusters + coverage>
Value: mean <x>, std <x>, thumbnail contrast <x>
Nearest corpus neighbors: <title (0.83)>, <title (0.79)>, <title (0.77)>
Most distant: <title (0.31)>

### Observed patterns (correlation in a biased sample, not causation)
<N> of the <M> highest-reviewed titles in this corpus share <property>.
This is a description of this corpus. Confounded by genre, budget, marketing,
timing, and IP. It does not establish that the property causes reception.

### Judgment (opinion, explicitly)
<assessment>. This is art-direction opinion informed by the measurements above,
not a finding derived from them.

### Actionable and measurable
- Thumbnail contrast <x> is below <corpus median>. At store-icon scale the
  composition loses its read. This is measurable and fixable.
```

## Working with generated reference imagery

When producing mood boards or style explorations:

- Label generated images as generated, always, in the deliverable itself
- Never present generated art as an existing title's art
- Treat it as *communication of a direction*, not evidence about the market
- Flag that generated imagery cannot validate whether a human art team can achieve the look at
  production scale, on budget, consistently — which is usually the real question

## Refusals

```
"Will this art style sell well?"

I can't answer that, and neither can anyone else from public data. Art style
co-varies with genre, budget, marketing spend, platform, timing, and IP, and no
public dataset controls for those confounders.

What I can measure:
1. Palette, value structure, thumbnail legibility — objective, reproducible
2. Position relative to a named comparable corpus — where you sit visually
3. Consistency across your asset set — production drift detection
4. What players say about comparable titles' visuals [Tier A, Steam reviews]

Item 4 is the closest thing to a market signal available, and it is real
player language rather than my aesthetic opinion. I'd start there.
```

That redirect is the pattern: replace an unanswerable aesthetic-market question with a
measurable one plus real player evidence.

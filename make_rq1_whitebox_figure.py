"""White-box view of RQ1 (single-column figure): how file occurrences become the RQ1
metrics, on a toy example of six files.
Usage: python code/make_rq1_whitebox_figure.py report/figures/rq1_whitebox"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures/rq1_whitebox"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"]})
K = "#111111"; GRAY = "#e6e6e6"
SHA = {"a1": "#a9cbe8", "b2": "#fbeeb0", "c3": "#e2e2e2"}  # one color per content
W, H = 100, 108                     # 1 unit = 0.034 in, same scale on both axes
fig, ax = plt.subplots(figsize=(3.4, 3.672)); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
TFS, FS, NFS = 6.8, 5.4, 5.2         # title, table, note font sizes


def region(x, y, w, h, title):
    ax.add_patch(Rectangle((x, y), w, h, fc="none", ec=K, lw=0.8, ls=(0, (4, 2.5))))
    ax.text(x + 1.5, y + h - 1.3, title, fontsize=TFS, weight="bold", va="top")


def table(x, y, widths, rows, header, colors, rh=4.2):
    xs = [x]
    for w_ in widths:
        xs.append(xs[-1] + w_)
    for j, h_ in enumerate(header):
        ax.add_patch(Rectangle((xs[j], y), widths[j], rh, fc=GRAY, ec=K, lw=0.5))
        ax.text(xs[j] + widths[j] / 2, y + rh / 2, h_, fontsize=FS, weight="bold", ha="center", va="center")
    for i, r in enumerate(rows):
        yy = y - (i + 1) * rh
        for j, v in enumerate(r):
            ax.add_patch(Rectangle((xs[j], yy), widths[j], rh, fc=colors[i][j] or "white", ec=K, lw=0.4))
            ax.text(xs[j] + widths[j] / 2, yy + rh / 2, v, fontsize=FS, ha="center", va="center")
    return y - len(rows) * rh


def note(x, y, text):
    ax.text(x, y, text, fontsize=NFS, va="top", linespacing=1.25)


def arrow(p0, p1):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.2",
                                                      color=K, lw=0.8, shrinkA=0, shrinkB=0))


def mbox(x, y, w, h, title, lines):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc="white", ec=K, lw=0.7))
    ax.text(x + 1.5, y + h - 0.8, title, fontsize=FS + 0.2, weight="bold", va="top")
    if lines:
        ax.text(x + 1.5, y + h - 4.0, "\n".join(lines), fontsize=NFS, va="top", linespacing=1.1)


# (1) file occurrences: top, full width
region(1, 65, 98, 42.5, "(1) File occurrences")
files = [("1", "A", ".claude/skills/pdf/SKILL.md", "a1", "canonical"),
         ("2", "B", "skills/pdf/SKILL.md", "a1", "skills-dir"),
         ("3", "C", ".claude/skills/pdf/SKILL.md", "a1", "canonical"),
         ("4", "D", ".claude/skills/lint/SKILL.md", "b2", "canonical"),
         ("5", "D", ".codex/skills/lint/SKILL.md", "b2", "skills-dir"),
         ("6", "E", "docs/deploy/SKILL.md", "c3", "other")]
cols = [[None, None, None, SHA[f[3]], None] for f in files]
bottom = table(4, 97.5, [6, 8, 40, 8, 17], files, ["#", "repo", "path", "sha", "location"], cols)
note(4, bottom - 1.2, "location: canonical = .claude/skills/<name>/; skills-dir = any other\n"
                      "skills/<name>/ folder; other = everything else.")

# (2) group by file_sha: bottom left
region(1, 1, 45, 60, "(2) Group by file_sha")
groups = [("a1", "3", "3", "cross-repo"), ("b2", "2", "1", "within-repo"), ("c3", "1", "1", "single")]
cols = [[SHA[g[0]], None, None, None] for g in groups]
bottom = table(3, 50, [7, 8.5, 9.5, 16], groups, ["sha", "files", "repos", "label"], cols)
note(3, bottom - 2, "files = occurrences of the content\n"
                    "repos = distinct repositories\n\n"
                    "cross-repo: repos ≥ 2\n"
                    "within-repo: files ≥ 2, repos = 1\n"
                    "single: files = 1")
arrow((23.5, 65), (23.5, 61.2))

# (3) RQ1 metrics: bottom right
region(49, 1, 50, 60, "(3) RQ1 metrics")
x0, w0 = 51, 46
mbox(x0, 41.0, w0, 13.2, "Reuse shares",
     ["duplicated = (3 + 2) / 6 = 83%", "cross-repo = 3 / 6 = 50%", "within-repo only = 2 / 6 = 33%"])
mbox(x0, 27.0, w0, 13.2, "Reuse distribution",
     ["repos per content: 1, 1, 3", "Gini of repos per content", "top-k share of cross-repo files"])
mbox(x0, 13.0, w0, 13.2, "Location comparisons",
     ["% cross-repo: canonical 2/3,", "skills-dir 1/2, other 0/1", "chi-square test, odds ratios"])
mbox(x0, 2.2, w0, 10.0, "Robustness", ["repeat without short contents", "and forked repositories"])
arrow((46.2, 32), (48.8, 32))

fig.savefig(OUT + ".pdf", bbox_inches="tight", pad_inches=0.02)
fig.savefig(OUT + ".png", dpi=300, bbox_inches="tight", pad_inches=0.02)
print("Wrote", OUT + ".pdf/.png")

"""Animated case file: 6 unknown trajectories on the Bloch sphere ->
QSLEUTH discovers the processes, attributes every string, certifies
physicality. Every number in the verdict is computed live.
Run: python make_gif.py  (needs matplotlib + pillow)"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from qsleuth import Bloch, QSleuth, RNG

BG, GREY = "#0a0e1a", "#66707d"
COLS = ["#38d0ff", "#ff9f43", "#2ecc71", "#ff5c5c", "#c56cf0"]

B = Bloch(1)
K_true, seq = 3, 40
truth = [B.random_channel(gamma=0.035, scale=0.55) for _ in range(K_true)]

# fit on a background caseload; display 6 fresh "strings"
bg = [B.trajectory(truth[int(j)], seq) for j in RNG.integers(0, K_true, 60)]
s = QSleuth(B).fit(bg, K_candidates=range(1, 6), restarts=4)
amap = [int(np.argmin([np.linalg.norm(a - Mt) for Mt in truth]))
        for a in s.atoms]

show_j = [0, 0, 1, 1, 2, 2]
strings = [B.trajectory(truth[j], seq) for j in show_j]
attr = [s.attribute(tr)[0] for tr in strings]
ok = sum(amap[attr[i]] == show_j[i] for i in range(6))
worst_choi = min(s.choi)
print(f"verdict: K={s.K} (truth {K_true}) | attribution {ok}/6 | "
      f"min Choi {worst_choi:+.3f}")

fig = plt.figure(figsize=(5.8, 5.8), dpi=82, facecolor=BG)
ax = fig.add_subplot(111, projection="3d", facecolor=BG)
u, v = np.mgrid[0:2*np.pi:36j, 0:np.pi:18j]

FR, REVEAL = 66, 38
def draw(f):
    ax.cla(); ax.set_facecolor(BG); ax.set_axis_off()
    ax.plot_wireframe(np.cos(u)*np.sin(v), np.sin(u)*np.sin(v), np.cos(v),
                      color="#2c3a4d", linewidth=0.4, alpha=0.55)
    n = max(2, int(seq * min(1.0, f / (REVEAL - 4))))
    solved = f >= REVEAL
    for i, tr in enumerate(strings):
        c = COLS[attr[i] % len(COLS)] if solved else GREY
        ax.plot(tr[:n, 0], tr[:n, 1], tr[:n, 2], color=c,
                lw=2.4 if solved else 1.6, alpha=0.95 if solved else 0.8)
        ax.scatter(*tr[min(n, seq)-1, :3], color=c, s=26)
    ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(-1, 1)
    ax.view_init(elev=18, azim=25 + f * 1.4)
    ax.set_title("QSLEUTH — animated case file",
                 color="#38d0ff", fontsize=17, fontweight="bold", pad=2)
    if not solved:
        msg = "6 trajectories · origin UNKNOWN · analyzing..."
        col = "#c8d6e5"
    else:
        msg = (f"K = {s.K} processes discovered (truth {K_true})   ·   "
               f"attribution {ok}/6   ·   all atoms CPTP "
               f"(min Choi {worst_choi:+.3f})")
        col = "#2ecc71"
    fig.texts.clear()
    fig.text(0.5, 0.055, msg, ha="center", color=col, fontsize=11.5)
    fig.text(0.5, 0.018, "computed live by make_gif.py · "
             "github.com/holland202/qsleuth", ha="center",
             color="#66707d", fontsize=9)

anim = FuncAnimation(fig, draw, frames=FR)
anim.save("assets/qsleuth_case.gif", writer=PillowWriter(fps=12),
          savefig_kwargs={"facecolor": BG})
print("saved assets/qsleuth_case.gif")

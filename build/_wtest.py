import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
cands = {
 "v8a": r"M_{1},M_{2},M_{3}\ (3\text{-matching}),\ B_{1},B_{2},B_{3},B_{4}\ (K_{3}\cup 3K_{2}),\ 3\cdot 3+4\cdot 6=33",
 "v8b": r"M_{1},M_{2},M_{3}\ \mathrm{and}\ B_{1},B_{2},B_{3},B_{4}:\ 3\text{-matching, }K_{3}\cup 3K_{2},\ 3\cdot 3+4\cdot 6=33",
 "E5c": r"\mathrm{minsq}(36,33)=33,\ \ \mathrm{minsq}(190,232+t)=316+3t,\ \ \mathrm{minsq}(180,267-t)=441-3t",
 "E5d": r"\mathrm{minsq}(36,33){=}33,\quad\mathrm{minsq}(190,232{+}t){=}316{+}3t,\quad\mathrm{minsq}(180,267{-}t){=}441{-}3t",
 "E7": r"126\cdot 4+280\cdot 1=784\quad\mathrm{but}\quad 129\cdot 4+274\cdot 1+3\cdot 0=790",
 "E1": r"3\left(5\binom{5}{2}+\binom{4}{2}\right)+4\left(\binom{8}{2}+3\binom{7}{2}\right)=3\cdot 56+4\cdot 91=532",
 "E3": r"G=\sum_{s=1}^{7}\sum_{B\in\mathcal{P}_{s}}K_{|B|},\qquad \sum_{B\in\mathcal{P}_{s}}|B|=29",
}
for k,v in cands.items():
    fig = plt.figure(figsize=(0.01,0.01))
    try:
        fig.text(0,0, f"${v}$", fontsize=13)
        fig.savefig("build/_w.png", dpi=300, bbox_inches="tight", pad_inches=0.02, transparent=True)
        w,h = Image.open("build/_w.png").size
        s = min(1.0, 11.6/(w/300*2.54))
        print(f"{k}: {w/300*2.54:.2f}cm  scale={s:.2f}  eff_font={13*s:.1f}pt")
    except Exception as e:
        print(f"{k}: FAIL {str(e).splitlines()[0][:80]}")
    finally:
        plt.close(fig)

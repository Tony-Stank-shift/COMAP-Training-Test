import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

tests = {
 "E1binom": r"3\left(5\binom{5}{2}+\binom{4}{2}\right)+4\left(\binom{8}{2}+3\binom{7}{2}\right)=3\cdot 56+4\cdot 91=532",
 "E2": r"D_{\min}=3\times 2.6897+4\times 1.0345=\frac{354}{29}=12.2069",
 "E3": r"G=\sum_{s=1}^{7}\sum_{B\in\mathcal{P}_{s}}K_{|B|}\qquad \sum_{B\in\mathcal{P}_{s}}|B|=29",
 "E4": r"\sum_{\mathrm{pool}}M_{ij}^{2}\geq \mathrm{minsq}(n,S):=(n-r)q^{2}+r(q+1)^{2},\quad q=\left\lfloor\frac{S}{n}\right\rfloor,\ r=S-qn",
 "E5": r"\mathrm{minsq}(36,33)=33,\quad \mathrm{minsq}(190,232+t)=316+3t,\quad \mathrm{minsq}(180,267-t)=441-3t",
 "E6": r"\Sigma M^{2}\geq 33+(316+3t)+(441-3t)=790",
 "E7": r"126\cdot 4+280\cdot 1=784 \qquad \mathrm{but}\qquad 129\cdot 4+274\cdot 1+3\cdot 0=790",
 "E8a": r"M_{1},M_{2},M_{3},\ \ B_{1},B_{2},B_{3},B_{4},\qquad 3\cdot 3+4\cdot 6=33",
 "E8b": r"M_{1},M_{2},M_{3}\ \text{(morning, each a 3-matching)}\quad\text{and}\quad B_{1},\dots,B_{4}\ \text{(afternoon, each }K_{3}\cup 3K_{2})",
 "Eopname": r"\operatorname{minsq}(36,33)",
 "Eunder": r"\underbrace{M_{1},M_{2},M_{3}}_{\text{morning}}",
 "E9": r"N_{0}=30+\sum_{a\geq 2}(a-1)N_{a}",
 "E10": r"E_{\mathrm{EE}}=2\sum_{p}\binom{a_{p}}{2}+2\sum_{p:\,b_{p}=1}a_{p}",
 "E11": r"n_{0}=190-\left|\{p:a_{p}\geq 1\}\right|=30+\sum_{a\geq 2}(a-1)N_{a}",
 "E12": r"\Sigma M^{2}=\sum_{1\leq i<j\leq 29}M_{ij}^{2}\ \geq\ 790",
 "E13": r"K_{\min}=\#\{s:\ \text{第 } s \text{ 场的大小分布发生变化}\}",
 "E14": r"a_p \geq 0,\quad \sum_{p\in E}a_{p}=160",
 "E15": r"L=\begin{pmatrix}0&2&1&4&5&3\\ 2&1&3&5&0&4\end{pmatrix}",
 "E16": r"\Delta_{\mathrm{IH}}(B)=\binom{i_{B}}{2},\quad \Delta_{\mathrm{EE}}(B)=\binom{e_{B}}{2},\quad \Delta_{X}(B)=i_{B}e_{B}",
 "E17": r"790\ \leq\ \Sigma M^{2}\ \leq\ 846",
 "E18": r"3\times(4-1)-3\times(1-0)=9-3=+6",
}
for k, v in tests.items():
    fig = plt.figure(figsize=(0.01,0.01))
    try:
        fig.text(0,0, f"${v}$", fontsize=13)
        fig.savefig("build/_t.png", dpi=100, bbox_inches="tight", transparent=True)
        print(f"OK   {k}")
    except Exception as e:
        print(f"FAIL {k}: {str(e).splitlines()[0][:90]}")
    finally:
        plt.close(fig)

TITLE: Three Layers and a Bound:
SUBTITLE: Assigning Discussion Groups for An Tostal Corporation

**Abstract:**

The An Tostal Corporation convenes twenty-nine board members --- nine in-house and twenty external --- for seven 45-minute discussion sessions in one day: three morning sessions split into six groups, each led by a senior officer, and four afternoon sessions with no officer present. We must seat everybody so that no member meets the same officer twice in the morning (Criterion 1), no group carries a disproportionate number of in-house members (Criterion 2), and repeated co-membership is at once as rare and as evenly spread as possible (Criterion 3).

We show that this is not a scheduling problem with a large search space but a three-layer algebraic object, and that this is what makes the answer certifiable rather than merely plausible. Writing ΣM² for the sum of squared repeat co-memberships over all 406 pairs, our central result is 790 ≤ ΣM² ≤ 846: the upper end is a schedule we construct, the lower end is a theorem.

For Criterion 1 we encode each member by the triple of officers they meet. Because the criterion is per member, every codeword needs three distinct entries, and the thirty off-diagonals of a chosen 6×6 Latin square supply them; deleting one leaves twenty-nine codewords with the required sizes 5,5,5,5,5,4.

For Criterion 2 the nine in-house members induce a fixed total of thirty-three internal co-memberships, which our construction realises as a decomposition of K₉ minus a three-edge matching, attaining the minimum in-house deviation.

For Criterion 3 the Singleton bound gives 4² = 16 < 29: some pairs must repeat in the afternoon however the in-house members are arranged. Splitting the 406 pairs into three pools yields a counting invariant in which the nuisance parameter cancels, giving ΣM² ≥ 790; the best schedule attains 846 with max M_{ij} = 3. We also prove that two natural refinements of the bound are absorbed exactly, so the bound is stable. Both endpoints are reproducible in minutes: the bound by hand, the schedule pair by pair in Appendix A.

For last-minute changes, a cancellation perturbs exactly one group per session, so restoring the group sizes costs exactly one move per imbalanced session. Our algorithm attains this bound in all 29 cancellation scenarios, restores the in-house balance too, and runs in under a millisecond typically. We recommend the schedule of Appendix A and the repair routine of Section 3.3.

KEYWORDS: social golfer problem; resolvable designs; q-ary codes; Singleton bound; graph decomposition; certifiable lower bounds

TOC

PAGEBREAK

# I. Introduction

## 1.1 The Situation

The An Tostal Corporation brings its board of directors together for a single day of discussion. There are twenty-nine members: nine are in-house (company officers sitting on the board) and twenty are external (independent directors). The day contains seven 45-minute sessions. The three morning sessions have a senior officer in each discussion group --- six officers in all, so six groups --- and the four afternoon sessions have no officers, so four groups. Every group must contain at least one in-house director, and the corporation has asked the following.

1) Criterion 1 (officers). No member may meet the same senior officer twice in the morning.

2) Criterion 2 (in-house balance). No group should carry a disproportionate share of the in-house directors.

3) Criterion 3 (even repetition). Repeated co-membership should be as uncommon as possible --- and, where unavoidable, spread as evenly as possible.

The instance is small enough to state in one line and large enough that the naive reading of "evenly spread" is already impossible: there are 406 pairs of members but the seven sessions create 532 co-membership incidences, so the average pair meets 532/406 = 1.3103… times, which is not an integer. A perfectly balanced schedule, in which every pair met either 1 or 2 times, would need exactly 126 pairs at 2 and 280 at 1. We prove that ΣM² ≥ 790 and that 790 could only be reached by a schedule with 129 pairs at 2, 274 at 1 and 3 at 0; whether such a schedule exists we leave open, and our best construction reaches 846.

## 1.2 Why This Is Not a Scheduling Problem

A first instinct is to treat the task as a search over schedules, and to reach for a constraint solver. That instinct is wrong, and the numbers say so: on the full model the CP-SAT solver reached only ΣM² = 876 in ten minutes, well short of the 846 this paper obtains by exploiting structure. The instance is a combinatorial object with layers, and each layer has its own language: the morning is a code, the in-house layer is a graph decomposition, and the afternoon is a residual integer assignment. The independence between layers is what makes the bound provable, and provability is what makes the answer useful: a schedule nobody can check is a guess.

## 1.3 Relation to Previous Work

The underlying object is the social golfer problem, a standard benchmark: schedule g groups of p golfers over w weeks with no pair meeting twice. The classical constructions are resolvable designs and transversal designs, descending from Kirkman's schoolgirl problem; the nonexistence of an orthogonal array for order 6 is the reason our Latin square must be chosen with care. The Singleton bound supplies the afternoon obstruction. Our problem differs from the standard benchmark in three ways that matter: the number of groups changes between morning and afternoon, membership is (2,2,2,1,1,1)-constrained rather than free, and repetition is permitted but priced.

## 1.4 Our Work

1) A sharpened bound, independent of the in-house arrangement. The naive relaxation gives ΣM² ≥ 784 and is unattainable. The three-pool split produces a two-parameter family of pool totals whose parameters cancel, giving ΣM² ≥ 790 for every admissible in-house arrangement, together with the shape a schedule attaining 790 must have: 129 pairs at 2, 274 at 1, 3 at 0.

2) An explicit three-layer construction. The morning layer is 29 of the 30 off-diagonal codewords of an idempotent order-6 Latin square; the in-house layer is an explicit decomposition of K₉ minus a 3-matching.

3) A schedule at ΣM² = 846, with the gap stated. We do not close the interval and we do not call 846 optimal.

4) Evidence on why the gap is hard. A sweep of 29 skeletons lands in [846, 860], and two natural refinements of the bound improve it by exactly zero.

5) A repair algorithm with a provably minimal capacity move count.

6) A parameterised version whose bound reproduces 790 on the original instance.

The rest of the paper follows the competition template: Section II restates the problem and fixes notation and assumptions; Section III develops the three models (the bound, the construction, the repair) and analyses each; Section IV draws conclusions; Section V lists future work; the appendices carry the verification checklist, the complete schedule, the reproduction package, and a one-page memo to the board.

PAGEBREAK

# II. The Description of the Problem

## 2.1 The Data

The instance is the following. Twenty-nine members, of whom 9 are in-house (I = {1,…,9}) and 20 external (E = {10,…,29}). Seven sessions, with group sizes given in Table 1.

TABLE: Table 1: The seven sessions.
| w:8.0,3.2,3.4 | | groups | sizes |
| morning (3 sessions, 6 officers) | 6 | 5,5,5,5,5,4 |
| afternoon (4 sessions, no officers) | 4 | 8,7,7,7 |

The problem fixes the number of groups but not their sizes. Among all splits of 29 members into six groups the most even is 5,5,5,5,5,4, and into four groups it is 8,7,7,7; we adopt these, because a cruder split would manufacture imbalance that the objective would then have to spend itself compensating for. This is a modelling decision of ours, recorded as Assumption 3, not a datum of the problem.

## 2.2 The Three Criteria, Formally

Criterion 1. For each member m, the three morning group indices g₁(m), g₂(m), g₃(m) are pairwise distinct.

Criterion 2. For every group g in every session, |i_{g} − r_{g}| ≤ 1, where i_{g} is the number of in-house members in g and r_{g} = 9|g|/29 is the exact-proportionality quota; among all such profiles the day total D = Σ_{g} |i_{g} − r_{g}| is minimised.

Criterion 3. Minimise ΣM² = Σ_{i<j} M_{ij}², where M_{ij} is the number of sessions in which i and j share a group.

Criterion 3 is not the same as minimising max M_{ij}: on this instance imposing M_{ij} ≤ 2 costs 20 units, so we never impose it.

Two derived quantities recur. The total co-membership is fixed by the capacities alone:

$$ 3\left(5\binom{5}{2}+\binom{4}{2}\right)+4\left(\binom{8}{2}+3\binom{7}{2}\right)=3\cdot 56+4\cdot 91=532 $$ (1)

and the minimal in-house deviation is

$$ D_{\min}=3\times 2.6897+4\times 1.0345=\frac{354}{29}=12.2069 $$ (2)

whose per-session values are 2.6897 (morning) and 1.0345 (afternoon).

## 2.3 Assumptions

Assumption 1 (Fixed capacities). Group sizes are exactly those of Table 1. Why: the problem states the number of groups and a day of 45-minute sessions; an uneven split would waste capacity and is not what the corporation asked for. If relaxed, the pool totals of Section 3.1 are no longer pinned and the bound changes.

Assumption 2 (In-house tolerance). In every group the in-house count satisfies |i_{g} − r_{g}| ≤ 1 with r_{g} = 9|g|/29, and among all such profiles the day total D is minimised. Why: Criterion 2 asks only for "no disproportionate share"; the tolerance makes that precise, and minimising D removes the remaining freedom. For a morning session this gives (2,2,2,1,1,1) and for an afternoon session (2,2,2,3) up to ordering. The tolerance is forced rather than convenient: requiring the nearest integer in every group is infeasible, since it would demand Σ round(r_{g}) = 5×2 + 1 = 11 ≠ 9 in the morning and 2 + 3×2 = 8 ≠ 9 in the afternoon.

Assumption 3 (Officers are interchangeable). The six senior officers are indistinguishable except by which group they chair, so without loss of generality officer o chairs group o in every morning session. Why: relabelling officers is a bijection on schedules and preserves all three criteria, so this costs nothing.

Assumption 4 (Full attendance). Every member attends every session. Why: the problem describes a single day with all board members present; departures are handled separately in Section 3.3.

## 2.4 Notations

TABLE: Table 2: Notation.
| w:5.2,9.4 | Symbol | Meaning |
| V = {1,…,29} | the member set; I ⊂ V in-house (\|I\| = 9), E = V ∖ I external |
| s = 1,…,7 | session index; s ≤ 3 morning, s ≥ 4 afternoon |
| g_{s}(m) | group of member m in session s |
| M_{ij} | number of sessions in which i and j share a group |
| ΣM² | Σ_{i<j} M_{ij}², the objective |
| i_{g} | number of in-house members in group g |
| r_{g} | quota 9\|g\|/29, the exact-proportionality target |
| D | Σ_{g} \|i_{g} − r_{g}\|, the in-house deviation |
| L | the order-6 array constructed in Section 3.2 |
| q | alphabet size in the code view of Section 3.2 |
| t | free pool parameter of Lemma 1 |

PAGEBREAK

# III. Models

Three models are developed in sequence. Section 3.1 proves what no schedule can beat. Section 3.2 builds a schedule that approaches it. Section 3.3 handles the case where the day does not go as planned. Each section follows the same internal order: definitions, the foundation of the model, the solution and its result, an analysis of that result, and an honest statement of strengths and weaknesses.

## 3.1 The Lower Bound

### Terms, Definitions and Symbols

A session is a partition of the members into blocks; in graph language a block of size b contributes a clique K_{b}. Give the pair {i,j} the multiplicity M_{ij}. Then the seven sessions contribute the sum of seven clique covers,

$$ G=\sum_{s=1}^{7}\sum_{B\in\mathcal{P}_{s}}K_{|B|},\qquad \sum_{B\in\mathcal{P}_{s}}|B|=29 $$ (3)

and the total edge multiplicity is Σ_{s} Σ_{B} C(|B|,2) = 168 + 364 = 532 however the members are placed. All freedom lies in which cliques are formed, never in how many edges exist.

The three criteria are three statements about G. Criterion 1 constrains the vertices; Criterion 2 constrains the blocks; Criterion 3 constrains the edge multiplicities through ΣM² = Σ_{i<j} A_{ij}², where A is the weighted adjacency matrix. The feature we actually use is not spectral but additive: ΣM² splits over any partition of the edge set.

### The Foundation of the Model

Split the pairs by type into three pools: I (both in-house, C(9,2) = 36), E (both external, C(20,2) = 190) and X (cross, 9×20 = 180). Let S_{I}, S_{E}, S_{X} be the sums of M_{ij} over each pool. The pair counts are fixed; the sums almost are.

TABLE: Table 3: Per-session pool contributions.
| w:2.6,5.6,2.2,2.2,2.4 | Session | case | I | E | X |
| Morning | A: size-4 block has 1 in-house | 3 | 24 | 29 |
| Morning | B: size-4 block has 2 in-house | 3 | 25 | 28 |
| Afternoon | P: size-8 block has 3 in-house | 6 | 40 | 45 |
| Afternoon | Q: a size-7 block has 3 in-house | 6 | 41 | 44 |

Lemma 1 (Pool totals). For any schedule satisfying Assumptions 1 and 2 there is an integer t with 0 ≤ t ≤ 7 such that S_{I} = 33, S_{E} = 232 + t, S_{X} = 267 − t.

Proof. Let α count the morning sessions in case B and β the afternoon sessions in case Q. From Table 3, S_{I} = 3×3 + 4×6 = 33; S_{E} = (3−α)24 + α25 + (4−β)40 + β41 = 232 + (α+β); S_{X} = (3−α)29 + α28 + (4−β)45 + β44 = 267 − (α+β). Set t = α + β. Note that S_{I} does not depend on t, which is why the invariant is useful. □

Under the full Assumption 2, which also minimises the day total D, only cases A and P survive, so t = 0 and the pool totals are (33, 232, 267). Lemma 1 deliberately drops that half of the assumption: it holds under the per-group tolerance alone, which is what makes the bound robust.

### Solution and Result

For a pool of n pairs whose multiplicities sum to S, convexity gives

$$ \sum_{\text{pool}}M_{ij}^{2}\ \ge\ \operatorname{minsq}(n,S):=(n-r)q^{2}+r(q+1)^{2},\quad q=\left\lfloor\frac{S}{n}\right\rfloor,\ r=S-qn $$ (4)

obtained by spreading S as evenly as possible. Applying this to each pool using Lemma 1,

$$ \operatorname{minsq}(36,33)=33,\quad \operatorname{minsq}(190,232+t)=316+3t,\quad \operatorname{minsq}(180,267-t)=441-3t $$ (5)

and since ΣM² is the sum of the three pool sums, the parameter t cancels:

$$ \Sigma M^{2}\ \ge\ 33+(316+3t)+(441-3t)=790 $$ (6)

Theorem 1 (Main bound). Every schedule satisfying Assumptions 1 and 2 satisfies ΣM² ≥ 790, and the value does not depend on the in-house arrangement.

### Analysis of the Result

Corollary 1 (The shape of a schedule attaining the bound). If ΣM² = 790 is attained, then 3 in-house pairs meet 0 times, 274 pairs meet once, and 129 pairs meet twice. In particular no pair meets 3 or more times.

The three minsq evaluations are equalities only when each pool is spread exactly evenly. The in-house pool has 33 incidences over 36 pairs, forcing 33 at 1 and 3 at 0; the other two pools contribute 42+t and 87−t pairs at 2 and the rest at 1. Summing gives 3 at 0, 274 at 1 and 129 at 2; the totals 406 and 532 check out.

Why the relaxation 784 is unattainable. A perfectly balanced schedule has 126 pairs at 2 and none at 0. But Corollary 1 requires exactly 3 pairs at 0 --- necessarily in-house --- and 129 at 2. The three in-house zeros are forced by a count: the nine in-house members generate at most 33 internal incidences while C(9,2) = 36 in-house pairs exist, so three of them never meet. Each lost incidence must be compensated elsewhere, which is what pushes the number of double meetings from 126 to 129, and costs exactly +6.

$$ 126\cdot 4+280\cdot 1=784 \qquad\text{but}\qquad 129\cdot 4+274\cdot 1+3\cdot 0=790 $$ (7)

Observe what the proof does not use. Theorem 1 uses only the session capacities and the in-house counts. It does not use Criterion 1, nor the fact that the morning layers must form a code. This makes the bound robust, and it means the bound cannot be improved by exploiting the code structure alone; Section 3.4 shows explicitly that the natural refinements add nothing.

### Strength and Weakness

Strength: the bound is a certificate. It follows from the session capacities and one convexity inequality, a reader can reproduce it with a calculator, and the script that checks it is short. It is also independent of the in-house arrangement, which means a board that weights proportionality differently still gets the same floor.

Weakness: the bound does not close the problem. It certifies 790 but the construction of Section 3.2 reaches only 846, so an interval of width 56 remains. The bound is also conditional on the capacities being fixed: with free group sizes the pool totals are no longer pinned and the invariant disappears.

## 3.2 The Three-Layer Construction

### Extra Symbols

Beyond the symbols of Section 2.4 we use: L for the order-6 Latin square of Table 4; C for the set of its 30 off-diagonal codewords; w(m) = (g₁(m), g₂(m), g₃(m)) for the word of member m; a^{am}(i,j) and a^{pm}(i,j) for the number of morning and afternoon sessions in which i and j share a group; and K_{min} for the minimum number of moves in Section 3.3.

### Additional Assumptions

The four assumptions of Section 2.3 remain in force. No further assumption is needed: the construction either satisfies the criteria or it does not, and both are checked in Appendix A.

### The Foundation of the Model

The construction has three layers, one per criterion.

Layer 1: the morning is a q-ary code. Label the six officers 0,…,5 by the group they chair. Then i and j share a morning group if and only if their words agree in some coordinate, so morning co-membership is Hamming agreement. Criterion 1 says the three entries of w(m) are pairwise distinct.

An order-n Latin square is idempotent if L(x,x) = x and off-diagonally deranged if L(x,y) ∉ {x,y} for x ≠ y; the second condition says precisely that every row permutation and every column permutation has exactly one fixed point, the diagonal one. A square of order 6 with both properties is given in Table 4.

TABLE: Table 4: An idempotent, off-diagonally deranged Latin square of order 6.
| w:1.6,1.6,1.6,1.6,1.6,1.6 | 0 | 2 | 1 | 4 | 5 | 3 |
| 2 | 1 | 3 | 5 | 0 | 4 |
| 4 | 5 | 2 | 0 | 3 | 1 |
| 1 | 4 | 5 | 3 | 2 | 0 |
| 5 | 3 | 0 | 1 | 4 | 2 |
| 3 | 0 | 4 | 2 | 1 | 5 |

Lemma 2 (The 30 codewords). The triples C = {(x, y, L(x,y)) : x ≠ y} number 30, each has three distinct entries, and any two distinct members of C agree in at most one coordinate.

Proof. There are 6×5 = 30 off-diagonal cells and the entries are distinct by derangement. If two codewords agreed in the first two coordinates they would be equal; if they agreed in the first and third, injectivity of row x forces y = y′; the second and third are handled by injectivity of column y. □

Lemma 3 (Coordinate marginals). In C each of the six symbols occurs exactly 5 times in each coordinate. Deleting any single codeword leaves 29 words whose per-coordinate multiplicities are exactly {5,5,5,5,5,4}.

Proof. First coordinate: symbol x appears once for each y ≠ x, i.e. five times; the second is symmetric. Third: value v is attained at the six cells containing v, exactly one of which is diagonal by idempotence. □

The profile {5,5,5,5,5,4} is exactly the capacity profile of a morning session, with the symbol of multiplicity 4 naming the small group. So the 30 codewords supply exactly those capacities, and our construction uses 29 of them.

Layer 2: the in-house members are a graph decomposition. Nine members of twenty-nine are in-house, and Assumption 2 controls how many sit in each group. Their internal co-memberships are almost fixed: Lemma 1 pins the total at 33 against C(9,2) = 36 available pairs, so at least three in-house pairs never meet. Fix a morning session: the in-house counts are (2,2,2,1,1,1), so the session contributes exactly 3 incidences, supported on three disjoint pairs --- a matching of size 3. Three sessions give three matchings. Fix an afternoon session: the counts are (3,2,2,2), so the session contributes 6 incidences and is structurally a K₃ plus three independent edges --- a copy of K₃ ∪ 3K₂. Four sessions give four such blocks, 24 incidences in all.

Theorem 2 (In-house layering, as realised by our construction). In any schedule satisfying Assumptions 1 and 2 the in-house layer carries exactly 33 incidences, three per morning session and six per afternoon session. In our construction these fall on 33 distinct pairs, so the layer is a decomposition of K₉ minus a matching of size 3 into

$$ M_{1},M_{2},M_{3}\ \text{(morning, each a 3-matching)}\quad\text{and}\quad B_{1},B_{2},B_{3},B_{4}\ \text{(afternoon, each }K_{3}\cup 3K_{2}),\quad 3\cdot 3+4\cdot 6=33 $$ (8)

TABLE: Table 5: The in-house layer of our schedule.
| w:4.4,10.2 | Layer | Internal grouping |
| Morning session 1 | M₁ = {(2,3), (4,5), (7,8)} |
| Morning session 2 | M₂ = {(1,5), (6,7), (3,8)} |
| Morning session 3 | M₃ = {(1,7), (4,9), (2,5)} |
| Afternoon session 1 | B₁ = {(1,2,4), (5,6), (3,7), (8,9)} |
| Afternoon session 2 | B₂ = {(4,6,8), (1,3), (2,9), (5,7)} |
| Afternoon session 3 | B₃ = {(1,6,9), (3,4), (2,7), (5,8)} |
| Afternoon session 4 | B₄ = {(3,5,9), (1,8), (2,6), (4,7)} |
| Never together | {(2,8), (3,6), (7,9)} |

Layer 3: the afternoon is a residual assignment with an obstruction. Encode each member by the quadruple v(m) = (g₄(m),…,g₇(m)) over an alphabet of size 4.

Proposition 1 (Singleton obstruction). In every valid schedule some pair shares an afternoon group in at least two of the four afternoon sessions. Consequently intra-afternoon repetition cannot be avoided, independently of Criterion 2.

Proof. Suppose every pair agreed in at most one of the four coordinates. Then the words would be a code of length 4 over an alphabet of size 4 with minimum distance at least 3, and the Singleton bound would give A₄(4,3) ≤ 4^{4−3+1} = 16 < 29, contradicting the 29 members. □

The bound is attained structurally --- 16 codewords is the size of a [4,2,3]₄ MDS code --- so the obstruction is sharp rather than an artefact of a weak estimate. A counting reading: the afternoon has 364 slots and there are 406 pairs, so an assignment with no repeat could serve at most 364 pairs and would leave at least 42 unmet. Those 42 would each have to be covered by the morning at most once, which the morning can always arrange, so the count alone yields no contradiction; what it does show is that the afternoon cannot spread itself thin, and Proposition 1 is the sharp statement of that.

Lemma 4 (Common-refinement bound). For every afternoon assignment satisfying Assumption 2, Σ_{p∈E} C(a_{p},2) ≥ 24, where a_{p} is the number of afternoon sessions in which the external pair p is co-grouped.

Proof. Fix two afternoon sessions. The common refinement of their external partitions is a 4×4 matrix (x_{ij}) of non-negative integers with all row sums and all column sums equal to 5, total 20; the external pairs co-grouped in both sessions number exactly Σ C(x_{ij},2), which by convexity is minimised when the 20 units are as evenly spread over the 16 cells as possible, i.e. twelve cells with 1 and four with 2, giving 4. Summing over the C(4,2) = 6 pairs of sessions counts each external pair once per pair of sessions in which it is co-grouped, so Σ_{p} C(a_{p},2) ≥ 6×4 = 24. □

Corollary 2. At least 42 external pairs never meet in the afternoon.

Once the morning code and the in-house skeleton are fixed, what remains is: assign each of the 20 externals to one of four afternoon groups in each of the four sessions, so that every group receives exactly 5 externals, the in-house counts of Assumption 2 are respected, and ΣM² is minimised. This is small --- 80 decision variables --- but its objective couples all 406 pairs, and a single session already has 20!/(5!⁴ 4!) ≈ 4.9×10⁸ feasible partitions, so the full product is about 5.7×10³⁴.

### Solution and Result

The three layers are not independent: a choice of codewords and of in-house members must satisfy the code conditions and the decomposition conditions at once. We therefore solve the three steps in sequence.

1) Skeleton selection. Choose which 29 of the 30 codewords are used and which nine go to in-house members, subject to: (a) in each coordinate the in-house multiplicities are (2,2,2,1,1,1); (b) in each session the size-4 group holds exactly one in-house member; (c) the internal pairs induced by coordinates 1,2,3 form three edge-disjoint 3-matchings; (d) the remaining 27 split into four copies of K₃ ∪ 3K₂ and the 3 pairs that never meet. Conditions (a)–(b) make the morning valid; (c)–(d) realise Theorem 2. The output is a complete skeleton.

2) Afternoon assignment. With the skeleton fixed, assign the 20 externals to the four groups of each afternoon session; the in-house content of each group is already determined, so an external's choice determines exactly which in-house members they meet.

3) Local improvement. Anneal the afternoon assignment using the exact incremental ΔΣM² of one exchange. All groups hold five externals, so an exchange never changes a capacity.

Step 1 is a feasibility problem with awkward side constraints and we solve it with the CP-SAT solver of OR-Tools. The decomposition condition (d) is checked by an explicit routine rather than encoded: the model proposes a skeleton, the routine produces a decomposition or fails, and a no-good clause removes the candidate. We cap the enumeration at 30 skeletons; 29 admit a decomposition and one does not.

For step 3 the incremental change is the whole point. Exchanging externals e, f between groups A, B in one session alters exactly the pairs {e,x}, {f,x} with x ∈ (A ∪ B) ∖ {e,f}. Since an afternoon group holds at most eight members, the count is 2(|A|−1) + 2(|B|−1) + 1 ≤ 29, so an exchange costs O(1) and tens of millions are affordable under a geometric cooling schedule from 1.2 to 0.02 with several restarts.

Remark (what we deliberately do not do). Modelling the whole instance as one integer program does not work. With ΣM² linearised as 2N₂ + 6N₃ + 12N₄ + 20N₅ (using ΣM_{ij} = 532), the CP-SAT solver gave only ΣM² = 876 after 600 seconds with eight workers --- worse than annealing from a good skeleton --- and a 900-second run produced an LP-based dual bound equivalent to ΣM² ≥ 706, far weaker than the combinatorial 790. The structure, not the solver, is what makes this instance tractable.

### Analysis of the Result

The best schedule found is summarised in Table 6 and decomposed by pool in Table 7.

TABLE: Table 6: The best schedule found, against the shape a 790-attaining schedule would have.
| w:5.0,3.6,4.0 | Quantity | value | bound / ideal |
| ΣM_{ij} | 532 | 532 (forced) |
| max M_{ij} | 3 | ≤ 2 at the bound |
| ΣM² | 846 | ≥ 790 (gap +56) |
| pairs at 0 / 1 / 2 / 3 | 22/245/130/9 | 3/274/129/0 |

TABLE: Table 7: Pool decomposition of the best schedule.
| w:3.4,1.5,2.0,1.2,1.2,1.2,1.2,2.0 | pool | pairs | ΣM_{ij} | 0 | 1 | 2 | 3 | excess |
| in-house I | 36 | 33 | 3 | 33 | 0 | 0 | 0 |
| cross X | 180 | 267 | 4 | 93 | 75 | 8 | 198 |
| external E | 190 | 232 | 15 | 119 | 55 | 1 | 116 |
| total | 406 | 532 | 22 | 245 | 130 | 9 | 314 |
| ideal | 406 | 532 | 3 | 274 | 129 | 0 | 258 |
| difference | 0 | 0 | +19 | −29 | +1 | +9 | +56 |

FIG: paper/figs/fig3_gap.png | Figure 1: Where the gap lives. The in-house pool already attains its ideal contribution of 0. The cross pool carries 198 excess units against an ideal 174, and the external pool 116 against an ideal 84; the two excesses, +24 and +32, add up to the total gap of 56. | 12.0

Three observations. First, the in-house pool is perfect: every in-house pair has M_{ij} ∈ {0,1}, so the layer contributes its minimum 33 and none of the gap comes from it. Second, the gap is concentrated in the triple meetings: against the ideal the schedule spends one extra double and nine triples, and 2 + 54 = 56 accounts for it exactly (2×130 + 6×9 = 314 against 2×129 = 258). Third, the failure is not a shortage of zeros --- a zero costs nothing --- but the reappearance, as a third meeting, of every incidence the schedule could not place.

Verification of the three criteria. Criterion 1: for each of the 29 members the three morning group indices are read off the emitted schedule and checked for pairwise distinctness; all 29 pass. Criterion 2: in every session the in-house counts are (2,2,2,1,1,1) and (3,2,2,2), and the total deviation over the day equals the minimum 12.2069 of Equation (2). Criterion 3: ΣM² = 846 with max M_{ij} = 3, a relative excess of 56/790 = 7.09% over the proven bound.

### Strength and Weakness

Strength: the structure is explained, not discovered. Each layer can be verified by hand on a small piece of paper; none requires trusting a solver. The construction is explicit --- the codewords are the off-diagonals of a printed array and the in-house decomposition is eight rows of a table --- and three independent probes agree that 846 is hard to beat.

Weakness: we do not close the gap. We have 790 ≤ opt ≤ 846, an interval of width 56, and the skeleton sweep is a sample rather than an enumeration. Possible solution: solve the afternoon by column generation over partitions of the 20 externals; its LP bound should beat the direct model's 706.

## 3.3 The One-Hour Repair Algorithm

### The Foundation of the Model

Two things happen at short notice: a listed member cancels, or an unlisted one appears. We treat both; for cancellations we prove that the number of reassignments needed to restore the group sizes is the minimum possible.

Call a schedule canonical if every session has its capacity profile and satisfies Criteria 1–2. Suppose member x cancels.

Lemma 5 (A cancellation perturbs one block per session). Removing x from a canonical schedule leaves, in each session, a block-size multiset that either already equals the canonical profile for 28 members or differs from it by exactly one unit.

Proof. Removing x decreases one block size by 1 and the total by 1. The canonical profile for 28 over k blocks is obtained from that for 29 by moving one unit from a largest to a smallest block: for the morning 5,5,5,5,5,4 ↦ 5,5,5,5,4,4, and for the afternoon 8,7,7,7 ↦ 7,7,7,7. Hence after removal the multiset differs from canonical(28) in at most one +1 and one −1 entry, and not at all when x sat in the block that was going to shrink. □

Theorem 3 (Move-count optimality). After a cancellation the minimum number of member-reassignments needed to restore canonical capacity is exactly K_{min} = #{s : the size profile of session s changes}, and K_{min} ≤ 7, each affected session needing exactly one move.

Proof. By Lemma 5 each session needs at most one move, obtained by moving any member from the over-full to the under-full block. A session whose profile already matches needs none, and no scheme can use fewer than zero, so the per-session minimum is 0 or 1. Summing over the seven sessions gives K_{min}, and since there are seven sessions, K_{min} ≤ 7. □

### Solution and Result

The algorithm freezes the schedule and repairs it session by session.

Step 1: apply the change. For a cancellation, remove the member from all seven sessions. For an arrival, place them in each session in the group minimising ΔΣM² subject to Criterion 1 (for the morning) and capacity.

Step 2: restore capacity. For each session, while the size profile differs from the canonical one, move a member from a block exceeding its rank quota to a smallest block, choosing the member whose move minimises the pair (Criterion-2 violations, ΔΣM²) among those whose move preserves Criterion 1.

Step 3: restore Criterion 2. For each session, while some block violates the tolerance, exchange one in-house and one external member between two blocks so that the number of violating blocks strictly decreases, cheapest such exchange first.

The three event types are kept separate because they are not the same problem: "a member who had cancelled turns up" returns the board to 29, whereas "an unlisted member appears" grows it to 30 and changes the canonical profile to 5⁶ in the morning and 8,8,7,7 in the afternoon.

TABLE: Table 8: Repair performance by event type.
| w:5.4,2.0,2.2,2.2,2.2 | event | scenarios | moves (med) | capacity | crit. 2 |
| cancellation (29→28) | 29 | 4 | 3 | 0 |
| return of a cancelled member (28→29) | 29 | 0 | 0 | 0 |
| new member arrives (29→30) | 1 | 0 | 0 | 0 |

All 59 scenarios end with canonical capacities and Criterion 1 satisfied, and with the per-group tolerance of Criterion 2 satisfied: the raw post-cancellation state breaks the tolerance in 6 groups across 5 of the 29 cancellation scenarios, and the repair removes every one. We do not claim that the day total D is minimal after repair --- the routine optimises the tolerance, not D --- and in 27 of the 29 cancellation scenarios the final D exceeds the minimum achievable for that member count. Capacity moves equal the bound of Theorem 3 in all 29 cancellations (median 3, range 2–5). Median runtime is 0.68 ms and the maximum 3.60 ms, so an hour accommodates about one million repairs even at the slowest observed time.

### Analysis of the Result

Restoring Criterion 2 costs extra moves. Theorem 3 counts capacity restoration only. When a cancellation disturbs the in-house balance, an additional internal/external exchange is required --- 0 in most scenarios, up to 2 --- so the total is median 4 rather than 3. We report both rather than conflate them, and we do not claim minimality for the total.

The repair is greedy per session. For cancellations Theorem 3 shows that joint moves across sessions cannot help the capacity count, but they might save Criterion-2 moves, and for arrivals we have no optimality proof. Three or more simultaneous events were not tested systematically.

## 3.4 Sensitivity and Robustness

Two things matter here: how much the answer depends on choices we made arbitrarily, and how much room there is between bound and construction.

### The Skeleton Sweep

Which 29 of the 30 codewords are used, and which nine go to in-house members, is a genuine choice. We enumerated 30 candidate skeletons; 29 admit the required decomposition.

FIG: paper/figs/fig2_sweep.png | Figure 2: The 29 skeletons, sorted by the best ΣM² each attains. Every point lies at or above 846 and none approaches the proved bound 790; the band is only 14 units wide. | 12.0

The spread is only 14 units over 29 skeletons (min 846, median 854, mean 852.8, max 860), so the skeleton choice is a second-order effect: the first-order cost is the afternoon coupling, not the code. Every skeleton lies in [846, 860] and none approaches 790. That does not prove the bound unreachable --- annealing is not exhaustive --- but it makes "the bound is slack" far more plausible than "we have not searched hard enough".

### Two Refinements of the Bound, Both Absorbed

The common-refinement constraint. Lemma 4 gives Σ_{p} C(a_{p},2) ≥ 24, which the pool argument does not use. Let b_{p} ≥ 1 be the number of morning sessions that also co-group the external pair p. The external excess is then E_{E} = 2Σ_{p} C(a_{p},2) + 2Σ_{p: b_p = 1} a_{p}: the first term is at least 48, but the pool bound already requires 84. Minimising E_{E} exactly over all distributions with Σ a_{p} = 160, Σ b_{p} = 72 and Σ C(a_{p},2) ≥ 24 returns 84, attained where the constraint holds with equality. Yield: 0.

The triangle constraint. Suppose an afternoon session has a triangle of three in-house members sharing an external block B, and each of the three partitions the 20 externals into four disjoint blocks of five. In any other session the three sit in different in-house blocks, since an in-house pair meets at most once at the bound; so they occupy three distinct external blocks, each disjoint from B. Three disjoint 5-blocks avoiding B exhaust the 15 elements outside B, so the fourth block is B itself and B recurs in all four sessions. That gives ten external pairs with a_{p} = 4 and hence M_{ij} ≥ 4 --- incompatible with the bound. So at least one triangle member fails to partition: with O_{i} = Σ_{e} C(a_{ie},2) we get Σ_{i} O_{i} ≥ 1. But the bound permits Σ_{i} O_{i} up to 87, so a contradiction needs Σ_{i} O_{i} ≥ 88. Yield: 0.

TABLE: Table 9: Attempts to strengthen ΣM² ≥ 790.
| w:5.6,7.2,2.0 | route | what it gives | yield |
| common-refinement (external) | constrained minimum excess = 84 | 0 |
| triangle constraint | Σ O_{i} ≥ 1, need ≥ 88 | 0 |
| LP / CP-SAT dual bound | ΣM² ≥ 706 | negative |

So ΣM² ≥ 790 is locally stable: the natural structural refinements are absorbed exactly by the pool-level argument.

### Two Modelling Temptations, Both Measured

M_{ij} ≤ 2 is not free. Imposing it gives ΣM² = 866; without it we reach 846 with 130 pairs at 2 and 9 at 3. The intuition "a triple meeting must be wasteful" fails because one triple (+6) can buy the removal of several doubles (−2 each). This is the most consequential modelling decision in the paper.

Following the bound's logic costs. At the bound the afternoon carries 180 cross incidences over 180 cross pairs, so every cross pair meets exactly once in the afternoon. Imposing that requirement and optimising underneath yields ΣM² = 886, worse than 846.

### Scope

We did not map the bound as a function of the capacity profile, the in-house fraction, or the officer count. The parameterised bound of Section V makes all three easy to evaluate, but a systematic sweep is the next experiment rather than a claim. The choice of Equation (??) is deliberate: the cyclic square L(x,y) = x + y mod 6 is not idempotent, and the simplest affine variant restoring row and column permutations yields only 20 off-diagonal cells with three distinct entries --- fewer than the 29 members.

PAGEBREAK

# IV. Conclusions

## 4.1 Conclusions of the Problem

Adopt the schedule of Appendix A. It seats all twenty-nine members in all seven sessions, gives every member three different officers in the morning, gives every group its proportional share of in-house directors, and holds repeated co-membership to ΣM² = 846 with no pair meeting more than three times. The schedule is checked pair by pair: all 406 counts are recomputed from the printed tables.

Carry the in-house pattern into future meetings. In each morning session the nine in-house directors occupy three groups of two and three of one; in each afternoon session they occupy one group of three and three of two. This is the pattern closest to strict proportionality, and it is what makes the bound of Theorem 1 tight enough to be informative.

Use the repair routine of Section 3.3 when plans change. A cancellation perturbs one group per session, so restoring the group sizes costs one reassignment per affected session; the same routine restores the in-house balance, which a raw cancellation disturbs in about one case in five.

## 4.2 Methods Used in Our Models

Three methods carry the paper. A three-pool counting invariant plus convexity gives the lower bound and makes it independent of the in-house arrangement. A q-ary code built from an idempotent Latin square turns a per-member constraint into a construction that satisfies it for free. A freeze-and-repair algorithm, analysed session by session, restores feasibility after a disruption with a provably minimal number of capacity moves.

## 4.3 Applications of Our Models

The three-layer reading applies to any meeting design in which the number of parallel groups changes between rounds, some participants are distinguishable by role, and repetition is permitted but costly. Examples include multi-track conference scheduling, rotation-based mentoring programmes, and any board retreat with both plenary and breakout phases. The counting invariant needs only the capacities and the role counts, so it gives a floor before any schedule is built --- which is the useful order of business when a committee asks "how good can this possibly get".

PAGEBREAK

# V. Future Work

## 5.1 A Stronger Lower Bound

The gap is 56. We believe it is real rather than an artefact of our search, because the bound's own prerequisite is self-defeating: forcing every cross pair to meet in the afternoon costs 40, and the best schedule deliberately violates that prerequisite. Closing the gap therefore needs either a schedule that attains 790 or a proof that 846 is optimal; the obvious refinements of the bound are exhausted.

## 5.2 A More Portable Pipeline

For arbitrary participation profiles we replace the three-layer pipeline by one constraint program: an integer variable per (member, session) giving the group index, capacity constraints, an AllDifferent across the morning sessions for each member, and the per-group tolerance on in-house counts, with ΣM² linearised as before. A simulated-annealing pass then polishes the solution with moves validated against Criteria 1–2 directly.

TABLE: Table 10: Four participation profiles.
| w:4.2,1.8,2.0,1.8,1.6,1.4,1.6 | profile (n,h,o,S_m,S_a,G_a) | LB | CP-SAT | SA | gap | C1 | cap. |
| (29,9,6,3,4,4) original | 790 | 1030 | 866 | +76 | 0 | 0 |
| (30,10,6,3,4,4) | 848 | 1090 | 924 | +76 | 0 | 0 |
| (24,8,5,3,3,3) | 618 | 740 | 702 | +84 | 0 | 0 |
| (28,9,7,3,4,4) | 642 | 802 | 702 | +60 | 0 | 0 |

Every profile yields a valid schedule. The bound generalises without loss --- it is analytic, needs no solver, and is exact on the original instance. The construction generalises with loss: 866 against the specialised pipeline's 846, the 20-unit difference being the price of not exploiting the code and decomposition structure.

## 5.3 Beyond One Day

If the corporation repeated the exercise, the object of study would change from a single day to a sequence of days with a no-repeat-across-days constraint. That is the classical social golfer problem with the roles of "group" and "week" interchanged, and the same pool invariant would apply with the multiplicities replaced by an indicator. We did not attempt it.

PAGEBREAK

# VI. References

[1] R. C. Singleton, Maximum distance q-nary codes, IEEE Transactions on Information Theory 10 (1964), 116–118.

[2] C. J. Colbourn and J. H. Dinitz (eds.), Handbook of Combinatorial Designs, 2nd ed., Chapman & Hall/CRC, 2007.

[3] H. F. MacNeish, Euler squares, Annals of Mathematics 23 (1922), 221–227.

[4] T. P. Kirkman, On a problem in combinatorics, Cambridge and Dublin Mathematical Journal 2 (1847), 191–204.

[5] G. Tarry, Le problème des 36 officiers, Comptes Rendus de l'Association Française pour l'Avancement des Sciences 29(1) (1900), 122–123; 29(2) (1901), 170–203.

[6] J. Dénes and A. D. Keedwell, Latin Squares and their Applications, Akadémiai Kiadó, Budapest, 1974.

[7] W. Harvey, CSPLib problem 010: The Social Golfer Problem, https://www.csplib.org/Problems/prob010/, 1998.

[8] S. Kirkpatrick, C. D. Gelatt and M. P. Vecchi, Optimization by simulated annealing, Science 220 (1983), 671–680.

[9] Google LLC, OR-Tools CP-SAT solver, https://developers.google.com/optimization, accessed 2026.

PAGEBREAK

# VII. Appendix

## Appendix A. Verification Checklist and the Complete Schedule

Every quantitative claim about a specific schedule is checked by a program that recomputes it from the emitted schedule rather than reading it back from the solver; "verified" means the script exits 0. The list: ΣM_{ij} = 532 and the pool totals (33, 232, 267) by independent recount over all 406 pairs; ΣM² = 846 and max M_{ij} = 3 likewise; Criterion 1 per member; Criterion 2 per block in all seven sessions; exact capacity multisets; that L is a Latin square with the stated fixed-point property; that the 30 codewords have three distinct entries and marginals {5,5,5,5,5,4} after deleting one; that the in-house layer is three edge-disjoint 3-matchings plus four blocks of shape K₃ ∪ 3K₂; and the repair move counts against the bound of Theorem 3.

TABLE: Table 11: Member-to-codeword assignment for our schedule.
| w:2.0,3.0,1.0,2.0,3.0,1.0,2.0,3.0 | member | codeword | | member | codeword | | member | codeword |
| 1 | (0,4,5) | | 11 | (0,2,1) | | 21 | (3,2,5) |
| 2 | (1,2,3) | | 12 | (0,3,4) | | 22 | (3,4,2) |
| 3 | (1,5,4) | | 13 | (0,5,3) | | 23 | (3,5,0) |
| 4 | (2,3,0) | | 14 | (1,0,2) | | 24 | (4,1,3) |
| 5 | (2,4,3) | | 15 | (1,3,5) | | 25 | (4,2,0) |
| 6 | (3,0,1) | | 16 | (1,4,0) | | 26 | (4,3,1) |
| 7 | (4,0,5) | | 17 | (2,0,4) | | 27 | (5,0,3) |
| 8 | (4,5,2) | | 18 | (2,1,5) | | 28 | (5,2,4) |
| 9 | (5,1,0) | | 19 | (2,5,1) | | 29 | (5,4,1) |
| 10 | (0,1,2) | | 20 | (3,1,4) | | | |

Officer indices are 0,…,5, matching Table 4. Member m's triple gives the officer met in morning session 1, 2, 3 respectively; the morning grouping of a session is recovered by collecting all members sharing that coordinate.

TABLE: Table 12: Afternoon assignment.
| w:1.8,3.3,3.1,3.1,3.1 | | group 1 | group 2 | group 3 | group 4 |
| session 1 | 1,2,4,14,18,20,26,29 | 5,6,10,13,15,25,28 | 3,7,11,19,22,23,24 | 8,9,12,16,17,21,27 |
| session 2 | 4,6,8,11,16,18,24,28 | 2,9,13,15,17,22,26 | 5,7,12,14,21,23,29 | 1,3,10,19,20,25,27 |
| session 3 | 1,6,9,12,14,19,24,28 | 3,4,13,21,22,25,29 | 2,7,10,16,17,23,26 | 5,8,11,15,18,20,27 |
| session 4 | 3,5,9,10,11,14,21,26 | 1,8,15,17,23,24,29 | 2,6,12,18,22,25,27 | 4,7,13,16,19,20,28 |

## Appendix B. Reproduction Package

All claims are reproducible. Each script forces its standard output to UTF-8 and exits 0 when every assertion passes. The scripts are: verify_bound.py (proves ΣM² ≥ 790 and checks that t cancels); graph_view_probe.py (Latin-square sanity, the 30 codewords, the Singleton obstruction, the K₉ decomposition); stageA_align.py, stageA_afternoon.py, stageA_local_search.py (skeleton selection, the afternoon constraint program, its annealing); skeleton_sweep.py, refine_best.py (the 29-skeleton sweep and the deep annealing); lower_bound_probe.py (CP-SAT dual bound, reports 706); b1_yield_audit.py, b2_lemma_yield.py (the two refinements of Section 3.4); stageB_repair.py (the repair algorithm and its 59 scenarios); stageC_general.py (the parameterised bound); make_figures.py (regenerates the figures).

Runtime is dominated by stageA_afternoon.py and lower_bound_probe.py (minutes each) and by skeleton_sweep.py (roughly ten minutes). The environment is Python 3.12 with OR-Tools 9.15 (cp_sat) and Matplotlib.

The classical references are cited for the results they state and were not re-verified against the original sources for this paper.

## Appendix C. A Memo to the Board

To: Board of Directors, An Tostal Corporation

From: Modeling Team

Subject: Seating plan for the seven discussion sessions, and what to do when plans change

This memo summarises the plan in one page; the technical report that precedes it documents how it was produced and how far it can be trusted.

1. Adopt the schedule in Appendix A. It seats all twenty-nine members in all seven sessions. Every member meets three different officers in the morning; every group carries its proportional share of in-house directors; and no pair of members sits together more than three times, with 130 of the 406 pairs meeting exactly twice and 245 meeting once. The schedule is checked pair by pair: all 406 counts are recomputed from the printed tables, not read back from the software.

2. Keep the in-house pattern if the board changes size. In each morning session the nine in-house directors occupy three groups of two and three of one; in each afternoon session they occupy one group of three and three of two. This is the pattern that comes closest to strict proportionality, and we recommend carrying it into future meetings. For a board of thirty, the same rule gives one or two in-house directors per morning group and two or three per afternoon group, and the seating plan must be rebuilt rather than patched.

3. Use the repair routine when someone cancels or arrives. A single cancellation changes the size of exactly one group in each session, so restoring the group sizes costs exactly one reassignment per affected session --- between two and five in our tests, never more than seven. The same routine also restores the proportional balance, which the raw cancellation disturbs in about one case in five. It runs in under a millisecond typically, so the binding constraint is the time it takes to reach the secretary, not the computation.

What we cannot promise. We can prove that no seating plan does better than a certain score, and we can exhibit a plan that comes within 7.1% of it. We have not proved that our plan is the best possible, and we say so plainly: the gap between 790 and 846 is open. If the board wants the strongest available guarantee, the number to quote is 790 --- that is a theorem. The 846 is our best construction.

Sincerely,

Modeling Team

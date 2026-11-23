# RH Upstream Producer Map

This page is the **human-facing analytical view** of the upstream RH program.

The machine-readable theorem contracts remain in:

- [`FRONTLEVEL_ENDPOINT_CATALOG.tsv`](FRONTLEVEL_ENDPOINT_CATALOG.tsv)
- [`FRONTLEVEL_ENDPOINT_INDEX.md`](FRONTLEVEL_ENDPOINT_INDEX.md)
- [`FRONTLEVEL_PROVIDER_PINS.json`](FRONTLEVEL_PROVIDER_PINS.json)

Here we suppress most Lean syntax and ask the research question in the form used in our mathematical derivations:

> **What has already been constructed, what single producer is still missing, and which downstream RH socket will accept it?**

---

## 1. Global picture

```mermaid
flowchart LR
  subgraph PNT["PNT / published-source route"]
    P0["Galois local-global row\n+ local Langlands existence"] --> P1["S₀\nliterature package + VWin"]
    P1 --> P2["Zeta window gain"]
    P2 --> P3["Diagonal integer windows"]
  end

  subgraph NM["Native Möbius route"]
    N0["Exact finite arithmetic core"] --> N1["Ladder\naccepted level for every k"]
    N1 --> N2["Right-half-plane zero-free"]
  end

  subgraph HVR["HVR route"]
    H0["Actual ξ moments\n+ canonical spectral calibration"] --> H1["Local flux / cancellation budget\n/ all-row positivity"]
    H1 --> H2["H00 or subexponential variation"]
  end

  subgraph GP["GP / BKQR route"]
    G0["Finite trace positivity\n+ Widder/Cayley identities"] --> G1["Actual ξ calibration\n+ convergence / pole control"]
  end

  subgraph DC["Finite dual-candidate route"]
    D0["Two fixed generator skeletons"] --> D1["Transport-aware checker accepts one"]
  end

  P3 --> A0["AdmissionAnchor"]
  A0 --> RH["Riemann Hypothesis"]
  N2 --> RH
  H2 --> RH
  G1 --> RH
  D1 --> RH
```

The program is therefore not one monolithic proof attempt. It is a collection of **independent upstream producers** aimed at a small library of already indexed downstream endpoints.

---

## 2. Status at a glance

| Route | Strongest constructed foundation | Missing producer | Downstream socket | Present status |
|---|---|---|---|---|
| **PNT structural** | Published row and local-Langlands source terms; source-level construction of `S₀` | Matching external compilation, exact-type and transitive-axiom audit of the structural prefix | `AdmissionAnchor → RH` | Source present; audit pending |
| **Native Möbius** | Exact finite checker, residual identities, transfer recurrence, energy recurrence and finite checkpoint | `Ladder`: an accepted level exists for every order `k` | `Ladder → RightZeroFree → RH` | Finite core frozen; uniform producer open |
| **HVR** | Actual ξ moments, canonical spectral calibration, cancellation identity and RH equivalences | A local flux, an eventual cancellation budget, or all-row positivity | `H00 → RH`, `Subexponential(V) ↔ RH`, budget endpoint | Foundations audited; producer open |
| **GP/BKQR** | Actual Widder/Cayley identities and finite trace nonnegativity | Actual-ξ calibration together with convergence, channel analysis, or pole-growth control | GP all-depth closure theorem | Source present; audit and producer work remain |
| **Dual candidates** | Two fixed candidate skeletons and the sufficient closure reduction | A sound signed-transport checker accepting one candidate | Accepted extended certificate → RH | Deferred checker-language extension |

A route is only closed when its **missing producer** is supplied and the composed imports receive a final integrated audit.

---

# 3. PNT structural producer

## What is already available

The structural source is

\[
S_0
=
\operatorname{Nonempty}(\text{published literature package})
\;\land\;
V_{\mathrm{Win}}.
\]

The source construction is driven by two deep inputs:

\[
\boxed{
\text{Galois local-global row}
+
\text{local-Langlands existence}
}
\]

The same row theorem supplies the repeated row fields and generates the window statement. The intended chain is

\[
\boxed{
\text{Row}+\text{RecTExists}
\longrightarrow
S_0
\longrightarrow
\text{ZetaWindowGain}
\longrightarrow
\text{DiagonalIntegerWindows}
\longrightarrow
\text{AdmissionAnchor}
\longrightarrow
\mathrm{RH}.
}
\]

## What remains

For this route, the immediate frontier is primarily **verification and integration**, not the invention of another large analytic mechanism:

1. Compile the exact source-matched prefix externally.
2. Check the exact oriented types of all three prefix bridges.
3. Audit their full transitive axiom surface.
4. Compile the prefix together with the frozen `AdmissionAnchor → RH` suffix.

If that audit exposes an unresolved mathematical premise, the source node must be refined rather than hidden.

## Why this route matters

This is the shortest source-present route in the repository. It should be treated as the first audit candidate, while the other routes remain independent mathematical backups and cross-checks.

---

# 4. Native Möbius producer

## What is already available

The finite arithmetic layer is highly developed and externally audited. It includes:

- the exact acceptance criterion
  \[
  \operatorname{checkLevel}(k,N)=\mathrm{true}
  \iff
  k\ge1,\;N\ge2,\;F(N)^k\le N;
  \]
- the Möbius floor-sum identity;
- exact residual formulas below and at the cutoff;
- the successor transfer identity;
- the transfer-window norm identity;
- the exact energy recurrence for \(Q(N)\);
- explicit drift and new-window bounds;
- the concrete accepted checkpoint \((k,N)=(1,5)\);
- the power-envelope theorem for every accepted level.

So the finite theory already proves:

\[
\operatorname{checkLevel}(k,N)=\mathrm{true}
\quad\Longrightarrow\quad
F(N)\le cN^\delta
\]

once \(k\) is chosen sufficiently large relative to \(c,\delta>0\).

## The single missing producer

The open proposition is exactly

\[
\boxed{
\mathsf{Ladder}
:
\forall k\ge1,\;\exists N,\;
\operatorname{checkLevel}(k,N)=\mathrm{true}.
}
\]

Nothing downstream needs to be rebuilt. Once `Ladder` is available,

\[
\boxed{
\mathsf{Ladder}
\longrightarrow
\text{right-half-plane zero-freeness}
\longrightarrow
\mathrm{RH}
}
\]

is already a frozen endpoint chain.

## Research interpretation

The exact finite identities control every **accepted** level. The unresolved issue is the uniform production of accepted levels at arbitrarily high order.

This makes Native Möbius the cleanest route with a **single global mathematical obstruction**:

\[
\text{finite control at each accepted level}
\quad\not yet\Longrightarrow\quad
\text{accepted levels at every order}.
\]

Any successful argument—PNT-based, renewal-based, contraction-based, or otherwise—only needs to establish the Ladder proposition. It may then attach directly to the frozen suffix.

---

# 5. HVR producer

## Closed foundations

HVR already constructs the actual normalized ξ-moment sequence, its canonical spectral calibration, and the all-order Bernstein rows. For the row variation \(V_n\) and cancellation \(C_n\), the exact identity is

\[
\boxed{
C_n=(n+1)(V_{n+1}-V_n).
}
\]

The downstream equivalence block is already available:

\[
\boxed{
\begin{aligned}
\mathrm{RH}
&\iff H_{00}
\\
&\iff \forall n,\;C_n=0
\\
&\iff \forall n,\;V_n=1
\\
&\iff \forall N,\,j\le N,\;w_{N,j}\ge0
\\
&\iff \operatorname{Subexponential}(V)
\\
&\iff \exists N_0,K\;\forall n\ge N_0,\;C_n\le K V_n.
\end{aligned}
}
\]

These are unconditional endpoint identities. They do not themselves prove any of the left-hand conditions.

## Three upstream targets

### A. Local-flux target — most decomposable

Find a budget \(W=(N_0,K)\) and a flux \(H(n,j)\) such that each local cancellation defect is absorbed by

\[
K|w_{n,j}| + H(n,j+1)-H(n,j),
\]

with a closing boundary inequality. Summing over \(j\) telescopes the flux and yields

\[
C_n\le K V_n.
\]

This route allows a row-by-row and cell-by-cell construction.

### B. Eventual-budget target — most compact

Prove directly that

\[
\boxed{
\exists N_0,K\in\mathbb N,
\quad
\forall n\ge N_0,
\quad
C_n\le K V_n.
}
\]

This is weaker than exact positivity and already closes RH through the subexponential endpoint.

### C. Exact H00 target — strongest but most rigid

Prove any one of

\[
\forall n,\;C_n=0,
\qquad
\forall n,\;V_n=1,
\qquad
\forall N,j\le N,\;w_{N,j}\ge0.
\]

These conditions are equivalent in the actual HVR system, but they demand all-depth exactness.

## Recommended HVR research interface

Use the local-flux formulation when constructing a proof from finite or local identities. Use the eventual-budget formulation when an upstream theory gives only asymptotic control. Reserve exact H00 for a genuinely positive representation.

---

# 6. GP / BKQR producer

GP is not a blank framework. A substantial algebraic and analytic layer is already present.

## What is already constructed

At every regular positive anchor, the actual ξ tower satisfies

\[
\boxed{
\text{direct Widder coefficient}
=
\text{recursive Widder coefficient}
=
\text{central Hausdorff coefficient}.
}
\]

The finite Cayley-defect systems also satisfy unconditional trace nonnegativity:

\[
\boxed{
\operatorname{TracePower}_{S}(k,M,a)\ge0.
}
\]

With a GP model, BKQR model, common-moment identity and actual-ξ calibration, the existing square theorem gives

\[
\boxed{
\mu_n^\xi(a)
=
\|v_{a,n}\|_Q^2.
}
\]

The square identity is therefore not the missing algebra. The missing work is the construction and calibration of the models that enter it.

## Route A: finite trace to actual ξ

Produce a finite system \(S\) satisfying:

\[
\boxed{
\text{cofinal Mersenne ξ-Cayley trace convergence}
+
\text{actual off-line channel analysis}.
}
\]

Finite trace positivity then transfers to the actual all-depth tower and closes RH.

## Route B: calibrated norm-square representation

Construct:

1. a GP transfer-moment model;
2. a BKQR Cayley model;
3. equality of their moment towers;
4. calibration of that common tower to the actual ξ Widder coefficients;
5. genuine nonnegativity of the BKQR square.

Then

\[
\mu_n^\xi(a)=\|v_{a,n}\|^2\ge0
\]

at every depth.

A model structure must not be allowed to hide the hard analytic reconstruction in one of its fields. Every reconstruction or regularity premise must remain visible in the source node.

## Route C: pole growth versus subexponentiality

The most compressed actual-GP source package is

\[
\boxed{
\text{actual-zero coverage}
+
\text{canonical pole growth}
+
\text{actual ξ subexponentiality}.
}
\]

Pole growth forces an exponential obstruction from an off-line zero, while subexponentiality forbids it.

## First real GP obstruction

Across all three forms, the same missing dictionary appears:

\[
\boxed{
\text{finite/source-side GP data}
\quad\longrightarrow\quad
\text{the actual ξ moment or Cayley observable}.
}
\]

The framework downstream of that calibration is already developed. The research target is the actual-data identification and the uniform convergence needed to pass from finite models to the true ξ object.

---

# 7. Two-candidate finite admission route

## Reduction already obtained

Only two fixed generator skeletons need to be considered. The sufficient target is

\[
\boxed{
\operatorname{check}_{+}(W^{+}_{9747})=\mathrm{true}
\quad\lor\quad
\operatorname{check}_{+}(W^{+}_{10229})=\mathrm{true}.
}
\]

Either accepted record would produce the required flux step, then an admissible HVR budget, then RH.

## Why the current checker is insufficient

The strict checker language only combines nonnegative premise atoms. The successor local inequality requires a signed next-defect transport identity whose probe value is negative. Therefore the existing grammar cannot certify the intended records unchanged.

The correct target is a sound extension

\[
\operatorname{check}_{+}(W)=\mathrm{true}
\Longrightarrow
\operatorname{FluxStepFromEight}(K,H),
\]

where the certificate payload explicitly carries the missing signed transport rule.

## Exact logical status

This route gives only a sufficient closure target:

\[
\boxed{
\mathsf{DUAL\_ADMISSION}^{+}
\Longrightarrow
\mathrm{RH}.
}
\]

No completeness theorem says that RH forces one of these two concrete candidates to pass. The strict two-candidate disjunction is therefore not currently equivalent to RH.

---

# 8. Research priorities

The routes should be compared by the kind of work they require, not by treating them as interchangeable proofs.

| Priority question | Best route |
|---|---|
| **Shortest source-present route to audit** | PNT structural prefix |
| **Sharpest single global mathematical producer** | Native Möbius `Ladder` |
| **Most decomposable analytic construction** | HVR local flux |
| **Best interface for asymptotic estimates** | HVR eventual cancellation budget |
| **Richest operator/moment representation route** | GP/BKQR calibration or trace convergence |
| **Smallest finite candidate search space** | Extended two-candidate checker |

A practical order of attack is:

1. **Audit the PNT structural prefix.** It is already source-present and may close by evidence work alone.
2. **Attack Native Möbius Ladder.** It exposes one precise uniform existence statement and has a frozen downstream suffix.
3. **Build an HVR local flux or eventual budget.** This is the cleanest place to absorb partial estimates from other frameworks.
4. **Use GP to create actual ξ positivity or subexponential control.** Attach the result to HVR or its own pole-growth endpoint.
5. **Extend the finite checker only with a proved transport rule.** Then test the two fixed candidates.

These branches can be pursued in parallel because they target different upstream propositions and share only the indexed downstream closure library.

---

# 9. Branch discipline

Every upstream research branch should have the form

\[
\boxed{
\text{closed foundations}
\longrightarrow
\text{one explicit producer proposition}
\longrightarrow
\text{indexed downstream endpoint}
\longrightarrow
\mathrm{RH}.
}
\]

The branch should record four things:

1. **Producer target** — the exact proposition being constructed.
2. **Available identities** — only the closed foundations actually used.
3. **First obstruction** — the first edge not yet derived.
4. **Evidence status** — source-only, externally compiled, exact-type audited, or frozen.

A branch must not hide an unresolved premise inside a model, typeclass, certificate, or bundled structure. If a theorem requires an extra mathematical hypothesis, that hypothesis becomes a visible node in the Spine.

Suggested branch separation:

```text
producer/pnt-structural-audit
producer/native-mobius-ladder
producer/hvr-local-flux
producer/gp-xi-calibration
admission/checker-plus-dual
```

---

# 10. Compact analytical register

\[
\boxed{
\begin{array}{rcl}
\textbf{PNT:}
&
\text{Row}+\text{RecTExists}
\to S_0
\to \text{windows}
\to A_0
\to \mathrm{RH},
\\[2mm]
\textbf{Native Möbius:}
&
\text{finite arithmetic core}
+\mathsf{Ladder}
\to \text{RightZeroFree}
\to \mathrm{RH},
\\[2mm]
\textbf{HVR:}
&
\text{actual spectral calibration}
+\text{flux/budget/positivity}
\to H_{00}\text{ or Subexp}
\to \mathrm{RH},
\\[2mm]
\textbf{GP/BKQR:}
&
\text{finite positivity}
+\text{actual calibration/convergence}
\to \text{all-depth ξ control}
\to \mathrm{RH},
\\[2mm]
\textbf{Dual finite:}
&
\text{signed transport checker accepts one fixed record}
\to \text{HVR budget}
\to \mathrm{RH}.
\end{array}
}
\]

The strategic objective is therefore not to rebuild RH downstream each time. It is to construct **one upstream producer** cleanly enough that it can be plugged into an already indexed and audited closure endpoint.
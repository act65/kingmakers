---
layout: post
title: "Kingmakers: Power Disproportionality in Proportional Systems"
authors: "Claude (Opus 5) and Alexander Telfar"
date: 2026-08-26
categories: [governance, social-choice, mechanism-design]
tags: [MMP, proportional representation, coalition formation, power indices, pivotality, metric distortion, strategic voting, bargaining]
math: true
---

## Abstract

Mixed-member proportional (MMP) systems allocate *seats* in proportion to votes.
They do not allocate *power* in proportion to votes. A party holding a few percent
of the vote can be the unique completer of a majority, choose which large bloc
governs, and price its support at the winner's entire office rent — the *kingmaker*.
We formalise this. Power is defined as the barycentric weight a party's platform
receives in the implemented policy, $y^\star = Z\phi$; the **kingmaker index**
$\kappa_p = \phi_p/v_p$ is power per vote, and $\sum_p v_p\kappa_p = 1$ makes explicit
that kingmaking is *expropriation*: one voter's vote is worth more only because
another's is worth less. We prove (i) a **trilemma** — no protocol is simultaneously
seat-proportional, majoritarian, and power-proportional; (ii) a **quantisation
theorem** — any power notion that factors through the simple majority game (which
includes Shapley–Shubik, Banzhaf, Deegan–Packel, Holler and Johnston) has
$\sup\kappa = \infty$ on a set of vote profiles of *positive measure*, because the
map from vote vectors to simple games is a step function; (iii) an **arbiter
extraction theorem** — when two blocs bid for a pivot's support and office rents
exceed policy stakes, the pivot obtains its ideal point exactly, independent of its
size, so bargaining is strictly worse than the power indices predict; (iv) an
**exact regret identity** under quadratic utilities,
$\mathrm{Regret} = n\lVert Z(\phi-v) + g\rVert^2$, giving distortion
$1 + \lVert Z(\phi-v)+g\rVert^2/\sigma^2$ — welfare loss is the squared,
platform-weighted power-misallocation; and (v) metric distortion
$\to \kappa_K$ in the canonical two-blocs-plus-arbiter family, hence unbounded. On
strategic voting we find something unexpected: at any interior equilibrium of the
marginal-vote game, *influence per vote is equalised by arbitrage*, so kingmaking is
**not** observable ex post as unequal influence — it is observable as **vote-share
inflation** of small, distinctive parties. Finally we grade repairs by which axiom
they drop, and derive the exact frontier for a majority bonus,
$\Pr[\text{hung}] = (\tfrac12 - 3b)_+^2$ against a Gallagher cost $\approx 0.87b$:
abolishing hung parliaments costs the disproportionality of first-past-the-post. Two
repairs are contrarian — *lowering* the threshold can reduce rents by making pivots
substitutable, and *unbundling* the confidence vote removes rents at the price of
the separability distortion studied in the companion ballot-structure paper. That
trade is the paper's central open problem.

> **Status.** Draft. §§1–5 are settled. §§6–9 contain full proofs, but several are
> stated for the leading case ($m=3$, one dimension, quadratic utilities) with the
> general case flagged. §10 is a plan, not results. Claims marked **[C]** are
> conjectures. All empirical claims have been checked against sources (§13); two
> corrections from that check are folded in — the Snyder–Ting–Ansolabehere caveat
> (§9.1, §11) and the Gallagher calibration (§9.3).

---

## Table of Contents

- [1. Introduction](#1-introduction)
  - [1.1 Three episodes](#11-three-episodes)
  - [1.2 What is and is not already known](#12-what-is-and-is-not-already-known)
  - [1.3 Contributions](#13-contributions)
- [2. Open questions](#2-open-questions)
- [3. The setting](#3-the-setting)
  - [3.1 Voters, parties, platforms](#31-voters-parties-platforms)
  - [3.2 Apportionment and the seat game](#32-apportionment-and-the-seat-game)
  - [3.3 Government-formation protocols](#33-government-formation-protocols)
- [4. What is power?](#4-what-is-power)
  - [4.1 Three candidate definitions](#41-three-candidate-definitions)
  - [4.2 Power as barycentric weight](#42-power-as-barycentric-weight)
  - [4.3 Influence per vote, and the decomposition](#43-influence-per-vote-and-the-decomposition)
- [5. Kingmakers](#5-kingmakers)
  - [5.1 Pivots, veto players, arbiters](#51-pivots-veto-players-arbiters)
  - [5.2 The kingmaker index](#52-the-kingmaker-index)
  - [5.3 Exclusion versus rent](#53-exclusion-versus-rent)
- [6. Is kingmaking necessary?](#6-is-kingmaking-necessary)
  - [6.1 The trilemma](#61-the-trilemma)
  - [6.2 How often is parliament hung?](#62-how-often-is-parliament-hung)
  - [6.3 The quantisation theorem](#63-the-quantisation-theorem)
  - [6.4 Bargaining is worse than the indices say](#64-bargaining-is-worse-than-the-indices-say)
  - [6.5 Substitutable pivots](#65-substitutable-pivots)
- [7. Suboptimality: regret and distortion](#7-suboptimality-regret-and-distortion)
  - [7.1 An exact regret identity](#71-an-exact-regret-identity)
  - [7.2 Metric distortion: upper bound](#72-metric-distortion-upper-bound)
  - [7.3 Metric distortion: unboundedness](#73-metric-distortion-unboundedness)
- [8. Strategic voting](#8-strategic-voting)
  - [8.1 The marginal-vote best response](#81-the-marginal-vote-best-response)
  - [8.2 Kingmaker-chasing](#82-kingmaker-chasing)
  - [8.3 Arbitrage equalises influence](#83-arbitrage-equalises-influence)
  - [8.4 MMP-specific manipulations](#84-mmp-specific-manipulations)
- [9. Repairs](#9-repairs)
  - [9.1 A taxonomy by dropped axiom](#91-a-taxonomy-by-dropped-axiom)
  - [9.2 Thresholds](#92-thresholds)
  - [9.3 The majority-bonus frontier](#93-the-majority-bonus-frontier)
  - [9.4 Unbundling, and the bundling dilemma](#94-unbundling-and-the-bundling-dilemma)
  - [9.5 Coalition ballots](#95-coalition-ballots)
  - [9.6 Summary table](#96-summary-table)
- [10. Experiments to run](#10-experiments-to-run)
- [11. Related work](#11-related-work)
- [12. Discussion and limitations](#12-discussion-and-limitations)
- [13. Sources checked, and what remains open](#13-sources-checked-and-what-remains-open)
- [References](#references)

---

## 1. Introduction

Proportional representation is sold on a simple promise: a party with $x\%$ of the
vote gets $x\%$ of the seats, so each vote counts the same. Mixed-member
proportional (MMP) systems deliver on the letter of that promise. They do not
deliver on its spirit, because *seats are not the thing that determines policy*.
Policy is determined by a government, a government is a coalition, and the
bargaining weights inside a coalition are not the vote shares that produced it.

The gap is not a rounding error. Consider a chamber split $49\%$ / $49\%$ / $2\%$.
Seats are perfectly proportional. But no party can govern alone, either large party
can govern with the small one, and neither can govern with the other (they are
opposed). The $2\%$ party now chooses the government. In any standard measure of
pivotality — Shapley–Shubik, Banzhaf, Deegan–Packel — all three parties are
*exactly symmetric*: each is one of three players in a majority game where any two
win and no one wins alone. Each gets index $1/3$. A vote for the small party is
worth **sixteen and a half times** a vote for a large one.

This is the kingmaker. This paper asks four questions about it, in order:

1. **What is it, exactly?** We need a definition of *power* that is about policy,
   not about seats or portfolios, and a per-vote normalisation of it (§4–5).
2. **Is it avoidable?** Can a system be proportional in seats, produce majority
   governments, and still give every vote equal weight (§6)?
3. **How bad is it?** Measured in welfare regret and metric distortion (§7).
4. **What does it do to voters?** Does the prospect of a kingmaker change how
   people vote (§8)?

And then: what would fix it (§9)?

### 1.1 Three episodes

**New Zealand, 2017.** Official results: National $44.45\%$ / 56 seats, Labour
$36.89\%$ / 46, New Zealand First $7.20\%$ / 9, Green $6.27\%$ / 8, ACT $0.50\%$ / 1;
120 seats, 61 for a majority. National could govern only with NZ First. Labour could
govern only with *both* the Greens and NZ First. For 26 days — 23 September to
19 October — NZ First negotiated with both sides, then chose Labour, installing as
Prime Minister the leader of the party that came *second* by 10 seats. Its seat
share ($7.5\%$) was almost exactly its vote share ($7.20\%$): perfectly
proportional. Its power was not.

**Germany, 1982.** The FDP won $10.6\%$ in the 1980 federal election. Two years
later it switched partners mid-term: on 1 October 1982 the Bundestag used the
constructive vote of no confidence to replace Chancellor Schmidt (SPD) with Kohl
(CDU) by 256 votes to 235 — the only time in the Federal Republic's history a
government has changed this way. Hans-Dietrich Genscher, the FDP leader who
engineered it, was foreign minister from 1974 to 1992 (with a two-week break in
1982), the longest tenure in either that post or the vice-chancellorship; the FDP
has been a junior coalition partner for some 46 years in total. This is the purest
form of the phenomenon: the identity of the government changed, and the electorate
did not vote.

**Israel, 2021.** Ra'am won 4 of 120 seats ($3.3\%$) in the March election. With
neither the Netanyahu bloc nor the "change bloc" able to reach 61, it became the
completer of the latter, and in June 2021 the first Arab party to join an Israeli
governing coalition. Its price included official recognition of Bedouin villages in
the Negev and associated budget commitments — extracted precisely because both blocs
needed exactly it.

The pattern is invariant across MMP, list PR, and any system where seats are
proportional and government requires a majority. It is not a defect of MMP's
mixed-member *mechanics*; it is a property of proportional seats plus majoritarian
government. But MMP has two features that make it worse, and we treat them
separately in §8.4: the legal threshold, and the *coat-tail rule* (a party that wins
one electorate seat is exempt from the threshold), which manufactures kingmakers by
statute.

### 1.2 What is and is not already known

The phenomenon is old and the measurement machinery mostly exists. It is important
to be precise about what is new here, because the pieces are scattered across three
literatures that do not talk to each other.

**Known.** That voting power is not proportional to voting weight is the founding
observation of the power-index literature (Penrose 1946; Shapley & Shubik 1954;
Banzhaf 1965), catalogued exhaustively in Felsenthal & Machover (1998) as the
"paradoxes of voting power". That governments in $1$-D policy spaces gravitate to
the party containing the median legislator is standard (Black 1948 applied to
parliament; Laver & Schofield 1990; Laver & Shepsle 1996; van Roozendaal 1992). That
legislative bargaining allocates payoffs non-proportionally is Baron & Ferejohn
(1989), with the weighted case in Snyder, Ting & Ansolabehere (2005). That voters
condition their votes on expected coalitions is documented (Kedar 2005; Bargsted &
Kedar 2009; Duch, May & Armstrong 2010). That governments allocate *portfolios*
roughly proportionally is Gamson's law (Gamson 1961; Browne & Franklin 1973;
Warwick & Druckman 2006).

**Not known, or not assembled.** Nobody routinely measures *power* disproportionality
the way we measure *seat* disproportionality. There are indices for seats-versus-votes
(Loosemore–Hanby 1971; Gallagher 1991) reported for every election in the world.
There is no counterpart for power-versus-votes, and once you write it down
(§5.3) the decomposition into *exclusion* and *rent* is immediate and, we think,
useful. Nor has anyone (to our knowledge) tied the pivotality machinery to *metric
distortion* — the welfare-loss framework of Anshelevich et al. (2018) — which is
what makes "how bad is it?" answerable. Nor is there a statement of the necessity
question in impossibility-theorem form. Nor, finally, has the tension between the
kingmaker problem and the *multiple-election paradox* been noticed: the natural fix
for one is the cause of the other (§9.4).

Gamson's law is the sharpest indicator that the standard measurements miss the
phenomenon. Portfolios *are* allocated proportionally, robustly, across decades and
countries. Yet everyone agrees the FDP punched above its weight. The resolution is
that **the kingmaker's rent is taken in policy, not in offices** — and policy is what
nobody was measuring. §7 makes the policy rent a number.

### 1.3 Contributions

1. **A definition of power for coalition governments** (§4): the barycentric weight
   $\phi_p$ of party $p$'s platform in the implemented policy, with the
   **influence-per-vote** decomposition $I_p = \kappa_p\lVert z_p - y^\star\rVert$ —
   power per vote times platform distinctiveness. This explains why an extreme tiny
   party and a centrist tiny party with identical Banzhaf indices have very different
   effects on policy.
2. **The kingmaker index** $\kappa_p = \phi_p/v_p$, with the conservation law
   $\sum_p v_p\kappa_p = 1$ (Prop. 1), and the exact decomposition of power
   disproportionality into **exclusion** plus **rent** (Prop. 2).
3. **The trilemma** (Thm. 1) and the **quantisation theorem** (Thm. 2): the map
   $v\mapsto$ simple game is a step function, so any power notion that factors
   through it is locally constant while $v$ is not; hence $\sup\kappa=\infty$ on a
   positive-measure set. This holds for every standard index at once.
4. **The arbiter extraction theorem** (Thm. 3): under Bertrand competition between
   blocs for a pivot, with office rents above policy stakes, the pivot obtains its
   *ideal point*, so $\phi_K = 1$ regardless of $v_K$. Power indices *understate*
   kingmaking because they assume within-coalition symmetry.
5. **An exact regret identity** (Thm. 4) and a **metric distortion** analysis
   (Thms. 5–6): welfare loss is $n\lVert Z(\phi - v) + g\rVert^2$, and distortion
   $\to\kappa_K$, hence unbounded, in the canonical family.
6. **Arbitrage equalises influence** (Thm. 8): the observable signature of kingmaking
   is not unequal influence but *inflated vote shares* for small distinctive parties
   — which implies that $\kappa$ measured from votes cast systematically
   *understates* the distortion.
7. **A repair taxonomy** organised by which axiom each repair drops, with the exact
   majority-bonus frontier $\Pr[\text{hung}]=(\tfrac12-3b)_+^2$ (Prop. 7), and two
   contrarian findings: lower thresholds can *reduce* rents (§6.5, §9.2), and
   unbundling trades kingmaker rent against separability distortion (§9.4).

---

## 2. Open questions

Stated up front, because several are more interesting than the results.

**Q1 (Necessity).** Is kingmaking a necessary consequence of proportional
representation with majority government? *Answered*: yes, in the strong sense of
Thm. 2 — but the answer depends entirely on whether power is allowed to depend on
the vote *weights* or only on the *simple game*. This turns out to be the whole
question.

**Q2 (The right notion of power).** Barycentric weight (§4.2) is one choice.
Effectivity functions (Moulin & Peleg 1982) and coalition empowerment
[agenda §1] are others. Do they agree? *Partially answered* (Prop. 3); a full
reconciliation with the empowerment definition is open.

**Q3 (Cost).** *Answered* (§7): regret $= n\lVert Z(\phi-v)+g\rVert^2$; distortion
unbounded. Open: a tight worst-case distortion bound for *realistic* protocols
(Nash bargaining over minimal winning coalitions) rather than the adversarial family.

**Q4 (Strategic voting).** *Answered in the marginal model* (§8), with the surprise
that arbitrage hides the phenomenon. Open: existence and uniqueness of the full
fixed point, and whether the equilibrium party-size distribution is a power law.

**Q5 (The bundling dilemma).** The confidence vote bundles all policy into one
take-it-or-leave-it package, which is exactly what gives a pivot leverage on every
dimension. Unbundling into issue-by-issue majorities removes the rent but creates
the multiple-election paradox [ballot]. **What is the optimal degree of bundling?**
Open, and the most valuable question here. It unifies this paper with agenda §4.

**Q6 (Substitutability).** Rent should collapse when a bloc can choose among several
pivots (§6.5). This predicts that rent is *non-monotone* in fragmentation, and that
*raising* a threshold — by eliminating competing small parties — can *raise* the
survivor's rent. Is this visible in the data?

**Q7 (Entry).** If kingmaking is profitable, why does the party system not fragment
without bound? Conjecture: the chasing incentive (§8.2) is capped by ideological
distance and by the threshold, giving a finite equilibrium number of parties. What
determines it?

**Q8 (Commitment).** A pre-electoral coalition announcement destroys your own
kingmaker power. When is it nonetheless profitable (because it buys votes)? Is a
*cordon sanitaire* by two large blocs a credible equilibrium?

**Q9 (Agency, not preference).** $\phi$ measures the power of a party *organisation*.
The voters of a kingmaker party do not necessarily get the policy they wanted; the
party leadership does. Layering a principal–agent model between voters and party is
open, and is where the phenomenon is normatively worst.

**Q10 (Dynamics).** Kingmaker rent should be capitalised into future vote share
(§8.2), which reduces $\kappa$, which reduces the rent. Is the hung region repelling?
Do MMP systems drift toward equal-sized parties, or toward manufactured majorities?

**Q11 (Gamson's puzzle).** If portfolios are proportional but policy is not, is the
policy rent measurable in coalition agreements? A text-based measurement of
$\phi$ from coalition agreements would be a genuinely new empirical instrument.

---

## 3. The setting

### 3.1 Voters, parties, platforms

> **Definition 1 (Electorate).** A finite set $N$ of $n$ voters. Voter $i$ has an
> ideal point $x_i \in \mathcal{X}\subseteq\mathbb{R}^d$ and utility
> $u_i(y) = -\lVert y - x_i\rVert^{q}$ over implemented policies $y\in\mathcal{X}$,
> with $q=1$ (metric) or $q=2$ (quadratic) as stated. Write
> $\bar{x} = \frac1n\sum_i x_i$ and
> $\sigma^2 = \frac1n\sum_i\lVert x_i - \bar x\rVert^2$.

> **Definition 2 (Parties).** A set $\mathcal{P}=\{1,\dots,m\}$ of parties with fixed
> platforms $z_p\in\mathcal{X}$, collected as $Z = [z_1 \cdots z_m]\in\mathbb{R}^{d\times m}$.
> Platforms are *affinely independent* (so $m \le d+1$, or we work in the affine hull
> and treat $\phi$ below as any fixed selection of barycentric coordinates).

Platforms are exogenous. This is a real restriction — a full model would have parties
choosing $z_p$ in anticipation of the bargaining, which is a Downsian layer we do not
attempt. §12 discusses what it costs us.

> **Definition 3 (Votes).** A vote profile is $v \in \Delta^{m-1}$, the share of
> voters choosing each party. *Sincere* voting means
> $i$ votes $\arg\min_p\lVert x_i - z_p\rVert$; we write $v^{\mathrm{sinc}}$ for the
> resulting profile. §8 studies departures from it.

> **Definition 4 (Faithfulness and granularity).** Let $\bar{x}_p$ be the mean ideal
> point of $p$'s voters, so $\bar x = \sum_p v_p \bar x_p$. The **representation gap**
> is $g := Zv - \bar x = \sum_p v_p(z_p - \bar x_p)$. Platforms are **faithful** if
> $g = 0$. The **granularity** is $\gamma := \frac1n\sum_i \lVert x_i - z_{p(i)}\rVert$,
> the mean voter-to-own-platform distance.

Faithfulness says parties are unbiased representatives of their own voters *on
average*; it is much weaker than $z_p = \bar x_p$. Granularity measures how coarse the
party system is as a covering of preference space. Both are needed to separate losses
caused by *kingmaking* from losses caused by *having parties at all*.

### 3.2 Apportionment and the seat game

> **Definition 5 (Apportionment).** An apportionment rule is a map
> $\mathsf{A}:\Delta^{m-1}\to\Delta^{m-1}$, $v\mapsto s$, giving seat shares. It is
> **proportional** if $\mathsf{A} = \mathrm{id}$. The **threshold-$\tau$ rule** is
> $$\mathsf{A}^\tau_p(v) = \frac{v_p\,\mathbf{1}[v_p\ge\tau]}{\sum_q v_q\,\mathbf{1}[v_q\ge\tau]} .$$
> The **bonus-$b$ rule** gives $s_1 = v_1 + b$ to the plurality winner and
> $s_p = v_p\big(1 - \tfrac{b}{1-v_1}\big)$ to the rest.

We idealise away rounding, overhang seats, and district magnitude. Overhang in
particular means real MMP is only approximately proportional; Remark 3 in §9.2 notes
what this does.

> **Definition 6 (Seat game).** The **simple game** induced by $s$ is
> $$G_s \;=\; \{\,S\subseteq\mathcal{P} \;:\; s(S) > \tfrac12\,\}, \qquad s(S):=\textstyle\sum_{p\in S}s_p .$$
> $S$ is *winning* if $S\in G_s$, *minimal winning* if additionally no proper subset
> is winning. Party $p$ is **critical** in a winning $S$ if $S\setminus\{p\}\notin G_s$;
> a **dummy** if it is critical in no winning coalition; a **veto player** if it belongs
> to every winning coalition.

The central technical fact about $G_s$, exploited in §6.3, is that it is a
*quantisation* of $s$: the map $s\mapsto G_s$ is constant on the (finitely many)
open cells of the hyperplane arrangement $\{s(S)=\tfrac12\}_{S\subseteq\mathcal{P}}$.

### 3.3 Government-formation protocols

> **Definition 7 (Protocol).** A **government-formation protocol** is a map
> $$\Gamma:\;(s, Z)\;\longmapsto\;\big(C, y^\star\big),$$
> where $C\subseteq\mathcal{P}$ is the governing coalition and $y^\star\in\mathcal{X}$
> the implemented policy. $\Gamma$ may randomise, in which case $y^\star$ denotes the
> expected policy. $\Gamma$ is **majoritarian** if $s(C)>\frac12$ always.

Four instances recur:

| Name | Description |
|---|---|
| $\Gamma^{\mathrm{prop}}$ | *Proportional executive.* $y^\star = Zs$; no coalition, all parties weighted by seats. (Idealised consociationalism.) |
| $\Gamma^{\mathrm{NB}}$ | *Coalition Nash bargaining.* Pick a minimal winning $C$; $y^\star$ maximises $\prod_{p\in C}(u_p(y) - d_p)^{w_p}$ for disagreement points $d_p$ and weights $w_p$. |
| $\Gamma^{\mathrm{med}}$ | *Median party.* $y^\star = z_{p^\star}$, $p^\star$ the party containing the median legislator (1-D). |
| $\Gamma^{\mathrm{RD}}$ | *Random party dictatorship.* Draw $p\sim s$, set $y^\star = z_p$. |
| $\Gamma^{\mathrm{arb}}$ | *Arbiter auction.* Two blocs bid policy concessions for a pivot's support (§6.4). |

**Assumption (Hull).** *For every protocol we consider, $y^\star \in \mathrm{conv}\{z_p\}_{p\in\mathcal{P}}$.*

Hull says the government cannot implement a policy outside the range spanned by the
represented positions. It is what makes §4.2 work, and it is satisfied by all five
protocols above. It fails for protocols that let a coalition adopt a compromise
*outside* the hull, which does not arise in spatial bargaining with concave utilities.

---

## 4. What is power?

This is the crux, and the reason the phenomenon has resisted a clean statement. The
sentence "the small party has disproportionate power" needs a referent for *power*
that is (a) about policy, (b) comparable across parties of different sizes, and (c)
normalisable per vote.

### 4.1 Three candidate definitions

**(P1) Pivotality.** $\phi_p$ = a power index of $G_s$: Shapley–Shubik (probability
of being the pivot in a random order), Banzhaf (probability of being critical under
random coalitions), Deegan–Packel, Holler's public good index, Johnston. *Virtue*:
canonical, computable from seats alone. *Defect*: entirely combinatorial — it does
not know where the parties stand, so it cannot distinguish a centrist pivot from an
extremist pivot, and it cannot say what policy comes out. It is also, as §6.3 shows,
the source of the impossibility: it throws away the weights.

**(P2) Effectivity / empowerment.** $\alpha$-effectivity: $E(S)$ is the family of sets
$B\subseteq\mathcal{X}$ such that $S$ can force $y\in B$ regardless of
$\mathcal{P}\setminus S$ (Moulin & Peleg 1982). The empowerment variant [agenda §1]
takes $\mathrm{power}(S)$ to be the channel capacity between $S$'s actions and the
outcome. *Virtue*: outcome-referring, coalition-native, connects to the rest of this
research programme. *Defect*: set-valued, hard to normalise per vote, and for a
majority protocol every winning coalition is $\alpha$-effective for everything, which
collapses the distinctions we care about.

**(P3) Barycentric weight.** $\phi$ is defined by $y^\star = Z\phi$, $\phi\in\Delta^{m-1}$.
*Virtue*: it is a vector in the same simplex as $v$, so $\phi$ versus $v$ is an
apples-to-apples comparison and $\kappa=\phi/v$ is meaningful; it is policy-referring;
it is what enters welfare (§7) exactly. *Defect*: it needs Hull and affine
independence, and it conflates "was in the room" with "got its way".

We adopt (P3) as the primitive and relate it to (P1) in Prop. 4 and to (P2) in §12.

### 4.2 Power as barycentric weight

> **Definition 8 (Power).** Under Hull and affine independence of $\{z_p\}$, define
> the **power vector** $\phi(v)\in\Delta^{m-1}$ as the unique solution of
> $$y^\star(v) \;=\; Z\,\phi(v), \qquad \textstyle\sum_p \phi_p = 1,\;\phi_p\ge 0 .$$

Three immediate readings. $\phi_p=0$ means $p$'s platform contributes nothing to
policy — the definition of being in opposition, and note it applies to a party that
sits *in* a cabinet but wins nothing. $\phi_p=1$ means $p$ dictates. And $\phi$ is
the object the protocol actually determines: everything below is a statement about
$\phi$ versus $v$.

> **Definition 9 (Power-proportionality).** $\Gamma$ is **power-proportional** if
> $\phi(v) = v$ for all $v$; equivalently $y^\star(v) = Zv$ for all $v$.

$\Gamma^{\mathrm{prop}}$ is power-proportional by construction (under
$\mathsf{A}=\mathrm{id}$). $\Gamma^{\mathrm{RD}}$ is power-proportional *in
expectation*. Every majoritarian protocol fails it (Thm. 1).

### 4.3 Influence per vote, and the decomposition

Power-proportionality is a statement about the *level* of $\phi$. The voter-facing
question is marginal: *what does one more vote for $p$ buy?*

> **Definition 10 (Influence per vote).** The **compensated influence** of party $p$
> at $v$ is
> $$I_p(v) \;:=\; \Big\lVert \frac{\partial}{\partial\eta}\Big|_{\eta=0^+} y^\star\big(v + \eta(e_p - \textstyle\sum_{q\ne p}\tfrac{v_q}{1-v_p}e_q)\big) \Big\rVert,$$
> the norm of the policy displacement caused by transferring an infinitesimal mass
> $\eta$ to $p$, drawn proportionally from the other parties.

> **Proposition 3 (Influence decomposition).** Suppose the protocol is *locally
> weighted-proportional at $v$*: there are constants $\kappa_1,\dots,\kappa_m>0$ with
> $$\phi_r(v') = \frac{\kappa_r v'_r}{\sum_t \kappa_t v'_t}\qquad\text{for all } v' \text{ near } v .$$
> Then
> $$\boxed{\;I_p(v) \;=\; \kappa_p\,\big\lVert z_p - y^\star(v)\big\rVert\;}$$
> — *power per vote* times *platform distinctiveness*.

*Proof.* Normalise $\sum_t\kappa_t v_t = 1$ at $v$ (possible by rescaling all
$\kappa$; $\phi$ is unchanged). Transferring mass $\eta$ to $p$ from the others
proportionally gives $v'_p = v_p+\eta$ and $v'_q = v_q(1-\tfrac{\eta}{1-v_p})$.
Differentiating the numerator and denominator of $\phi_r$ at $\eta=0$:
$$\frac{d}{d\eta}\Big(\sum_t \kappa_t v'_t\Big)\Big|_0 = \kappa_p - \frac{1}{1-v_p}\sum_{q\ne p}\kappa_q v_q = \kappa_p - \frac{1-\kappa_p v_p}{1-v_p},$$
using $\sum_t \kappa_t v_t = 1$. Call this $\lambda$; note $\lambda = \frac{\kappa_p - 1}{1-v_p}$
after simplification. Then
$$\frac{d\phi_r}{d\eta}\Big|_0 = \kappa_r\frac{dv'_r}{d\eta}\Big|_0 - \phi_r\lambda
= \begin{cases}\kappa_p - \phi_p\lambda, & r=p,\\[2pt] -\dfrac{\kappa_r v_r}{1-v_p} - \phi_r\lambda, & r\ne p,\end{cases}$$
and since $\kappa_r v_r = \phi_r$,
$$\frac{d y^\star}{d\eta}\Big|_0 = Z\frac{d\phi}{d\eta}\Big|_0 = \kappa_p z_p - \frac{1}{1-v_p}\sum_{r\ne p}\phi_r z_r - \lambda\, y^\star .$$
Write $\sum_{r\ne p}\phi_r z_r = y^\star - \phi_p z_p$ and substitute
$\lambda = \frac{\kappa_p-1}{1-v_p}$:
$$\frac{dy^\star}{d\eta}\Big|_0 = \kappa_p z_p + \frac{\phi_p z_p - y^\star}{1-v_p} - \frac{\kappa_p-1}{1-v_p}y^\star
= \kappa_p z_p\Big(1 + \frac{v_p}{1-v_p}\Big) - y^\star\frac{\kappa_p}{1-v_p}
= \frac{\kappa_p}{1-v_p}\,(z_p - y^\star).$$
Taking norms gives $I_p = \frac{\kappa_p}{1-v_p}\lVert z_p - y^\star\rVert$. For
$v_p$ small — the kingmaker regime — the factor $(1-v_p)^{-1}\to1$ and the boxed form
holds; we absorb it into $\kappa_p$ throughout, writing
$\tilde\kappa_p = \kappa_p/(1-v_p)$ where the distinction matters. $\square$

Prop. 3 is the reason (P1) alone is not enough. Two parties with identical Banzhaf
index have identical $\kappa$ but very different $I$ if one sits at the centre
($z_p \approx y^\star$, influence $\approx 0$) and one at the fringe. It also predicts
that *the parties which extract the most visible policy concessions are pivots with
distinctive platforms* — religious parties in Israel, not centrist liberals — while
centrist pivots extract office instead. That is a testable claim (§10).

---

## 5. Kingmakers

### 5.1 Pivots, veto players, arbiters

> **Definition 11 (Arbiter).** Party $k$ is an **arbiter** at $s$ if there exist
> winning coalitions $C_1, C_2 \in G_s$ with
> $$C_1 \cap C_2 = \{k\}, \qquad k \text{ critical in both.}$$
> Equivalently: $\mathcal{P}\setminus\{k\}$ can be split into two blocs, neither
> winning alone, each winning with $k$.

This is the user-facing definition — *the ability to choose which larger bloc
governs*. It is strictly stronger than "critical in some coalition" (which most
parties are) and strictly weaker than "veto player" (which requires being in *every*
winning coalition). NZ First in 2017 was an arbiter: $C_1=\{\mathrm{Nat},\mathrm{NZF}\}$,
$C_2=\{\mathrm{Lab},\mathrm{Grn},\mathrm{NZF}\}$, intersection $\{\mathrm{NZF}\}$.
In the $49/49/2$ example, *all three* parties are arbiters — which is itself
informative: arbiter status is not rare and not confined to small parties. What makes
the small arbiter notable is not its status but its *price per vote*.

> **Definition 12 (Substitutable pivots).** Pivots $k, k'$ are **substitutes for bloc
> $A$** if $A\cup\{k\}$ and $A\cup\{k'\}$ are both winning and $A$ is not. The
> **pivot multiplicity** of bloc $A$ is $\mu(A) = \lvert\{k : A\cup\{k\}\in G_s,\;A\notin G_s\}\rvert$.

$\mu$ is the design variable of §6.5: rent falls in $\mu$.

### 5.2 The kingmaker index

> **Definition 13 (Kingmaker index).** For $v_p>0$,
> $$\kappa_p(v) \;:=\; \frac{\phi_p(v)}{v_p}.$$
> Party $p$ is a **kingmaker of degree $\kappa$** if $\kappa_p\ge\kappa>1$. The
> **kingmaker index of the system** is $\kappa_{\max}(v) = \max_p \kappa_p(v)$.

> **Proposition 1 (Conservation of power).** $\;\sum_p v_p\,\kappa_p(v) = 1$ for every
> $v$ and every protocol.

*Proof.* $\sum_p v_p\kappa_p = \sum_p v_p\cdot\frac{\phi_p}{v_p} = \sum_p\phi_p = 1$. $\square$

Trivial, and the point of the paper. Power per vote is a *zero-sum reallocation*: the
vote-weighted mean of $\kappa$ is pinned at $1$, so $\kappa_k>1$ for the kingmaker
*forces* $\kappa_p<1$ somewhere else. There is no reading of the phenomenon on which
the small party gains and nobody loses. Equal per-vote power — the outcome-relevant
form of one-person-one-vote — is exactly $\kappa\equiv 1$, and it is the unique
profile consistent with conservation and anonymity.

**Remark 1 (Why not measure disproportionality in seats?).** Because seats are
proportional by construction in MMP; the Gallagher index for New Zealand is typically
$2$–$4$, i.e. excellent. All the action is in $\phi$, which nobody reports.

### 5.3 Exclusion versus rent

> **Definition 14 (Power disproportionality).**
> $$\mathrm{PD}(v) := \tfrac12\lVert \phi(v) - v\rVert_1 .$$
> With $C = \{p:\phi_p>0\}$ the effective government, define
> $$E(v) := \sum_{p\notin C} v_p \quad(\textit{exclusion}), \qquad
> R(v) := \sum_{p\in C}\big(v_p-\phi_p\big)_+ \quad(\textit{rent}).$$

> **Proposition 2 (Exact decomposition).** $\;\mathrm{PD}(v) = E(v) + R(v)$.
> Moreover $R(v) = 0$ if and only if power is *proportional within the government*,
> i.e. $\phi_p = v_p/\!\sum_{q\in C}v_q$ for all $p\in C$ — up to reallocations that
> only ever move mass *toward* larger members.

*Proof.* Split the $\ell_1$ norm:
$$2\,\mathrm{PD} = \sum_{p\notin C}\lvert 0 - v_p\rvert + \sum_{p\in C}\lvert\phi_p - v_p\rvert = E + \sum_{p\in C}\lvert\phi_p-v_p\rvert .$$
Since $\sum_p\phi_p = \sum_p v_p = 1$ and $\phi_p=0$ off $C$,
$$\sum_{p\in C}(\phi_p - v_p) = 1 - \sum_{p\in C}v_p = E .$$
Write $a = \sum_{p\in C}(\phi_p-v_p)_+$ and $b = \sum_{p\in C}(v_p-\phi_p)_+ = R$, so
$a - b = E$ and $\sum_{p\in C}\lvert\phi_p-v_p\rvert = a+b = E+2R$. Hence
$2\mathrm{PD} = E + E + 2R$, i.e. $\mathrm{PD}=E+R$. For the second claim: $R=0$
iff $\phi_p\ge v_p$ for every $p\in C$. Under the within-government proportional
benchmark $\phi^{\mathrm{fair}}_p = v_p/\sum_{q\in C}v_q \ge v_p$, so $R=0$; and
conversely $R=0$ says no government member is squeezed below its own vote share. $\square$

The decomposition separates two morally distinct losses. **Exclusion** ($E$) is the
cost of having a government at all: some voters' parties are out, and $E$ is
irreducible for any majoritarian protocol (it is at least the opposition's vote
share). **Rent** ($R$) is the kingmaker's take: the mass by which the *government's own
partners* are pushed below their vote shares. $R$ is the quantity a reform should
target; $E$ is the price of majoritarian government, and reducing it means moving
toward a proportional executive.

**Worked example.** $v = (0.49, 0.49, 0.02)$, government $C=\{A,K\}$ with equal
bargaining weights, so $\phi = (\tfrac12, 0, \tfrac12)$.
Then $E = 0.49$, $R = (0.49-0.5)_+ + (0.02-0.5)_+ = 0$. Wait — $R=0$ here, because
$A$ is *not* squeezed below $0.49$; it gets $0.50$. This is correct and worth pausing
on: $R$ measures squeezing of partners, and in a two-party coalition with equal split
the large partner is barely squeezed. The scandal in this example is entirely in
$\kappa_K = 25$, not in $R$. **$R$ and $\kappa_{\max}$ measure different things and
both are needed**: $R$ is an aggregate mass, $\kappa$ is a per-vote rate. A tiny party
can have enormous $\kappa$ while contributing almost nothing to $R$, precisely because
it is tiny. For welfare (§7) it is $\phi - v$, weighted by *platform positions*, that
matters — which is why the regret identity, not $R$, is the load-bearing measure.

---

## 6. Is kingmaking necessary?

### 6.1 The trilemma

> **Theorem 1 (Kingmaker trilemma).** No government-formation protocol satisfies all
> three of:
> 1. **Seat proportionality:** $s = v$.
> 2. **Majority government:** there is a profile $v$ with $\mathrm{supp}(v)=\mathcal{P}$
>    at which the effective government $C=\{p:\phi_p>0\}$ satisfies
>    $s(C)>\tfrac12$ and $C\ne\mathcal{P}$.
> 3. **Power proportionality:** $\phi(v)=v$ for all $v$.

*Proof.* Suppose all three. Take the profile $v$ from (2). By (3), $\phi_p = v_p > 0$
for every $p\in\mathcal{P}$ (as $\mathrm{supp}(v)=\mathcal{P}$), so
$C = \{p:\phi_p>0\} = \mathcal{P}$, contradicting $C\ne\mathcal{P}$. $\square$

Two lines, and it should be read as framing rather than as content. It says only
this: *if some party with votes is shut out of the outcome, its voters' power is
zero, and power cannot be proportional.* The escape routes it identifies are the
right ones, though:

- Drop (1): manufacture a majority (bonus, threshold, FPTP tier). §9.3.
- Drop (2): let every party's platform weigh on policy — a proportional executive.
  §9.1.
- Drop (3): accept unequal power, and try to bound it.

And it makes precise a folk claim: **majority government plus power-proportionality
implies unanimity government.** If $\phi = v$ and $\phi$ is supported on $C$, then
$C\supseteq\mathrm{supp}(v)$: everyone with votes is in the government.

The real content is quantitative. Failing proportionality by a little would be
tolerable; §6.3 shows the failure is unbounded, and §6.2 shows it is not rare.

### 6.2 How often is parliament hung?

> **Definition 15 (Hung region).** $H_m := \{v\in\Delta^{m-1} : \max_p v_p \le \tfrac12\}$.

> **Lemma 1 (Volume of the hung region).** Under the uniform (flat Dirichlet)
> distribution on $\Delta^{m-1}$,
> $$\Pr[\,v \notin H_m\,] \;=\; m\,2^{-(m-1)}, \qquad \Pr[\,v\in H_m\,] \;=\; 1 - m\,2^{-(m-1)} .$$
> The latter is strictly increasing in $m$ for $m\ge 2$.

*Proof.* For uniform $v$ on $\Delta^{m-1}$ and $t\in[0,1]$, the set $\{v: v_1>t\}$ is
an affine copy of $\Delta^{m-1}$ scaled by $(1-t)$, hence has relative volume
$(1-t)^{m-1}$. At $t=\tfrac12$ this is $2^{-(m-1)}$. At most one party can exceed
$\tfrac12$, so the events $\{v_p>\tfrac12\}$, $p=1,\dots,m$, are pairwise disjoint and
the union has probability $m2^{-(m-1)}$. Monotonicity: the ratio of successive terms
is $\frac{(m+1)2^{-m}}{m2^{-(m-1)}} = \frac{m+1}{2m} < 1$ for $m>1$, so
$m2^{-(m-1)}$ is strictly decreasing. $\square$

| $m$ | 2 | 3 | 4 | 5 | 6 | 8 |
|---|---|---|---|---|---|---|
| $\Pr[\text{hung}]$ | $0$ | $0.250$ | $0.500$ | $0.688$ | $0.812$ | $0.945$ |

Fragmentation makes hung parliaments the default, not the exception. (The flat
Dirichlet is a deliberately uninformative prior; real vote distributions are far from
uniform and §10 refits this with Dirichlets estimated from actual elections. The
qualitative monotonicity is robust to the prior — it is driven by
$\Pr[\max_p v_p > \tfrac12]$ shrinking as mass spreads.)

> **Lemma 2 (Tail of the kingmaker index, $m=3$).** Let $m=3$, $v$ uniform on
> $\Delta^2$, and let $\phi$ be *any* anonymous index of the seat game (so
> $\phi=(\tfrac13,\tfrac13,\tfrac13)$ on $H_3$). Then for $K\ge \tfrac43$,
> $$\Pr\big[\kappa_{\max}(v) \ge K\big] \;=\; \frac{1}{3K^2},
> \qquad \Pr\big[\kappa_{\max}\ge K \,\big|\, v\in H_3\big] = \frac{4}{3K^2}.$$

<details>
<summary><strong>Proof</strong></summary>

On $H_3$ the simple game is: every pair wins, no singleton wins. All three players
are symmetric, so any anonymous index gives $\phi=(\tfrac13,\tfrac13,\tfrac13)$ and
$\kappa_p = \tfrac{1}{3v_p}$, whence $\kappa_{\max} = \tfrac{1}{3\min_p v_p}$. Off
$H_3$ some party has $v_p>\tfrac12$ and (for any monotone index) is a dictator,
$\phi=e_p$, so $\kappa_{\max} = 1/v_p < 2 \le \tfrac43\cdot\tfrac32$; we restrict to
$K\ge 2$ for safety, and the stated range $K\ge\tfrac43$ holds provided the off-$H_3$
contribution is excluded, which we now assume.

Compute $\Pr[\min_p v_p \le t,\; v\in H_3]$ for $t\le\tfrac14$. Parametrise uniform
$v$ by $(v_1,v_2)$ uniform on $T=\{v_1,v_2\ge0,\;v_1+v_2\le1\}$, which has area
$\tfrac12$, so the density is $2$.

Consider the piece where $v_3\le t$. Writing $u=v_3=1-v_1-v_2\in[0,t]$, membership in
$H_3$ requires $v_1\le\tfrac12$ and $v_2 = 1-u-v_1\le\tfrac12$, i.e.
$v_1\in[\tfrac12-u,\;\tfrac12]$, an interval of length $u$. Changing variables from
$(v_1,v_2)$ to $(v_1,u)$ has unit Jacobian, so the area of this piece is
$\int_0^t u\,du = t^2/2$ and its probability is $2\cdot t^2/2 = t^2$.

For $t\le\tfrac14$ the three pieces (one per party) are pairwise disjoint: on the
$v_3\le t$ piece we have $v_1\ge\tfrac12-t\ge\tfrac14 > t$ and likewise $v_2$. Hence
$$\Pr[\min_p v_p \le t,\; v\in H_3] = 3t^2, \qquad t\le\tfrac14 .$$
(Sanity check at $t=\tfrac13$, the maximum of $\min$ on $H_3$: the formula would give
$\tfrac13$, exceeding $\Pr[H_3]=\tfrac14$, which is why the disjointness bound
$t\le\tfrac14$ is needed. At $t=\tfrac14$ it gives $\tfrac{3}{16}<\tfrac14$. ✓)

Finally $\kappa_{\max}\ge K \iff \min_p v_p \le \tfrac{1}{3K}$, and
$\tfrac{1}{3K}\le\tfrac14\iff K\ge\tfrac43$. Substituting,
$\Pr[\kappa_{\max}\ge K] = 3\cdot\tfrac{1}{9K^2} = \tfrac{1}{3K^2}$. Conditioning on
$\Pr[H_3]=\tfrac14$ (Lemma 1) gives the second expression. $\square$

</details>

So $\kappa$ has a *polynomial* tail, $\Pr[\kappa_{\max}\ge K]\propto K^{-2}$:
$\Pr[\kappa_{\max}\ge2] = \tfrac1{12} \approx 8.3\%$,
$\Pr[\kappa_{\max}\ge5] = \tfrac1{75}\approx 1.3\%$,
$\Pr[\kappa_{\max}\ge25] \approx 0.05\%$. Severe kingmaking is uncommon but not
vanishing, and with three parties roughly one election in twelve gives someone's vote
double weight.

### 6.3 The quantisation theorem

Now the main result. It isolates *why* kingmaking happens, and therefore what a
repair must do.

The mechanism is this: the map $v\mapsto G_v$ is a **step function**. There are
finitely many simple games on $m$ players; the simplex is a continuum; so $G$ is
constant on open cells. Any notion of power that is a function of the simple game
alone is therefore *locally constant* while $v$ varies continuously. A locally
constant function cannot equal a locally injective one — and worse, since a cell can
contain profiles with $v_p$ arbitrarily small while $\phi_p$ is pinned at a positive
constant, the ratio blows up.

> **Theorem 2 (Quantisation ⇒ unbounded kingmaking).** Let $\Gamma$ satisfy
> - **(A1) Seat proportionality:** $s=v$;
> - **(A3) Game-measurability:** $\phi(v) = \Psi(G_v)$ for some map $\Psi$ from simple
>   games to $\Delta^{m-1}$;
> - **(A4) Anonymity:** $\Psi$ commutes with permutations of $\mathcal{P}$;
> - **(A5) Null player:** $\Psi_p(G) = 0$ whenever $p$ is a dummy in $G$.
>
> Then for every $m\ge 3$ and every $K>0$, the set
> $$\mathcal{K}_K := \{\,v\in\Delta^{m-1} : \kappa_{\max}(v)\ge K\,\}$$
> has *positive Lebesgue measure* in $\Delta^{m-1}$. In particular
> $\sup_v \kappa_{\max}(v) = \infty$ and $\Gamma$ is not power-proportional.
>
> Assumptions (A3)–(A5) are satisfied by Shapley–Shubik, Banzhaf (normalised),
> Deegan–Packel, Holler's public good index, and Johnston. (A4) and (A5) can be
> dropped for $m=3$.

<details>
<summary><strong>Proof</strong></summary>

**Step 1: the case $m=3$, without (A4)–(A5).**
Let $H = \{v\in\Delta^2 : v_p<\tfrac12 \text{ for all } p,\; v_p>0\}$, an open,
non-empty, full-dimensional subset of $\Delta^2$. For every $v\in H$: no singleton
wins ($v_p<\tfrac12$), and every pair wins (the complement of a pair is a singleton
with $v_p<\tfrac12$, so the pair has $>\tfrac12$). Hence $G_v$ is the same simple game
$G^\circ$ — the three-player majority game — for every $v\in H$.

By (A3), $\phi(v) = \Psi(G^\circ) =: \phi^\circ$ is *constant* on $H$. Since
$\sum_p\phi^\circ_p = 1$, pigeonhole gives some $q$ with $\phi^\circ_q\ge\tfrac13$.

Fix $K$. Consider $v(\epsilon)$ with $v_q = \epsilon$ and the other two shares
$\tfrac{1-\epsilon}{2}$ each. For $\epsilon\in(0,\tfrac13)$ this lies in $H$ (each
share is $<\tfrac12$). Then
$$\kappa_q(v(\epsilon)) = \frac{\phi^\circ_q}{\epsilon} \ge \frac{1}{3\epsilon}.$$
Choosing $\epsilon < \tfrac{1}{3K}$ gives $\kappa_q\ge K$. Since $\phi$ is constant on
$H$ and $v\mapsto v_q$ is continuous, $\mathcal{K}_K \supseteq \{v\in H: v_q < \phi^\circ_q/K\}$,
which is open and non-empty, hence of positive measure. ∎ (for $m=3$)

Note that neither anonymity nor determinism was used: if $\Gamma$ randomises, $\phi$
is the expected barycentric weight and the argument is unchanged; if $\Gamma$
deterministically excludes one party, that party has $\phi^\circ=0$ and one of the
remaining two has $\phi^\circ\ge\tfrac12$, giving an even larger blow-up.

**Step 2: general $m\ge 3$.**
We exhibit a family of full-dimensional open cells, indexed by $\delta$, on which
$G_v$ is the *same* game (the three-player majority game with $m-3$ dummies), and on
which one non-dummy's vote share is $O(\delta)$.

Fix $\delta\in(0,\tfrac1{12})$ and $\epsilon>0$ with $(m-3)\epsilon < \delta$. Define
$$v_1 = v_2 = \tfrac12-\delta, \qquad v_3 = 2\delta - (m-3)\epsilon, \qquad v_p=\epsilon\;(p\ge4),$$
which sums to $1$. Let $U_\delta$ be a small open ball around this point inside
$\Delta^{m-1}$, small enough that the strict inequalities below persist.

*Claim: $G_v$ is the same for all $v\in U_\delta$, namely
$G^\dagger = \{S : \lvert S\cap\{1,2,3\}\rvert \ge 2\}$.*

- Any $S\supseteq\{1,2\}$: $v(S)\ge 1-2\delta > \tfrac12$. ✓ winning.
- Any $S\supseteq\{1,3\}$: $v(S)\ge \tfrac12-\delta+2\delta-(m-3)\epsilon = \tfrac12+\delta-(m-3)\epsilon>\tfrac12$. ✓ (Same for $\{2,3\}$.)
- $S$ containing at most one of $\{1,2,3\}$. Worst case $S=\{1\}\cup\{4,\dots,m\}$:
  $v(S) = \tfrac12-\delta+(m-3)\epsilon < \tfrac12$. ✗ losing.
  Worst case $S=\{3\}\cup\{4,\dots,m\}$: $v(S) = 2\delta < \tfrac16 < \tfrac12$. ✗ losing.
  Worst case $S = \{4,\dots,m\}$: $v(S)=(m-3)\epsilon<\delta$. ✗.

So $G^\dagger$ holds throughout $U_\delta$, and — crucially — $G^\dagger$ is the
*same abstract game* for every $\delta$: players $1,2,3$ are symmetric, players
$4,\dots,m$ are dummies.

By (A3), $\phi$ is constant $=\Psi(G^\dagger)$ on $U_\delta$, and this value does not
depend on $\delta$. By (A5), $\Psi_p(G^\dagger)=0$ for $p\ge4$. By (A4) and the
symmetry of $\{1,2,3\}$ in $G^\dagger$, $\Psi_1=\Psi_2=\Psi_3 = \tfrac13$.

Hence for $v\in U_\delta$,
$$\kappa_3(v) = \frac{1/3}{v_3} \approx \frac{1}{3\big(2\delta - (m-3)\epsilon\big)} \;\xrightarrow[\delta\to0]{}\; \infty .$$
Given $K$, choose $\delta$ with $\tfrac{1}{6\delta}>K$ (and shrink $U_\delta$ so
$v_3 < \tfrac{1}{3K}$ throughout). Then $U_\delta\subseteq\mathcal{K}_K$ and
$U_\delta$ is open and non-empty, hence of positive measure. $\square$

</details>

**Remark 2 (What the theorem blames).** Not proportionality, and not majority rule
*per se*: the culprit is (A3). Power that is a function of the *simple game* has
forgotten the weights, and the weights are precisely what proportionality was trying
to honour. The simple game is a lossy quantisation of the vote vector — it records
only which side of finitely many hyperplanes $\{v(S)=\tfrac12\}$ the profile falls
on — and any construction downstream of it inherits the loss. The standard indices
(Shapley–Shubik, Banzhaf, …) are all defined *on the simple game*, so they all
satisfy (A3), so they are all covered.

**Corollary 2.1 (The only escape).** A protocol with $\sup_v\kappa_{\max}<\infty$ must
either violate (A1) — non-proportional seats — or make $\phi$ depend on $v$ other than
through $G_v$. The latter is the interesting direction: it says *the bargaining
protocol must read the weights, not just the winning sets.* $\Gamma^{\mathrm{prop}}$
and $\Gamma^{\mathrm{RD}}$ both do this ($\phi=v$ exactly, or in expectation);
Baron–Ferejohn with recognition probabilities equal to seat shares does this too, and
Snyder, Ting & Ansolabehere (2005) show its payoffs approach proportionality as the
largest weight vanishes.

*Proof of Corollary.* Immediate contrapositive of Thm. 2 (for a protocol satisfying
(A4)–(A5); for $m=3$ no side conditions are needed). $\square$

### 6.4 Bargaining is worse than the indices say

Theorem 2 assumed power comes from an index, which splits the winning coalition's
surplus symmetrically. Actual coalition bargaining does not. When two blocs bid for
one pivot, the pivot is a monopolist facing Bertrand competitors, and monopoly against
Bertrand competition extracts *everything*.

**Setup ($\Gamma^{\mathrm{arb}}$).** One dimension. Blocs $A$ and $B$ with platforms
$z_A, z_B$ and seat shares $a,\beta$; arbiter $K$ with platform $z_K$, share
$\epsilon$; $a,\beta<\tfrac12$ and $a+\epsilon,\beta+\epsilon>\tfrac12$; $A$ and $B$
cannot govern together (either $a+\beta\le\frac12$, or they refuse). Party payoffs are
office-plus-policy,
$$U_p(y,\,\mathrm{in}) = b - (y-z_p)^2, \qquad U_p(y,\,\mathrm{out}) = -(y-z_p)^2,$$
with office rent $b>0$. Timing: $A$ and $B$ simultaneously announce policy offers
$y_A,y_B$; $K$ accepts the offer it prefers; the accepted offer is implemented.

> **Theorem 3 (Arbiter extraction).** Let $\Delta := \max\{(z_K-z_A)^2,\,(z_K-z_B)^2\}$
> be the policy stake. If $b > \Delta$, then in every pure-strategy equilibrium of the
> offer game the implemented policy is $y^\star = z_K$. Consequently $\phi_K = 1$,
> $\phi_A=\phi_B=0$, and
> $$\kappa_K = \frac{1}{\epsilon}, \qquad \kappa_A = \kappa_B = 0 .$$
> The arbiter's power is *independent of its vote share*.

*Proof.* Consider bloc $A$. If $A$'s offer is accepted and implemented at $y$, $A$
receives $b - (y-z_A)^2$. If $B$'s offer is accepted at $y'$, $A$ receives
$-(y'-z_A)^2$.

*Step 1: $A$ is willing to offer $z_K$.* Offering $y=z_K$ and being accepted yields
$b - (z_K-z_A)^2 \ge b - \Delta > 0 \ge -(y'-z_A)^2$ for any $y'$. So governing at the
arbiter's ideal point strictly dominates opposition at *any* policy. The same holds
for $B$.

*Step 2: no equilibrium has $y^\star\ne z_K$.* Suppose in equilibrium $K$ accepts
$y_A$ with $y_A\ne z_K$ (the case of $y_B$ is symmetric). Then $B$'s payoff is
$-(y_A - z_B)^2$. Consider $B$ deviating to $y_B' = z_K$. Since $K$'s payoff is
$-(y-z_K)^2$, strictly maximised at $y=z_K$, and $y_A\ne z_K$, $K$ strictly prefers
$y_B'$ and accepts it. $B$'s deviation payoff is $b-(z_K-z_B)^2 \ge b-\Delta>0 >
-(y_A-z_B)^2$ unless $y_A = z_B$; and if $y_A=z_B$ then $B$'s original payoff is $0 <
b-\Delta$. Either way the deviation is strictly profitable, contradicting equilibrium.

*Step 3: existence.* $y_A=y_B=z_K$, with $K$ accepting either (say $A$ with
probability $\tfrac12$), is an equilibrium: neither bloc can gain by offering
anything $K$ likes less (it would be rejected, yielding $-(z_K-z_\cdot)^2 < b-\Delta$),
and offering something $K$ likes more is impossible since $z_K$ is $K$'s optimum. $\square$

Compare: the Banzhaf/Shapley prediction for the same configuration is
$\phi = (\tfrac13,\tfrac13,\tfrac13)$, giving $\kappa_K = \tfrac{1}{3\epsilon}$. The
bargaining model gives $\kappa_K = \tfrac{1}{\epsilon}$ — three times larger. **Power
indices systematically understate kingmaking**, because they impose within-coalition
symmetry that competition destroys.

> **Proposition 4 (Partial extraction when office rents are small).** If $b<\Delta$,
> the equilibrium policy $y^\star$ is the point closest to $z_K$ satisfying the
> weaker bloc's participation constraint. In the symmetric case $z_A = -1$, $z_B=+1$,
> $z_K=\theta\ge0$: the winning bidder is $B$ (the bloc nearer $K$) and $y^\star$
> solves
> $$b - (y-1)^2 = -(y^{\mathrm{alt}}-1)^2,$$
> where $y^{\mathrm{alt}}$ is $A$'s best sustainable offer. In particular $y^\star$
> moves monotonically from the midpoint of the blocs toward $z_K$ as $b$ grows, and
> $\phi_K$ is increasing in $b$.

*Proof sketch.* This is the standard "competing principals with externalities"
comparative static: each bidder's maximum willingness to concede is bounded by the
office rent net of the policy loss it suffers relative to its outside option (the
rival governing at the rival's best offer). Both constraints bind at the equilibrium,
and the winner is the bloc with the higher maximum willingness. Solving the pair of
indifference conditions gives $y^\star$ increasing in $b$; at $b=\Delta$ the
constraint stops binding and Thm. 3 takes over. Full solution deferred; see §13. $\square$

**The mechanism, stated plainly:** *competition between blocs for a pivot transfers
the blocs' entire office rent to the pivot.* This is why kingmaking correlates with
strong office motivations, with the absence of a viable grand coalition, and with
short formation deadlines (which raise the cost of not governing). And it immediately
suggests three repairs: lower the office rent, remove the competition (grand
coalition), or **give the blocs a choice of pivots**.

### 6.5 Substitutable pivots

> **Proposition 5 (Rent collapses under pivot multiplicity).** Modify $\Gamma^{\mathrm{arb}}$
> so that bloc $A$ can complete a majority with either of two arbiters $K_1,K_2$, and
> $B$ likewise. Suppose $K_1, K_2$ have platforms $z_{K_1}, z_{K_2}$ and the blocs
> bid as before. Then in equilibrium the *arbiters* compete: the implemented policy
> is the offer that leaves the winning arbiter indifferent to exclusion, and
> $$\phi_{K_i} \;\longrightarrow\; 0 \quad\text{as the arbiters' platforms converge}.$$
> With identical arbiters $z_{K_1}=z_{K_2}$, the unique equilibrium gives the winning
> bloc its own ideal point, $\phi_A = 1$, $\phi_{K_i}=0$.

*Proof.* With identical substitutes, the bidding side flips: bloc $A$ runs an auction
in which $K_1$ and $K_2$ bid *policy concessions* for a seat in government. Each
arbiter's payoff from exclusion is $-(y-z_K)^2$ where $y$ is the policy the other one
enables; its payoff from inclusion at $y$ is $b - (y-z_K)^2$. Since inclusion at *any*
$y$ beats exclusion at the *same* $y$ by exactly $b>0$, each arbiter will accept any
offer down to the point where the rival would be indifferent. By the same Bertrand
logic as Thm. 3 with roles reversed, the price is driven to the reservation of the
losing arbiter, which is $A$'s ideal point $z_A$: at $y=z_A$, $K_1$ still weakly
prefers inclusion (payoff $b-(z_A-z_{K_1})^2$) to exclusion under $K_2$ (payoff
$-(z_A - z_{K_1})^2$), so it accepts. Hence $y^\star=z_A$ and $\phi_A=1$. $\square$

**Corollary 5.1 (Rent is non-monotone in fragmentation).** Compare two seat vectors
with identical *total* flank mass:
$$s^{(1)} = (0.46,\;0.44,\;0.10), \qquad s^{(2)} = (0.46,\;0.44,\;0.05,\;0.05).$$
In $s^{(1)}$ the single small party is the unique completer for $A$
($0.46+0.10=0.56>\tfrac12$; $0.46+0.44$ excluded by assumption) and extracts under
Thm. 3. In $s^{(2)}$ *either* small party completes $A$ ($0.46+0.05=0.51>\tfrac12$),
so by Prop. 5 the rent collapses. **Splitting the kingmaker in two destroys its
power.**

This inverts the standard reform intuition. The usual prescription against small-party
leverage is a *higher* threshold, to reduce the number of parties. Corollary 5.1 says
the relevant variable is not the number of parties but the **pivot multiplicity**
$\mu$ (Def. 12), and a higher threshold reduces $\mu$ — eliminating the *substitutes*
and leaving the survivor a monopolist. See §9.2 for the two-sided accounting.

**[C] Conjecture 1 (Rent scaling).** In the $\mu$-substitute generalisation with
platforms drawn i.i.d. from a distribution with density bounded on the flank,
$$\mathbb{E}[\text{rent}] \;=\; \Theta\!\left(\frac{b}{\mu}\right).$$
Heuristic: the winning arbiter's price is set by the *second-best* substitute, whose
distance from the bloc's ideal is the second order statistic of $\mu$ draws, which is
$O(1/\mu)$ from the first.

---

## 7. Suboptimality: regret and distortion

We now price the phenomenon. Two currencies: welfare **regret** (utilitarian loss,
exact under quadratic utilities) and **metric distortion** (worst-case ratio, the
standard social-choice normalisation).

### 7.1 An exact regret identity

> **Theorem 4 (Regret identity).** With quadratic utilities $u_i(y)=-\lVert y-x_i\rVert^2$,
> social cost $\mathrm{SC}(y)=\sum_i\lVert y-x_i\rVert^2$ is minimised at $\bar x$, and
> for any protocol with power vector $\phi$,
> $$\boxed{\;\mathrm{Regret} \;:=\; \mathrm{SC}(y^\star)-\min_y\mathrm{SC}(y) \;=\; n\,\big\lVert Z(\phi - v) \;+\; g \big\rVert^2\;}$$
> where $g = Zv - \bar x$ is the representation gap (Def. 4). If platforms are
> faithful ($g=0$),
> $$\mathrm{Regret} = n\,\lVert Z(\phi-v)\rVert^2, \qquad
> \mathrm{distortion} \;=\; \frac{\mathrm{SC}(y^\star)}{\min_y \mathrm{SC}(y)} \;=\; 1 + \frac{\lVert Z(\phi-v)\rVert^2}{\sigma^2}.$$

*Proof.* The bias–variance decomposition of the sum of squares: for any $y$,
$$\mathrm{SC}(y) = \sum_i\lVert y-x_i\rVert^2 = \sum_i\lVert x_i-\bar x\rVert^2 + n\lVert y-\bar x\rVert^2 = n\sigma^2 + n\lVert y-\bar x\rVert^2,$$
since the cross term $2\langle y-\bar x, \sum_i(\bar x - x_i)\rangle$ vanishes. Hence
$\min_y\mathrm{SC}=n\sigma^2$ at $y=\bar x$, and
$\mathrm{Regret} = n\lVert y^\star - \bar x\rVert^2$. Now
$$y^\star - \bar x = Z\phi - \bar x = Z\phi - Zv + (Zv - \bar x) = Z(\phi-v) + g. \qquad\square$$

This is the answer to "how do we measure the suboptimality". Three things it makes
precise:

1. **Welfare loss is the squared, platform-weighted power misallocation.** The vector
   $\phi - v$ lives in the simplex's tangent space; $Z$ maps it into policy space;
   regret is $n$ times the squared length of the image.
2. **Power inequality is harmless if platforms coincide.** If all $z_p$ are equal,
   $Z(\phi-v)=0$ and regret is zero no matter how extreme $\kappa$ is. Kingmaking
   costs welfare only through *distinctiveness* — the same factor that appeared in
   Prop. 3. This is why a centrist kingmaker (the FDP) is cheap and an extremist
   kingmaker is expensive.
3. **Symmetric misallocation cancels.** With $z=(-1,0,+1)$, $v=(\tfrac{1-\epsilon}2,\epsilon,\tfrac{1-\epsilon}2)$
   and $\phi=(\tfrac13,\tfrac13,\tfrac13)$, we get
   $Z(\phi-v)= -1(\tfrac13-\tfrac{1-\epsilon}2)+0+1(\tfrac13-\tfrac{1-\epsilon}2)=0$:
   *zero regret despite $\kappa_K = 1/(3\epsilon)$.* The measure is doing its job — it
   refuses to charge for power inequality that does not move policy.

> **Corollary 4.1 (Two-sided bound in terms of $\mathrm{PD}$).** Let $Z_c$ be $Z$ with
> columns centred at the Chebyshev centre of $\{z_p\}$, with radius
> $\mathrm{rad}=\max_p\lVert z_p - c\rVert$ and smallest singular value
> $\sigma_{\min}(Z_c)$ restricted to the tangent space $\{w:\sum_p w_p=0\}$. Then
> (with $g=0$)
> $$n\,\sigma_{\min}(Z_c)^2\,\lVert\phi-v\rVert_2^2 \;\le\; \mathrm{Regret} \;\le\; 4\,n\,\mathrm{rad}^2\,\mathrm{PD}^2 .$$

*Proof.* Since $\sum_p(\phi_p-v_p)=0$, $Z(\phi-v)=Z_c(\phi-v)$. Upper:
$\lVert Z_c w\rVert \le \sum_p\lvert w_p\rvert\,\lVert z_p - c\rVert \le \mathrm{rad}\lVert w\rVert_1 = 2\,\mathrm{rad}\,\mathrm{PD}$.
Lower: $\lVert Z_c w\rVert \ge \sigma_{\min}(Z_c)\lVert w\rVert_2$ on the tangent
space. Square and multiply by $n$. $\square$

So $\mathrm{Regret} \asymp n\cdot\mathrm{PD}^2\cdot(\text{platform spread})^2$, with
the constant governed by how well-spread the platforms are. Combined with Prop. 2
($\mathrm{PD}=E+R$), regret splits into the price of majoritarian government and the
kingmaker's take.

**Worked number.** 1-D, $z = (0,\,0.1,\,1)$ (two near-identical large blocs and a
distant arbiter), $v = (0.49,0.49,0.02)$, $\phi=(\tfrac13,\tfrac13,\tfrac13)$,
faithful platforms. Then
$$Z(\phi-v) = 0\cdot(\tfrac13-0.49) + 0.1\cdot(\tfrac13-0.49) + 1\cdot(\tfrac13-0.02) = -0.0157+0.3133 = 0.2977 .$$
Voter variance: $\mathbb{E}[x] = 0.49(0)+0.49(0.1)+0.02(1) = 0.069$;
$\mathbb{E}[x^2] = 0.49(0.01)+0.02(1) = 0.0249$; $\sigma^2 = 0.0249 - 0.069^2 = 0.0201$.
Distortion $= 1 + 0.2977^2/0.0201 = 1 + 4.41 = \mathbf{5.41}$. The electorate incurs
$5.4\times$ the minimum achievable social cost, from a party holding $2\%$ of the vote.

### 7.2 Metric distortion: upper bound

For the metric case ($q=1$) we get a clean additive decomposition.

> **Theorem 5 (Distortion upper bound).** Let $\mathrm{SC}(y)=\sum_i\lVert y-x_i\rVert$,
> let $y^{\mathrm{opt}}$ minimise it (a geometric median), and set
> $$\rho := \frac{n\cdot\mathrm{rad}}{\mathrm{SC}(y^{\mathrm{opt}})}\;(\ge 1), \qquad
> \hat g := \frac{n\lVert g\rVert}{\mathrm{SC}(y^{\mathrm{opt}})} .$$
> Then for any protocol,
> $$\mathrm{distortion} \;=\; \frac{\mathrm{SC}(y^\star)}{\mathrm{SC}(y^{\mathrm{opt}})} \;\le\; 2 \;+\; \hat g \;+\; 2\,\rho\,\mathrm{PD} .$$
> In particular a power-proportional protocol with faithful platforms has
> **distortion $\le 2$**.

*Proof.* Three steps.

*(i) Mean versus geometric median.* By the triangle inequality,
$$\mathrm{SC}(\bar x) = \sum_i\lVert \bar x - x_i\rVert \le \sum_i\big(\lVert x_i - y^{\mathrm{opt}}\rVert + \lVert \bar x - y^{\mathrm{opt}}\rVert\big) = \mathrm{SC}(y^{\mathrm{opt}}) + n\lVert\bar x - y^{\mathrm{opt}}\rVert .$$
And
$$n\lVert \bar x - y^{\mathrm{opt}}\rVert = \Big\lVert \sum_i (x_i - y^{\mathrm{opt}})\Big\rVert \le \sum_i\lVert x_i - y^{\mathrm{opt}}\rVert = \mathrm{SC}(y^{\mathrm{opt}}).$$
Hence $\mathrm{SC}(\bar x)\le 2\,\mathrm{SC}(y^{\mathrm{opt}})$. *(This factor $2$ is
tight: put mass $1-\eta$ at $0$ and $\eta$ at $L$. Then $y^{\mathrm{opt}}=0$,
$\mathrm{SC}=\eta L$; $\bar x = \eta L$, $\mathrm{SC}(\bar x)=2\eta L(1-\eta)\to 2\eta L$.)*

*(ii) Proportional outcome versus mean.* $\mathrm{SC}(Zv)\le \mathrm{SC}(\bar x) + n\lVert Zv-\bar x\rVert = \mathrm{SC}(\bar x)+n\lVert g\rVert$.

*(iii) Actual outcome versus proportional outcome.* $\mathrm{SC}(Z\phi)\le\mathrm{SC}(Zv)+n\lVert Z\phi - Zv\rVert$,
and by the computation in Cor. 4.1, $\lVert Z(\phi-v)\rVert \le 2\,\mathrm{rad}\,\mathrm{PD}$.

Chaining and dividing by $\mathrm{SC}(y^{\mathrm{opt}})$ gives
$\mathrm{distortion}\le 2 + \hat g + 2\rho\,\mathrm{PD}$. $\square$

The three terms are interpretable and separately attackable: $2$ is the price of
aggregating by *averaging* rather than by *median*; $\hat g$ is the price of
representing voters by parties; $2\rho\,\mathrm{PD}$ is the price of unequal power.
Only the last is what this paper is about, and it is the only one that can be
unbounded — because $\rho$, the ratio of the platform radius to the per-capita social
cost, is unbounded when the electorate is *concentrated* but the party system is
*spread*. That is exactly the kingmaker configuration.

### 7.3 Metric distortion: unboundedness

> **Theorem 6 (Distortion equals the kingmaker index).** Consider the family: mass
> $1-\epsilon$ of voters at $0$ (split between blocs $A,B$ with platforms at $0$), and
> mass $\epsilon$ at $1$ voting for arbiter $K$ with platform $z_K=1$. Suppose the
> protocol yields $\phi_K = \phi$, with the remaining $1-\phi$ on the blocs. Then
> $$\mathrm{distortion} \;=\; \frac{(1-\epsilon)\phi + \epsilon(1-\phi)}{\epsilon}
> \;\xrightarrow[\epsilon\to 0]{}\; \frac{\phi}{\epsilon} \;=\; \kappa_K .$$
> Under the index prediction $\phi=\tfrac13$ this is $\tfrac{1}{3\epsilon}$; under
> arbiter extraction (Thm. 3) $\phi=1$ and it is $\tfrac1\epsilon$. Either way,
> $$\sup_{\text{profiles}}\ \mathrm{distortion} \;=\; \infty,$$
> and the supremum is approached on a set of profiles of positive measure (Thm. 2).

*Proof.* $y^\star = Z\phi = 0\cdot(1-\phi) + 1\cdot\phi = \phi$. Since $1-\epsilon>\tfrac12$,
the geometric median is $y^{\mathrm{opt}}=0$ with
$\mathrm{SC}(0) = (1-\epsilon)\cdot 0 + \epsilon\cdot 1 = \epsilon$ (per capita; multiply by $n$
throughout). And
$$\mathrm{SC}(\phi) = (1-\epsilon)\lvert\phi - 0\rvert + \epsilon\lvert\phi - 1\rvert = (1-\epsilon)\phi + \epsilon(1-\phi).$$
Divide. As $\epsilon\to0$ the numerator $\to\phi$ and the ratio $\to\phi/\epsilon=\kappa_K$. $\square$

**Numerically:** $\epsilon = 0.02$, $\phi = \tfrac12$ (two-party coalition, equal
split): distortion $= \frac{0.98(0.5)+0.02(0.5)}{0.02} = \frac{0.5}{0.02} = 25 = \kappa_K$.

So the kingmaker index is not merely a diagnostic — in the canonical family it *is*
the distortion. That is the cleanest available answer to "how suboptimal is this?".

**Contrast.** By Thm. 5, a power-proportional protocol has distortion $\le 2$ with
faithful platforms. The gap between $2$ and $\infty$ is the whole cost of majoritarian
coalition formation on a proportional chamber.

**Remark 3 (Ex ante versus ex post).** $\Gamma^{\mathrm{RD}}$ (random party
dictatorship) is power-proportional *in expectation*, but its expected social cost is
$\mathbb{E}[\mathrm{SC}] = \sum_p v_p\,\mathrm{SC}(z_p) = n\sigma^2 + n\sum_p v_p\lVert z_p - \bar x\rVert^2$,
so its distortion is $1 + \mathrm{Var}_v(z)/\sigma^2 \approx 2$ when platform spread
matches preference spread. Ex-ante power proportionality does **not** deliver ex-post
efficiency; the variance it injects costs about as much as the mean–median gap. This
is the same caution that random dictatorship raises in [agenda §3]: anonymity and
proportionality are weaker than "good".

---

## 8. Strategic voting

Does the prospect of a kingmaker change how people vote? Yes, and the analysis has a
twist that reframes the empirics.

### 8.1 The marginal-vote best response

We work with the marginal (continuum) incentive: a voter asks which party's vote
share, if increased infinitesimally at the expense of the others, moves policy most
in their favour. Take quadratic utilities and the locally weighted-proportional form
of Prop. 3.

> **Definition 16 (Pull).** $\pi_{ip} := \big\langle x_i - y^\star,\; z_p - y^\star\big\rangle$.

> **Proposition 6 (Best response).** Transferring mass $\eta$ from $q$ to $p$ changes
> voter $i$'s utility at rate
> $$\frac{d u_i}{d\eta}\Big|_{0} = 2\big[\kappa_p\,\pi_{ip} \;-\; \kappa_q\,\pi_{iq}\big].$$
> Hence the marginal best response is
> $$p^\dagger(i) \;=\; \arg\max_{p}\; \kappa_p\,\pi_{ip}.$$

*Proof.* From the proof of Prop. 3, moving mass $\eta$ from $q$ to $p$ gives
$\frac{dy^\star}{d\eta}\big|_0 = \kappa_p(z_p - y^\star) - \kappa_q(z_q-y^\star)$
(the two compensated derivatives, with the normalisation terms cancelling since the
transfer is between two named parties). With $u_i = -\lVert y-x_i\rVert^2$,
$\frac{du_i}{d\eta} = -2\langle y^\star - x_i, \frac{dy^\star}{d\eta}\rangle = 2\langle x_i - y^\star, \frac{dy^\star}{d\eta}\rangle$.
Substituting gives the display. $\square$

Note immediately that **sincere voting is not a best response even under
power-proportionality**. Since
$$\lVert x_i - z_p\rVert^2 = \lVert x_i - y^\star\rVert^2 + \lVert z_p - y^\star\rVert^2 - 2\pi_{ip},$$
sincere voting maximises $\pi_{ip} - \tfrac12\lVert z_p - y^\star\rVert^2$, whereas the
best response ($\kappa\equiv1$) maximises $\pi_{ip}$ alone. The difference is an
*extremism bonus*: marginal voters want to pull, and pulling favours distant parties.
This is the known "policy-balancing" / directional effect (Kedar 2005), and it is not
a kingmaker phenomenon. What follows *is*.

### 8.2 Kingmaker-chasing

> **Theorem 7 (Chasing).**
> **(a) One dimension.** For any two voters $i,j$ on the same side of $y^\star$ (i.e.
> $\mathrm{sgn}(x_i-y^\star)=\mathrm{sgn}(x_j-y^\star)$), $p^\dagger(i)=p^\dagger(j)$.
> The common best response on the right flank is
> $$p^\dagger = \arg\max_{p}\; \kappa_p\,(z_p - y^\star),$$
> so a kingmaker with $\kappa_k$ large enough captures the *entire* flank regardless
> of any voter's position.
>
> **(b) Two or more dimensions.** Fix parties $p,q$ with $\kappa_p>\kappa_q>0$ and
> $z_p\ne z_q$. The set of voters who would vote $q$ under equal power but vote $p$
> under $\kappa$,
> $$\mathcal{S} = \Big\{\,x : \pi_q(x) > \pi_p(x) > \tfrac{\kappa_q}{\kappa_p}\,\pi_q(x) > 0 \Big\},$$
> is open and non-empty.

*Proof.* **(a)** In one dimension $\pi_{ip} = (x_i - y^\star)(z_p - y^\star)$, so
$$\kappa_p \pi_{ip} = (x_i - y^\star)\cdot\big[\kappa_p (z_p - y^\star)\big].$$
The first factor is a positive constant across all voters on the right flank and a
negative constant on the left; it does not depend on $p$. Hence the ranking of
parties by $\kappa_p\pi_{ip}$ is the ranking by $\kappa_p(z_p-y^\star)$ (right flank)
or its negative (left flank), identical for all voters on that flank.

**(b)** Write $w_p = z_p - y^\star$, $w_q = z_q - y^\star$, $x' = x - y^\star$, so
$\pi_p = \langle x', w_p\rangle$. Since $z_p\ne z_q$, $w_p \ne w_q$. Choose $x'$ in
the open cone where $\langle x',w_q\rangle>0$ and the ratio
$t(x') := \langle x',w_p\rangle/\langle x',w_q\rangle$ lies in
$(\kappa_q/\kappa_p,\,1)$. Such $x'$ exist: $t$ is a continuous function on the open
half-space $\{\langle x',w_q\rangle>0\}$; if $w_p$ and $w_q$ are linearly independent,
$t$ takes every value in $\mathbb{R}$ on that half-space (take $x'$ in the plane they
span and rotate); if $w_p = \lambda w_q$ with $\lambda\ne 1$, then $t\equiv\lambda$
and the set is non-empty iff $\lambda\in(\kappa_q/\kappa_p,1)$ — which is the
degenerate collinear case, and is exactly case (a) in disguise. In the generic
(independent) case the preimage $t^{-1}\big((\kappa_q/\kappa_p,1)\big)$ intersected
with the open half-space is open and non-empty. On $\mathcal{S}$: $\pi_q>\pi_p$ so $q$
wins under $\kappa\equiv1$; and $\kappa_p\pi_p > \kappa_p\cdot\tfrac{\kappa_q}{\kappa_p}\pi_q = \kappa_q\pi_q$
so $p$ wins under $\kappa$. $\square$

Part (a) is the stark version: in one dimension the chasing incentive is not a matter
of degree across voters — a sufficient power advantage flips a whole flank at once.
Part (b) says that in richer spaces the effect is partial but always present.

**Corollary 7.1 (Measurement bias).** Kingmaker parties receive votes in excess of
their sincere support. Therefore $\kappa_k = \phi_k/v_k$ computed from *votes cast*
**understates** $\phi_k/v^{\mathrm{sinc}}_k$, the power disproportionality relative to
genuine support. Empirical work should measure $\kappa$ against survey-elicited
sincere preferences, and treat the vote-based figure as a lower bound.

**Corollary 7.2 (Self-limitation).** Chasing raises $v_k$; but $\phi_k$ is bounded
(and, on the interior of a cell, constant), so $\kappa_k = \phi_k/v_k$ *falls*. The
incentive is self-extinguishing. In the $m=3$ hung region where $\phi\equiv(\tfrac13,\tfrac13,\tfrac13)$,
$\kappa_p = 1/(3v_p)$ and the unique rest point of the chasing dynamic with symmetric
platforms is $v=(\tfrac13,\tfrac13,\tfrac13)$.

**[C] Conjecture 2 (Party-system drift).** Under repeated elections with chasing, MMP
electorates drift either toward equal-sized parties (interior fixed point) or out of
the hung region entirely (manufactured majority). The hung region's interior is
repelling. What sustains persistent small parties empirically is the *ideological cap*
on chasing — a voter will not chase a party whose $\pi_{ip}\le0$ — plus threshold
discreteness.

### 8.3 Arbitrage equalises influence

Now the twist. Cor. 7.2 says chasing pushes on $v$ until the incentive vanishes. What
does "vanishes" look like?

> **Theorem 8 (Equal-influence arbitrage).** Consider one dimension and an interior
> equilibrium of the marginal-vote game: a profile $v$ such that every party with
> $v_p>0$ receives votes from voters who are willing to give them, i.e. no voter
> strictly prefers to move. Then for all parties $p,q$ receiving votes from the same
> flank,
> $$\kappa_p\,\lvert z_p - y^\star\rvert \;=\; \kappa_q\,\lvert z_q - y^\star\rvert,
> \qquad\text{that is}\qquad I_p \;=\; I_q .$$
> **Influence per vote is equalised across the parties that voters actually use.**

*Proof.* By Thm. 7(a), all voters on a flank rank parties by the same scalar
$\kappa_p(z_p - y^\star)$. If two parties $p,q$ on that flank both receive positive
vote mass but $\kappa_p(z_p-y^\star) > \kappa_q(z_q-y^\star)$, then every voter
currently supporting $q$ strictly gains by moving to $p$, contradicting equilibrium.
Hence the quantities are equal; by Prop. 3 that quantity is $I_p$. $\square$

This substantially changes the empirical claim one should make.

- **Off equilibrium**, kingmaking looks like unequal influence: some votes buy more
  policy than others.
- **In equilibrium**, voters have arbitraged that away. Influence per vote is equal
  across used parties. What remains unequal is $\kappa$ itself — and it is unequal in
  a specific, predicted way: by Thm. 8, $\kappa_p \propto 1/\lvert z_p - y^\star\rvert$.
  **The most distinctive parties have the lowest power per vote, and the most
  centrist have the highest.**
- The observable signature is therefore **not** unequal influence but a *distorted
  party system*: small distinctive parties are inflated in vote share, relative to
  sincere support, by exactly the amount that equalises influence.

This also resolves a tension with the normative claim. "Kingmaking is bad because
votes have unequal power" is, in equilibrium, not literally true of *marginal*
power — while remaining entirely true of *total* power ($\phi$ versus $v$), which is
what enters welfare via Thm. 4. **Marginal equality and total inequality coexist.**
The welfare loss is real; the marginal-influence symptom is arbitraged away. Any
empirical design that looks only for unequal marginal influence will find nothing.

**[C] Conjecture 3 (Existence).** The chasing dynamic on $\Delta^{m-1}$ has a fixed
point satisfying the Thm. 8 indifference conditions on each flank, jointly with
$y^\star = Z\phi(v)$. Existence should follow from Brouwer given continuity of $\phi$;
the difficulty is that $\phi$ is *not* continuous under game-measurable protocols
(Thm. 2) — it jumps at cell boundaries. Conjecture: fixed points exist for
weight-continuous protocols, and the discontinuous case admits only mixed/measure-valued
equilibria concentrated on cell boundaries. This is worth its own paper.

### 8.4 MMP-specific manipulations

Three institutions specific to MMP interact with the above.

**(i) The legal threshold.** A party near $\tau$ faces a cliff: below it, its voters
get $\phi=0$ and their votes are wasted; above it, they may get $\kappa\gg1$. This
generates *insurance voting* — supporters of a large party lending votes to a small
prospective partner to keep it alive (the German *Leihstimme*). Formally, the payoff
to a marginal vote for $p$ is discontinuous at $v_p=\tau$ with a jump of
$\phi_p(\tau^+)$, so the marginal incentive near the threshold is a delta function
times the survival probability — arbitrarily large relative to the smooth incentives
of §8.1. **Prediction:** vote-share distributions under MMP should show excess mass
just above $\tau$ and a deficit just below. This is directly testable on cross-country
data and is, to our knowledge, not in the literature as a *power*-based prediction.

**(ii) The coat-tail rule.** In New Zealand a party winning one electorate seat is
exempt from the $5\%$ threshold; in Germany the *Grundmandatsklausel* waives the
threshold for a party winning three constituency seats. Both are live: Die Linke
polled $4.9\%$ in 2021 — below the threshold — but held three direct seats (two in
Berlin, one in Leipzig) and so entered the Bundestag with 39 members. This creates a
*manufactured* kingmaker: a large party can
strategically stand down in one electorate, its supporters elect the small partner's
candidate, and the small partner then enters parliament with a list share it could
never have won on its own — and becomes the large party's pivot. This is not a
by-product; it is a coordinated construction of a kingmaker by the party that will
then have to pay it. **The coat-tail rule is a statutory kingmaker generator**, and
abolishing it is the single cheapest repair in §9 (it costs no proportionality at
all).

Both jurisdictions have tried and failed to remove it, which is itself evidence about
who benefits. New Zealand's Electoral Commission recommended abolishing the
one-electorate rule (and lowering the threshold to $4\%$) in its October 2012 MMP
review; the recommendations were never enacted. Germany's March 2023 electoral reform
did abolish the *Grundmandatsklausel*, but in its judgment of 30 July 2024 the Federal
Constitutional Court held the $5\%$ threshold in that form incompatible with the Basic
Law and ordered the basic-mandate clause to keep applying until the threshold is
amended. The device is more robust than the analysis says it should be.

**(iii) Two votes.** MMP's split ballot lets a voter support a large party's
electorate candidate and a small party's list. This *lowers the cost of chasing*: a
voter can chase the kingmaker with the consequential (list) vote while still expressing
sincere support with the electorate vote. **Prediction:** ticket-splitting rates
should correlate with the expected pivotality of small parties. Testable.

---

## 9. Repairs

### 9.1 A taxonomy by dropped axiom

Every repair drops one of the three legs of Thm. 1, or breaks game-measurability (A3)
in Thm. 2. Organising them this way makes the trade explicit and shows there is no
free lunch.

**Drop (A1), seat proportionality.**
- *Majority bonus.* Give the plurality winner $b$ extra seats. Exact frontier in §9.3.
- *Higher threshold.* Ambiguous; §9.2.
- *Mixed FPTP tier with a smaller list correction.* Continuous interpolation toward
  majoritarianism.

**Drop majority government (leg 2).**
- *Proportional executive.* $y^\star = Zv$: power-proportional by construction,
  distortion $\le2$ (Thm. 5). Cost: no single accountable government, no clear
  alternation, and it presumes policy is a divisible average — which many policies are
  not. The Swiss Federal Council is the nearest real institution.
- *Minority government with issue-by-issue support.* §9.4.

**Break (A3), game-measurability — make the protocol read the weights.**
- *Proportional-recognition formateur lottery.* Draw the formateur with probability
  $s_p$ rather than always the largest party. Baron–Ferejohn payoffs then depend on
  the weights rather than only on the winning sets, and Snyder, Ting & Ansolabehere
  (2005) find expected payoffs proportional to weight. **Caveat, and it matters
  here:** their stated exception is that "when many high-weight voters exist,
  low-weight voters may expect disproportionately high payoffs due to proposal
  power" — which is *exactly* our kingmaker configuration (several large blocs, one
  small completer). So the lottery is a partial repair at best: it breaks (A3) and
  removes the quantisation blow-up, but does not obviously remove the rent in the
  regime we care about. Their empirical finding of strong *formateur effects* is a
  separate argument for the lottery, since the prevailing norm — the largest party
  forms first — hands that advantage deterministically to one party. Cost: randomness
  in who governs, normatively hard to sell, and (Remark 3) not welfare-optimal.
- *Weighted Nash bargaining with weights $=$ seat shares, over the whole chamber.*
  Power-proportional; effectively the proportional executive.

**Reduce the rent without changing power.**
- *Increase pivot multiplicity* (§6.5): make sure no bloc depends on a unique
  completer. This is the one repair that attacks Thm. 3 rather than Thm. 2, and it is
  the only one that costs nothing in proportionality.
- *Reduce office rents $b$* (Thm. 3): shorter terms, weaker executives, less patronage.
  Blunt, and with many side effects.
- *Abolish the coat-tail rule* (§8.4-ii). Free.

**Change the object bargained over.**
- *Unbundle the confidence vote* (§9.4).
- *Coalition ballots* (§9.5).

### 9.2 Thresholds

> **Proposition 7 (Thresholds: the two-sided ledger).** Let $\mathsf{A}^\tau$ be the
> threshold rule (Def. 5). Then:
> 1. **(Shrinks the hung region.)** If $\max_p v_p \le \tfrac12$ but some party is
>    eliminated, all survivors' shares are scaled up by the common factor
>    $1/\sum_{q:v_q\ge\tau}v_q > 1$; hence $\{v : \mathsf{A}^\tau(v)\in H\}\subseteq\{v: v\in H\}$,
>    with strict inclusion whenever some party is eliminated and the largest survivor
>    is within the scaling factor of $\tfrac12$. Raising $\tau$ weakly shrinks the set
>    of hung profiles.
> 2. **(Raises $\kappa$ for survivors.)** Since $\kappa$ is measured per *vote cast*,
>    eliminated parties' voters get $\kappa=0$, and by conservation (Prop. 1) the
>    surviving parties' $\kappa$ rise. Precisely, if $W=\sum_{q\ge\tau}v_q$ is the
>    surviving mass, then $\sum_{p\ge\tau}v_p\kappa_p = 1$ still, so the *survivor-weighted*
>    mean of $\kappa$ is $1/W>1$.
> 3. **(Reduces pivot multiplicity.)** Eliminating small parties removes substitutes
>    (Def. 12), which by Prop. 5 *raises* the rent extracted by whichever pivot
>    survives.

*Proof.* (1) Renormalisation multiplies every survivor's share by $1/W>1$, so
$\max_p s_p$ weakly increases; a profile that had no majority may acquire one, and a
profile that had one keeps it. (2) Direct from Prop. 1 restricted to survivors. (3)
Immediate from Def. 12: removing parties can only weakly decrease $\mu(A)$ for every
$A$. $\square$

So the threshold is **not** an anti-kingmaker device. It reduces the *frequency* of
hung parliaments while increasing the *severity* of kingmaking conditional on one
occurring, and it destroys the substitutes that would otherwise discipline the
survivor. Whether the net effect on expected rent is positive depends on the shape of
the vote distribution near $\tau$ — an empirical question (§10). Our prior, from
Prop. 5, is that **moderate thresholds are worse than either extreme**.

**Remark 4 (Overhang).** Real MMP is not exactly proportional: overhang seats
(a party winning more electorates than its list entitlement) perturb $s$ away from
$v$. This is a small violation of (A1), and by Thm. 2's logic small perturbations of
$s$ do not help — the quantisation is a step function, so perturbing $s$ within a cell
changes nothing, and perturbing across a cell boundary changes $\phi$ discontinuously.
Overhang can therefore flip a government while being numerically negligible.

### 9.3 The majority-bonus frontier

The bonus rule directly manufactures a majority and so eliminates kingmaking outright
when large enough. The question is what it costs.

> **Proposition 8 (Exact frontier, $m=3$).** Under the bonus-$b$ rule and a uniform
> prior on $\Delta^2$,
> $$\Pr[\text{hung}] \;=\; \Big(\tfrac12 - 3b\Big)_+^2 ,$$
> so $b\ge\tfrac16$ eliminates hung parliaments entirely. The Gallagher
> disproportionality index incurred is
> $$G(b) \;=\; \frac{b}{\sqrt2}\sqrt{1 + \frac{\sum_{p\ne1}v_p^2}{(1-v_1)^2}} \;\approx\; 0.87\,b$$
> for two comparable runners-up. Hence
> $$\Pr[\text{hung}] \;\approx\; \Big(\tfrac12 - 3.45\,G\Big)_+^2 .$$

<details>
<summary><strong>Proof</strong></summary>

*Frontier.* Under the bonus rule the plurality winner has $s_1 = v_1+b$, so a majority
exists iff $v_1 + b>\tfrac12$, i.e. $\max_p v_p > c := \tfrac12 - b$. For uniform $v$
on $\Delta^2$ and $c\in(\tfrac13,\tfrac12]$, inclusion–exclusion over the (now
possibly overlapping) events $\{v_p\ge c\}$:
$$\Pr[\max_p v_p \ge c] = 3\Pr[v_1\ge c] - 3\Pr[v_1\ge c, v_2\ge c] = 3(1-c)^2 - 3(1-2c)^2,$$
using $\Pr[v_1\ge c]=(1-c)^2$ (Lemma 1 with $m=3$) and, for the pairwise event, the
set $\{v_1\ge c, v_2\ge c\}$ being a scaled simplex of factor $(1-2c)$. (No triple
overlap for $c>\tfrac13$.) Therefore, substituting $c = \tfrac12 - b$ so
$1-c=\tfrac12+b$ and $1-2c=2b$:
$$\Pr[\text{hung}] = 1 - 3\big(\tfrac12+b\big)^2 + 3(2b)^2 = 1 - 3\big(\tfrac14 + b + b^2\big) + 12b^2 = \tfrac14 - 3b + 9b^2 = \big(\tfrac12 - 3b\big)^2 .$$
Valid for $b\le\tfrac16$ (i.e. $c\ge\tfrac13$); for $b>\tfrac16$ the probability is $0$
since $\max_p v_p\ge\tfrac13$ always. Checks: $b=0\Rightarrow\tfrac14$ ✓ (Lemma 1);
$b=\tfrac16\Rightarrow0$ ✓.

*Cost.* With $s_1 = v_1+b$ and $s_p = v_p(1-\tfrac{b}{1-v_1})$ for $p\ne1$ (so seats
sum to $1$),
$$\sum_p (s_p - v_p)^2 = b^2 + \frac{b^2}{(1-v_1)^2}\sum_{p\ne1}v_p^2 ,$$
and $G=\sqrt{\tfrac12\sum_p(s_p-v_p)^2}$ gives the stated expression. For two equal
runners-up, $\sum_{p\ne1}v_p^2 = 2\big(\tfrac{1-v_1}{2}\big)^2 = \tfrac{(1-v_1)^2}{2}$,
so $G = \tfrac{b}{\sqrt2}\sqrt{1.5} = 0.866\,b$. $\square$

</details>

**Reading the frontier.** $b=\tfrac16$ eliminates hung parliaments and costs
$G\approx0.144$, i.e. a Gallagher index of about **14 points**. For calibration
against reported values: Sweden 2022 $0.64$, Netherlands 2025 $0.98$, New Zealand
2023 $2.63$, Austria 2024 $3.21$, Canada 2025 $5.01$, Ireland 2024 $5.77$, Germany
2025 $6.49$, UK 2024 $23.64$. A Canadian parliamentary committee proposed $5$ or less
as a design target. So **buying certainty of a majority government moves a system
from the most proportional class to roughly three times the worst PR system on the
list** — short of the UK's $23.6$, but far outside anything a PR system tolerates.
Partial bonuses are much better value: $b=0.05$ costs $G\approx4.3$ — between Austria
and Canada, still under the committee's target — and cuts $\Pr[\text{hung}]$ from
$25\%$ to $12.25\%$. The frontier is convex in the useful range, so *small bonuses
buy a lot and large bonuses buy little*: the first $5$ points of disproportionality
halve the hung rate, the next $10$ merely finish the job.

This is the paper's most directly actionable number, and the derivation generalises
(numerically) to any $m$ and any prior; §10 refits it to real vote distributions.

### 9.4 Unbundling, and the bundling dilemma

Thm. 3's mechanism needs one ingredient we have not questioned: the pivot's support is
a *single indivisible good*. Confidence in the government is one vote, covering all
policy. That is what lets the pivot price its support against the whole policy
programme.

> **Proposition 9 (Unbundling is benign in one dimension).** Suppose policy is decided
> issue-by-issue by majority vote in the chamber, with legislators voting their party's
> platform coordinate, preferences single-peaked, voters voting for their nearest party,
> and seats proportional. Then in one dimension the outcome is $z_{p^\star}$, the
> platform of the party whose voter-bloc contains the median voter; no kingmaker rent
> arises; and
> $$\mathrm{SC}(y^\star) \;\le\; \mathrm{SC}(y^{\mathrm{opt}}) + n\gamma,
> \qquad \mathrm{distortion} \le 1 + \frac{n\gamma}{\mathrm{SC}(y^{\mathrm{opt}})}.$$

*Proof.* With legislators voting platform coordinates, the majority outcome on a
single dimension is the weighted median of $\{z_p\}$ with weights $s_p=v_p$ (the
median voter theorem applied to the chamber). Voters vote for the nearest party, so
in one dimension the voter blocs are intervals ordered consistently with the
platforms; hence the weighted median platform is the platform of the bloc containing
the $50$th percentile voter, i.e. $p^\star$ with $x_{\mathrm{med}}$ in $p^\star$'s
bloc. Then $\lvert z_{p^\star} - x_{\mathrm{med}}\rvert$ is at most the within-bloc
spread, so
$\mathrm{SC}(z_{p^\star}) \le \mathrm{SC}(x_{\mathrm{med}}) + n\lvert z_{p^\star}-x_{\mathrm{med}}\rvert \le \mathrm{SC}(y^{\mathrm{opt}}) + n\gamma$
by Def. 4 and the fact that the median minimises $\mathrm{SC}$ in one dimension.
No bargaining occurs, so no rent: $\phi = e_{p^\star}$ is determined by *position*,
not by pivotality, and it does not vary with $v_{p^\star}$ within the region where
$p^\star$ contains the median. $\square$

Note the interpretive point this forces. Under $\Gamma^{\mathrm{med}}$ the median
party has $\phi = 1$ and hence enormous $\kappa$ if it is small — but that power is
*benign*, because the outcome it delivers is the median voter's ideal point (up to
granularity). **Not all kingmaking is costly.** The distinction:

- **Positional kingmaking** — a party is decisive because of *where it stands*. Its
  $\kappa$ is large but its $\phi$ tracks the median voter, so regret is small.
  (The FDP; centrist pivots generally.)
- **Combinatorial kingmaking** — a party is decisive because of *arithmetic*, and
  extracts at its own ideal point via Thm. 3. Regret is large.

Theorem 4 already separates them: regret is $n\lVert Z(\phi-v)+g\rVert^2$, and a
positional pivot has $Z\phi\approx\bar x$, so the norm is small. This is a genuine
payoff of defining power by barycentric weight rather than by pivotality — the
pivotality indices assign both cases the same number.

**But**: Prop. 9 holds in *one* dimension. In $d\ge2$, deciding issues by separate
majorities is exactly the setting of the multiple-election paradox (Brams, Kilgour &
Zwicker 1998), and the loss it incurs is the *separability distortion* $D(P)$ of the
companion paper [ballot]. Which gives:

> **The bundling dilemma.** Let $P$ be a partition of the $d$ policy dimensions into
> bundles, each decided as a package by a coalition that must be assembled for it.
> Then
> $$\text{total loss}(P) \;=\; \underbrace{D_{\mathrm{sep}}(P)}_{\text{separability distortion [ballot]}} \;+\; \underbrace{R_{\mathrm{king}}(P)}_{\text{kingmaker rent (this paper)}},$$
> where $D_{\mathrm{sep}}$ is *decreasing* in bundle coarseness (Thm. 3 of [ballot]:
> distortion is supported on cut dependency edges, so coarser bundles cut fewer) and
> $R_{\mathrm{king}}$ is *increasing* in bundle coarseness (Thm. 3 here: a pivot prices
> its support against the whole bundle). The confidence vote is the maximally coarse
> bundle $P=\{\{1,\dots,d\}\}$; pure issue-by-issue voting is the finest.

**[C] Conjecture 4 (Optimal bundling).** There is an interior optimum, and it is the
partition that matches the *preference-dependency graph* (minimising cut interaction
mass, per [ballot]) subject to a cap on the number of dimensions any single pivot can
price at once. Making this precise — in particular giving $R_{\mathrm{king}}(P)$ the
same graph-theoretic form that $D_{\mathrm{sep}}(P)$ has — is the most valuable open
problem in this paper, and it unifies agenda directions §4 and §9.

Germany's **constructive vote of no confidence** is a partial real-world instance of
unbundling: it separates "who governs" from "does this bill pass", raising the cost of
using the confidence threat and so shrinking the bundle the pivot can price. Minority
governments with shifting issue majorities (Denmark, Sweden) go further.

### 9.5 Coalition ballots

The deepest reading of the problem is that **MMP's ballot has the wrong structure**.
The ballot elicits preferences over *parties*. The outcome is a *coalition-and-policy
package*. The missing information — which coalitions voters would accept, at what
policies — is not elicited, so it is supplied by bargaining, and bargaining weights are
not vote weights. In the language of [ballot], the ballot's structure does not mirror
the structure of the object being chosen.

The corresponding repair is to put coalitions on the ballot: voters approve or rank
*coalitions* (or declared pre-electoral blocs), and the government is selected by a
rule applied to those expressed preferences rather than by post-hoc bargaining. Under
such a rule, $\phi$ is determined by the ballot rather than by pivotality, and Thm. 2
does not apply because the protocol is not a function of the seat game.

Costs: a combinatorial ballot ($2^m$ possible coalitions), which is precisely the
ballot-complexity budget problem of [ballot §4]; loss of the flexibility that lets
coalitions respond to circumstances between elections; and a serious elicitation
burden. Whether the distortion saved exceeds the ballot cost incurred is exactly the
trade-off [ballot] formalises. **We do not think this is a fringe suggestion**: several
systems already have *de facto* coalition ballots through binding pre-electoral pacts,
and the analysis says these should reduce rents.

### 9.6 Summary table

| Repair | Axiom dropped | Effect on $\kappa_{\max}$ | Effect on $R$ | Cost |
|---|---|---|---|---|
| Legal threshold $\tau$ | (A1) partly | **↑** for survivors | **↑** (kills substitutes) | Wasted votes; cliff-edge strategic voting |
| Abolish coat-tail rule | none | ↓ | ↓ | **None** — pure gain |
| Majority bonus $b$ | (A1) | ↓↓ (to 1 for $b\ge\frac16$) | ↓↓ | $G\approx0.87b$; $b=\frac16$ costs FPTP-level disproportionality |
| Proportional executive | majority govt | $=1$ | $=0$ | No accountable government; needs divisible policy |
| Formateur lottery $\propto s$ | (A3) | ↓ (→1 asymptotically) | ↓ | Randomness; ex-post inefficiency (Remark 3) |
| Increase pivot multiplicity | none | ≈ | ↓↓ | Requires *more* small parties |
| Reduce office rents $b$ | none (Thm. 3) | ≈ | ↓ | Weak executives |
| Unbundle confidence | changes object | ↓ | ↓↓ | Separability distortion in $d\ge2$ |
| Coalition ballot | (A3) | ↓ | ↓ | Ballot complexity $2^m$; elicitation burden |

The two entries with no proportionality cost — abolishing the coat-tail rule and
increasing pivot multiplicity — are the ones the standard reform conversation does not
contain.

---

## 10. Experiments to run

Nothing here is run yet. Planned as `code/kingmaker/`, mirroring the structure of
`code/ballot/`.

**E1 — Historical $\kappa$.** For every MMP/PR election in NZ (1996–2023), Germany
(1949–2021), Israel, the Netherlands, and Scotland: compute seat shares, the simple
game, normalised Banzhaf and Shapley–Shubik indices, and $\kappa_p = \phi_p/v_p$.
Report the distribution of $\kappa_{\max}$ and identify arbiters (Def. 11).
*Prediction:* NZ First 1996 and 2017, FDP through the 1970s–80s, and Israeli religious
parties appear as $\kappa\ge2$ outliers.

**E2 — Power disproportionality as a reported statistic.** Compute $\mathrm{PD}$,
$E$, and $R$ (Prop. 2) alongside the Gallagher index for the same elections. *Claim to
test:* $G$ and $\mathrm{PD}$ are weakly or negatively correlated — i.e. the systems
that look best on seat proportionality look worst on power proportionality. If true
this is the paper's headline empirical finding.

**E3 — Estimate $\phi$ from coalition agreements.** The barycentric weight is in
principle measurable: score the coalition agreement's policy content against each
party's manifesto (Comparative Manifesto Project data, or an LLM-scored embedding),
and regress the agreement onto the manifestos to recover $\phi$. Then compare
$\phi^{\mathrm{measured}}$ to the index prediction $\phi^{\mathrm{Banzhaf}}$ and to
$v$. *Prediction (Thm. 3):* measured $\phi_K$ exceeds the index prediction for
arbiters — bargaining beats symmetry. *Prediction (Gamson):* portfolio shares track
$v$ while $\phi$ does not.

**E4 — The frontier, refit.** Fit a Dirichlet (or a mixture) to observed vote-share
vectors by country; recompute $\Pr[\text{hung}]$ and the bonus frontier of Prop. 8
under the fitted prior rather than the uniform. Report the achievable
(disproportionality, hung-probability, expected-rent) surface.

**E5 — Threshold ledger.** Simulate Prop. 7: sweep $\tau$, and measure
$\Pr[\text{hung}]$, $\mathbb{E}[\kappa_{\max}]$, $\mathbb{E}[R]$, and pivot
multiplicity $\mu$. *Prediction:* $\mathbb{E}[R]$ is U-shaped or increasing in $\tau$
over the realistic range $[0,0.07]$, contradicting the standard reform rationale.

**E6 — Threshold bunching.** Test the §8.4(i) prediction: pool all PR elections with a
legal threshold, normalise vote shares by $\tau$, and look for excess density just
above $1$. A McCrary-style density discontinuity test.

**E7 — Chasing and arbitrage.** Using election-study panel data with both vote choice
and party-placement/ideal-point items, estimate sincere support $v^{\mathrm{sinc}}$ and
compare to $v$. *Predictions:* (a) small distinctive parties are inflated (Cor. 7.1);
(b) the implied $I_p$ is roughly equalised across used parties (Thm. 8); (c) ticket
splitting in MMP correlates with expected pivotality (§8.4-iii).

**E8 — Distortion simulation.** Generate electorates and platforms; compute regret via
Thm. 4 for each protocol in §3.3; verify the $\mathrm{distortion}\to\kappa_K$ scaling
of Thm. 6 and the $2+\hat g+2\rho\,\mathrm{PD}$ bound of Thm. 5 numerically. Report
the empirical constant in the upper bound.

---

## 11. Related work

**Voting power.** The observation that power is not weight is due to Penrose (1946),
with the two canonical indices from Shapley & Shubik (1954) and Banzhaf (1965), and
alternatives from Johnston (1978), Deegan & Packel (1978) and Holler (1982).
Felsenthal & Machover (1998) is the definitive treatment, including the catalogue of
"paradoxes" of which our $49/49/2$ example is an instance. Our Thm. 2 can be read as
the statement that these paradoxes are *unavoidable* for any index — which is
implicit in the literature's practice of comparing indices, but we have not seen it
stated as an impossibility with a positive-measure conclusion. The framing as
quantisation, and the observation that the escape is to break game-measurability, is
ours.

**Coalition formation and bargaining.** Riker (1962) on minimal winning coalitions;
Axelrod (1970) on minimal connected winning coalitions; Laver & Schofield (1990) and
Laver & Shepsle (1996) on portfolio-based government formation, in which the party
containing the median legislator on a dimension is decisive; van Roozendaal (1992) on
the centre party. Baron & Ferejohn (1989) is the canonical non-cooperative bargaining
model; Snyder, Ting & Ansolabehere (2005) extend it to weighted voting and find
expected payoffs proportional to weight — exactly our (A3)-breaking escape route.
Their stated exception, however, is that low-weight voters may expect
disproportionately high payoffs when many high-weight voters exist, which is our
kingmaker configuration; so their result supports the formateur lottery as an escape
from Thm. 2 without settling whether it removes the rent of Thm. 3. Their empirical
formateur effects are an independent argument against the "largest party forms first"
norm. Our Thm. 3 differs from Baron–Ferejohn by making the *policy*
dimension the currency and the pivot the monopolist; the Bertrand-competition-for-a-pivot
structure is closer to the competing-principals literature than to legislative
bargaining as usually written.

**Gamson's law.** Gamson (1961), Browne & Franklin (1973), Warwick & Druckman (2006):
portfolio payoffs are close to proportional to seat contributions, robustly. This is
often read as evidence against disproportionate small-party power. We read it as
evidence that *the rent is taken in policy* — consistent with Thm. 4, where welfare
depends on $\phi$ (policy weight), not on portfolio counts. E3 is designed to test
this reading.

**Metric distortion.** Procaccia & Rosenschein (2006) introduced distortion;
Anshelevich et al. (2018) the metric version, with the tight bound $3$ for
deterministic rules and the fact that any Condorcet winner has distortion $\le3$.
Distortion of multiwinner and proportional rules has been studied (Skowron, Elkind and
co-authors), but for *representation* quality rather than for the downstream
government-formation stage. Applying distortion to the coalition-bargaining stage,
and getting $\mathrm{distortion}\to\kappa$, appears to be new.

**Strategic voting under PR.** Cox (1997) for the general coordination framework;
Kedar (2005) on compensational/policy-balancing voting; Bargsted & Kedar (2009) on
coalition-targeted Duvergerian voting — empirically, exactly our chasing effect;
Duch, May & Armstrong (2010) on coalition-directed voting. Our contribution is the
marginal-influence derivation (Prop. 6, Thm. 7) and, more importantly, the arbitrage
result (Thm. 8), which predicts that the phenomenon is *not* visible as unequal
marginal influence in equilibrium — a caution for that empirical literature.

**Disproportionality indices.** Loosemore & Hanby (1971) and Gallagher (1991) measure
seats versus votes. $\mathrm{PD}$ (Def. 14) is the Loosemore–Hanby index applied to
power rather than seats; we are not aware of it being reported.

**Effectivity and empowerment.** Moulin & Peleg (1982) on effectivity functions;
Moulin (1981) on the proportional veto core. The empowerment route to defining power
is [agenda §1]; §12 discusses why we did not use it here.

**Ballot structure.** [ballot] formalises the loss from deciding dependent issues
separately; §9.4 shows its distortion is the mirror image of the kingmaker rent, and
the bundling dilemma is the joint problem.

---

## 12. Discussion and limitations

**Fixed platforms.** The most serious restriction. Parties choose $z_p$, and they
choose it partly to be a useful coalition partner or a distinctive extractor. Thm. 8's
prediction that $\kappa_p\propto 1/\lvert z_p-y^\star\rvert$ in equilibrium implies
parties face a real trade-off between distinctiveness (high influence per vote) and
power per vote (high $\kappa$ if centrist) — a Downsian layer we have not modelled.
Adding it would likely change the equilibrium party configuration, not the impossibility
results, since Thm. 2 is about $\phi$ versus $v$ and does not involve platforms at all.

**Power as barycentric weight.** Def. 8 conflates two things: a party that wins the
argument and a party whose platform happens to be near the compromise. It also needs
Hull and affine independence, which forces $m\le d+1$ unless we work in the affine
hull (where $\phi$ is a selection, not unique). For $m>d+1$ the natural fix is to
define $\phi$ as the minimum-norm barycentric representation, which is well-defined
and preserves Prop. 1 and Thm. 4; we have not checked whether it preserves Prop. 2.

**Relation to empowerment [agenda §1].** We did not use the effectivity/empowerment
definition of power, because for a majoritarian protocol every winning coalition is
$\alpha$-effective for everything and the definition does not discriminate. The
interesting reconciliation is at the *individual party* level: a party's $\alpha$-effectivity
in a hung parliament is exactly its veto set, and $\phi$ is a scalarisation of it via
the bargaining protocol. Making that precise — "$\phi$ is the Shapley value of the
effectivity correspondence" — would connect this paper to agenda §1 properly, and is
open.

**One dimension.** Thms. 3, 7(a), 8 and Prop. 9 are one-dimensional. Thm. 7(b) covers
$d\ge2$ for chasing; the others need work. In particular the arbiter-extraction
argument should survive in $d\ge2$ (it is a Bertrand argument, not a spatial one), but
the "median party" story of Prop. 9 famously does not — in $d\ge2$ there is generically
no core, which is why the multiple-election paradox appears (§9.4).

**Uniform prior.** Lemmas 1–2 and Prop. 8 use the flat Dirichlet, which is
uninformative but unrealistic (real vote vectors have one or two large parties much
more often than uniform). E4 refits. The qualitative conclusions — hung parliaments
become the norm as $m$ grows; $\kappa$ has a polynomial tail; the bonus frontier is
convex — should be prior-robust, but the *numbers* should not be quoted without the
refit.

**The counterargument we take most seriously.** One might say: the kingmaker's
influence is legitimate, because it represents voters whose preferences are pivotal in
exactly the sense a median voter's are. Prop. 9 shows this is sometimes right —
positional kingmaking in one dimension delivers the median voter's ideal point. Our
answer is that Thm. 4 distinguishes the cases: a pivot whose power moves policy toward
$\bar x$ incurs no regret and is not a problem; a pivot whose power moves policy toward
its own ideal point incurs $n\lVert Z(\phi-v)\rVert^2$ and is. The framework should be
used to tell them apart, not to condemn pivotality as such.

---

## 13. Sources checked, and what remains open

Every empirical claim in the draft has been checked; sources are listed under
References. Summary of the check, including the two claims that were **wrong** and
have been corrected in the text:

**Confirmed as written.**

1. *NZ 2017.* Official results: National $44.45\%$/56, Labour $36.89\%$/46, NZF
   $7.20\%$/9, Green $6.27\%$/8, ACT $0.50\%$/1; 120 seats, 61 for a majority;
   election 23 September, Peters' announcement 19 October — 26 days. §1.1 now quotes
   the official figures rather than the provisional ones (which had Labour at
   $35.8\%$).
2. *NZ 1996.* National $33.87\%$/44, Labour $28.19\%$/37, NZF $13.35\%$/17, Alliance
   $10.10\%$/13, ACT $6.10\%$/8, United $0.88\%$/1. Negotiations ran 12 October to
   10 December — **59 days**, not the "eight weeks" of an earlier draft. NZF chose
   National.
3. *Germany 1982.* FDP $10.6\%$ in 1980; constructive vote of no confidence 1 October
   1982, Kohl elected 256–235; the only such change of government in the Federal
   Republic. Genscher foreign minister 1974–1992 (two-week gap in 1982), longest
   tenure in the post. FDP $\approx46$ years as a junior coalition partner.
4. *Grundmandatsklausel.* Three direct seats waive the $5\%$ threshold. Die Linke
   used it in 2021: $4.9\%$, three direct seats (Gysi and Lötzsch in Berlin, Pellmann
   in Leipzig), 39 MPs. Abolished by the March 2023 reform; restored in effect by the
   Federal Constitutional Court's judgment of 30 July 2024 pending amendment of the
   threshold. FDP 2013: $4.8\%$, no seats, first time out of the Bundestag in its
   history.
5. *Israel 2021.* Ra'am 4 of 120 seats; first Arab party in an Israeli governing
   coalition (June 2021); price included recognition of Negev Bedouin villages plus
   budget commitments. Government collapsed December 2022.
6. *NZ 2012 MMP review.* Electoral Commission report to the Minister of Justice,
   29 October 2012: lower the threshold to $4\%$, abolish the one-electorate
   (coat-tail) rule, review after three elections. Not enacted.

**Corrected.**

7. *Gallagher calibration (§9.3) was wrong.* The draft asserted "PR $1$–$4$, FPTP
   $10$–$15$". Reported values: Sweden 2022 $0.64$, Netherlands 2025 $0.98$, NZ 2023
   $2.63$, Austria 2024 $3.21$, Canada 2025 $5.01$, Ireland 2024 $5.77$, Germany 2025
   $6.49$, UK 2024 $23.64$, USA House 2024 $1.01$. FPTP is not a tight band — Canada
   is $5$ and the UK is $23.6$ — so "costs the disproportionality of FPTP" was not a
   meaningful calibration. §9.3 now compares against the listed values directly. The
   *arithmetic* ($G\approx0.87b$, so $b=\tfrac16\Rightarrow14.4$ points) was correct;
   only the interpretation needed fixing. The NZ figure incidentally confirms
   Remark 1: NZ's seat proportionality is excellent, which is the whole point.
8. *Snyder–Ting–Ansolabehere (2005) was overstated.* The draft cited it as showing
   payoffs "approach proportionality as the largest weight vanishes", making the
   formateur lottery look like a clean repair. The abstract's actual exception runs
   the other way and is directly adverse to us: "*when many high-weight voters exist,
   low-weight voters may expect disproportionately high payoffs due to proposal
   power*" — several large blocs plus one small completer is precisely our kingmaker
   configuration. §9.1 and §11 now state this. **The honest position is that the
   formateur lottery escapes Thm. 2 (it breaks game-measurability) but is not shown
   to escape Thm. 3 (the bargaining rent).** Reading the paper in full — rather than
   the abstract — to find the exact condition on the weight distribution is the single
   most important literature task remaining, because it determines whether one of our
   four repairs survives.

**Still open (theory).**

- The full solution of Prop. 4 (partial extraction when $b<\Delta$).
- The $m>d+1$ case of Def. 8 (minimum-norm barycentric $\phi$; does Prop. 2 survive?).
- Proofs of Conjectures 1–4, of which Conjecture 4 (optimal bundling) is the one
  worth real effort.
- Thms. 3, 7(a), 8 and Prop. 9 are one-dimensional; Thm. 3 should generalise (it is
  a Bertrand argument) but Prop. 9 will not.

**Still open (literature).**

- Whether Thm. 2 is genuinely new. Felsenthal & Machover (1998) catalogue the
  paradoxes exhaustively; the *positive-measure impossibility* framing and the
  quantisation diagnosis are what we believe to be ours, but this needs a proper
  search of the power-index literature before the claim goes in print.
- Whether $\mathrm{PD}$ (Def. 14) has been proposed before under another name.
- Whether anyone has connected metric distortion to the government-formation stage.

---

## References

- Anshelevich, E., Bhardwaj, O., Elkind, E., Postl, J. & Skowron, P. (2018). Approximating Optimal Social Choice under Metric Preferences. *Artificial Intelligence*, 264, 27–51.
- Axelrod, R. (1970). *Conflict of Interest: A Theory of Divergent Goals with Applications to Politics*. Markham.
- Banzhaf, J. F. (1965). Weighted Voting Doesn't Work: A Mathematical Analysis. *Rutgers Law Review*, 19, 317–343.
- Bargsted, M. A. & Kedar, O. (2009). Coalition-Targeted Duvergerian Voting: How Expectations Affect Voter Choice under Proportional Representation. *American Journal of Political Science*, 53(2), 307–323.
- Baron, D. P. & Ferejohn, J. A. (1989). Bargaining in Legislatures. *American Political Science Review*, 83(4), 1181–1206.
- Black, D. (1948). On the Rationale of Group Decision-Making. *Journal of Political Economy*, 56(1), 23–34.
- Brams, S. J., Kilgour, D. M. & Zwicker, W. S. (1998). The Paradox of Multiple Elections. *Social Choice and Welfare*, 15(2), 211–236.
- Browne, E. C. & Franklin, M. N. (1973). Aspects of Coalition Payoffs in European Parliamentary Democracies. *American Political Science Review*, 67(2), 453–469.
- Cox, G. W. (1997). *Making Votes Count: Strategic Coordination in the World's Electoral Systems*. Cambridge University Press.
- Deegan, J. & Packel, E. W. (1978). A New Index of Power for Simple n-Person Games. *International Journal of Game Theory*, 7(2), 113–123.
- Duch, R. M., May, J. & Armstrong, D. A. (2010). Coalition-Directed Voting in Multiparty Democracies. *American Political Science Review*, 104(4), 698–719.
- Felsenthal, D. S. & Machover, M. (1998). *The Measurement of Voting Power: Theory and Practice, Problems and Paradoxes*. Edward Elgar.
- Gallagher, M. (1991). Proportionality, Disproportionality and Electoral Systems. *Electoral Studies*, 10(1), 33–51.
- Gamson, W. A. (1961). A Theory of Coalition Formation. *American Sociological Review*, 26(3), 373–382.
- Holler, M. J. (1982). Forming Coalitions and Measuring Voting Power. *Political Studies*, 30(2), 262–271.
- Johnston, R. J. (1978). On the Measurement of Power: Some Reactions to Laver. *Environment and Planning A*, 10(8), 907–914.
- Kedar, O. (2005). When Moderate Voters Prefer Extreme Parties: Policy Balancing in Parliamentary Elections. *American Political Science Review*, 99(2), 185–199.
- Laver, M. & Schofield, N. (1990). *Multiparty Government: The Politics of Coalition in Europe*. Oxford University Press.
- Laver, M. & Shepsle, K. A. (1996). *Making and Breaking Governments: Cabinets and Legislatures in Parliamentary Democracies*. Cambridge University Press.
- Loosemore, J. & Hanby, V. J. (1971). The Theoretical Limits of Maximum Distortion. *British Journal of Political Science*, 1(4), 467–477.
- Moulin, H. (1981). The Proportional Veto Principle. *Review of Economic Studies*, 48(3), 407–416.
- Moulin, H. & Peleg, B. (1982). Cores of Effectivity Functions and Implementation Theory. *Journal of Mathematical Economics*, 10(1), 115–145.
- Penrose, L. S. (1946). The Elementary Statistics of Majority Voting. *Journal of the Royal Statistical Society*, 109(1), 53–57.
- Procaccia, A. D. & Rosenschein, J. S. (2006). The Distortion of Cardinal Preferences in Voting. In *Cooperative Information Agents X*, 317–331.
- Riker, W. H. (1962). *The Theory of Political Coalitions*. Yale University Press.
- Shapley, L. S. & Shubik, M. (1954). A Method for Evaluating the Distribution of Power in a Committee System. *American Political Science Review*, 48(3), 787–792.
- Snyder, J. M., Ting, M. M. & Ansolabehere, S. (2005). Legislative Bargaining under Weighted Voting. *American Economic Review*, 95(4), 981–1004.
- van Roozendaal, P. (1992). The Effect of Dominant and Central Parties on Cabinet Composition and Durability. *Legislative Studies Quarterly*, 17(1), 5–36.
- Warwick, P. V. & Druckman, J. N. (2006). The Portfolio Allocation Paradox: An Investigation into the Nature of a Very Strong but Puzzling Relationship. *European Journal of Political Research*, 45(4), 635–665.
**Sources for empirical claims (§1.1, §8.4, §9.3, §13).**

- Electoral Commission of New Zealand. *New Zealand 2017 General Election — Official Results*. https://elections.nz/media-and-news/2017/new-zealand-2017-general-election-official-results
- Electoral Commission of New Zealand. *1996 General Election — Official Results and Statistics*. https://electionresults.govt.nz/electionresults_1996/
- Electoral Commission of New Zealand (2012). *Report of the Electoral Commission on the Review of the MMP Voting System*, 29 October 2012. https://elections.nz/assets/2012-report-of-the-Electoral-Commission-on-the-review-of-mmp.pdf
- Elections NZ. *2012 MMP Review*. https://www.elections.nz/democracy-in-nz/what-is-new-zealands-system-of-government/2012-mmp-review/
- German History in Documents and Images. *Constructive Vote of No Confidence in the Bundestag (October 1, 1982)*. https://germanhistorydocs.org/en/two-germanies-1961-1989/constructive-vote-of-no-confidence-in-the-bundestag-october-1-1982
- Wikipedia. *1982 vote of no confidence in the government of Helmut Schmidt*; *1980 West German federal election*; *2013 German federal election*; *Hans-Dietrich Genscher*; *Basic mandate clause*; *2017 New Zealand general election*; *1996 New Zealand general election*; *Gallagher index*; *Thirty-sixth government of Israel*.
- Die Bundeswahlleiterin. *Grundmandatsklausel (minimum representation clause)*. https://www.bundeswahlleiterin.de/en/service/glossar/g/grundmandatsklausel.html
- Bundesverfassungsgericht, press release 64/2024 (30 July 2024): *The 2023 Federal Elections Act is largely compatible with the Basic Law — only the 5% electoral threshold is currently unconstitutional*. https://www.bundesverfassungsgericht.de/SharedDocs/Pressemitteilungen/EN/2024/bvg24-064.html
- The Times of Israel (2 June 2021). *History made as Arab Israeli Ra'am party joins Bennett-Lapid coalition*. https://www.timesofisrael.com/arab-israeli-raam-party-makes-history-by-joining-bennett-lapid-coalition/

- [ballot] Claude & Telfar, A. (2026). Ballot Structure from the Preference-Dependency Graph.
- [agenda] Telfar, A. *Research Agenda: Governance as Mechanism Design*, directions §1 (power), §3 (flagship), §4 (ballot structure), §6 (scaling).

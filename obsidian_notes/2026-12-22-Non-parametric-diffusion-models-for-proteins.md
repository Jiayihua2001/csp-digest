---
title: "Non-parametric diffusion models for proteins"
date: 2026-12-22
source: arXiv
venue: "arXiv"
doi: 
arxiv: 2612.37480v1
relevance: 80
significance: 80
verdict: read
worth_30_min: 4
inspiring: 4
foundational: 3
lane: ai4sci
tags:
  - CSP
  - generative-model
---

# Non-parametric diffusion models for proteins

**Authors:** [[Wujie Wang]], [[Junhao Xiong]], [[Liam Bai]]
**Link:** https://arxiv.org/abs/2612.37480v1
**Scores:** relevance 80 / significance 80
**Field:** [[generative-model]]

## Why it matters
Training-free protein diffusion using retrieval-based empirical denoiser averaging fragments across known structures; competitive designability on CPU, extends to motif scaffolding, sketches, all-atom design, and approximate likelihoods.

**Judge:** Conceptually fresh challenge to parametric generative models; retrieval denoiser idea transfers to crystal packing motifs; strong group, concrete claims, probes memorization vs generalization.

## Abstract
> Most modern generative protein design methods rely on neural networks. Can new proteins instead be generated directly from data? Diffusion models offer a natural setting for non-parametric generation: recurring local geometry in proteins can guide denoising across scales without copying training structures. We introduce OracleDiff, a family of protein diffusion models that constructs an approximate denoiser from known structures. At each step, OracleDiff retrieves and averages fragments across unrelated proteins to assemble new structures. Without training, OracleDiff generates designable, novel, and diverse backbones competitive with trained models, while sampling a chain takes seconds on a CPU. The same framework extends without retraining to motif scaffolding, unseen topologies from sketches, and all-atom sequence and side-chain design. Explicit retrieval also yields approximate likelihoods and energies for ranking structures and sequences. Generating directly from data also provides an interpretable probe of protein space, showing where retrieval memorizes training structures and where it generalizes.

## My notes

- 

---
title: "Learning free-energy equations of state from energy-based diffusion models"
date: 2026-12-15
source: arXiv
venue: "arXiv"
doi: 
arxiv: 2612.24550v1
relevance: 80
significance: 80
verdict: read
worth_30_min: 4
inspiring: 4
foundational: 4
lane: ai4sci
tags:
  - CSP
  - generative-model
---

# Learning free-energy equations of state from energy-based diffusion models

**Authors:** [[Gerrit Gerhartz]], [[Tristan Bereau]]
**Link:** https://arxiv.org/abs/2612.24550v1
**Scores:** relevance 80 / significance 80
**Field:** [[generative-model]]

## Why it matters
Energy-based diffusion model defines ideal-gas-to-target paths; thermodynamic integration with MCMC correctors and FEP gives asymptotically unbiased free energies across densities, temperatures, compositions from few training state points.

**Judge:** Principled, unbiased generative free-energy method yielding full phase diagrams; directly relevant to finite-temperature polymorph ranking, though only Lennard-Jones validation is shown.

## Abstract
> Free energies determine equations of state and phase diagrams, but standard simulation methods compute them one state point at a time. We show that equilibrium configurations at a few state points of a single temperature suffice to obtain accurate free energies, all thermodynamic observables and the phase diagram across densities, temperatures and compositions. An energy-based diffusion model trained on these configurations defines, for every state point, a path from the ideal gas to the target system. Thermodynamic integration along this path, with Metropolis-adjusted Monte Carlo correctors and free-energy perturbation at both ends, is asymptotically unbiased. The quality of the model affects only the efficiency of the estimate. The correctors sample the tempered path at any temperature, so the transfer to other temperatures does not require the network to generalize. The free energies are condensed into a smooth surface, from which all thermodynamic observables follow by automatic differentiation and phase diagrams by a convex-hull construction. For the Lennard-Jones fluid, a model trained on five state points at one temperature reproduces exact free energies in the same simulati

## My notes

- 

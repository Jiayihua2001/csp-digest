---
title: "OMNIA: Universal Neural Samplers for Atomistic Simulation"
date: 2026-11-28
source: arXiv
venue: "arXiv"
doi: 
arxiv: 2611.39058v1
relevance: 80
significance: 80
verdict: read
worth_30_min: 4
inspiring: 4
foundational: 4
lane: ai4sci
tags:
  - CSP
  - free-energy
  - polymorphism
---

# OMNIA: Universal Neural Samplers for Atomistic Simulation

**Authors:** [[Mouyang Cheng]], [[Denis Blessing]], [[Jiajun He]]
**Link:** https://arxiv.org/abs/2611.39058v1
**Scores:** relevance 80 / significance 80
**Field:** [[free-energy]] [[polymorphism]]

## Why it matters
Diffusion-based neural samplers with path weights that unify NVT, NPT, semi-grand and grand canonical ensembles, enabling amortized free-energy estimation and phase equilibria across compositions and conditions.

**Judge:** Boltzmann-generator-tier ambition extended to variable-cell and variable-composition ensembles, with polymorph free energies directly relevant to finite-temperature MCSP ranking. Strong group, broad validation.

## Abstract
> A central goal of atomistic simulation is to predict the equilibrium behavior of materials by sampling thermodynamic ensembles. Yet large free energy barriers can prevent conventional simulations from exploring relevant configurations and determining their equilibrium probabilities. Here we introduce OMNIA, a universal neural framework for equilibrium sampling across thermodynamic ensembles. By combining conditional sampling with thermodynamic weights, OMNIA unifies ensembles with fixed or fluctuating volume, composition and particle number, encompassing $NVT$, $NPT$, $ΔμNPT$ and $μVT$. OMNIA learns diffusion processes that transport samples from simple prior distributions to the target ensemble. The associated path weights enable the estimation of thermodynamic properties, including free energy, as well as conditional steering at inference time. Applied to oxide glasses, polymorphs of SiO$_2$ and Ti, Cu-Ag and Cu-Ni alloys, hydrogen adsorption and absorption on Pt(111) and Pd(111), and sodium storage in hard carbon, OMNIA reproduces structural distributions, free energy landscapes, phase equilibria and particle uptake, while amortizing sampling across compositions, thermodynamic c

## My notes

- 

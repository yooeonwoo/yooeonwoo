<div align="center">

<a href="https://github.com/yooeonwoo"><img src="assets/hero.svg" width="100%" alt="Eonwoo Yoo: fast kernels, verified proofs"></a>

<!-- live:badges -->
<a href="https://www.gpumode.com/leaderboard/541"><img alt="GPU MODE leaderboards" src="https://img.shields.io/badge/GPU%20MODE-%231%20prefixsum%20%C2%B7%20%232%20histogram%20%C2%B7%20%234%20grayscale-f59e0b?style=for-the-badge&labelColor=0b1020&logo=nvidia&logoColor=white"></a>
<a href="https://github.com/google-deepmind/formal-conjectures/pulls?q=is%3Apr+author%3Ayooeonwoo+is%3Amerged"><img alt="formal-conjectures merged PRs" src="https://img.shields.io/badge/DeepMind%20formal--conjectures-41%20PRs%20merged-4f7cff?style=for-the-badge&labelColor=0b1020"></a>
<a href="https://palomar-registry.org/?q=yooeonwoo"><img alt="Palomar registry" src="https://img.shields.io/badge/Palomar%20registry-80%20results%20%C2%B7%20%236%20all--time-8b5cf6?style=for-the-badge&labelColor=0b1020"></a>
<a href="https://orcid.org/0009-0007-9145-8904"><img alt="ORCID" src="https://img.shields.io/badge/ORCID-0009--0007--9145--8904-a6ce39?style=for-the-badge&labelColor=0b1020&logo=orcid&logoColor=white"></a>
<!-- /live:badges -->
<a href="https://www.upwork.com/freelancers/~01b3d85ce9a9d63d0c"><img alt="Hire me on Upwork" src="https://img.shields.io/badge/Hire%20me-Upwork-14a800?style=for-the-badge&logo=upwork&logoColor=white&labelColor=0b1020"></a>

<br>

**I hand-tune CUDA/PTX for NVIDIA Hopper & Blackwell, formalize published mathematics in Lean 4,<br>and build AI systems for real businesses. Same obsession every time: make it fast, then make it certain.**

</div>

<br>

## ⚡ GPU kernels: GPU MODE leaderboards

<a href="https://github.com/yooeonwoo/gpu-mode-h100-b200-kernels"><img src="assets/podium.svg" width="100%" alt="GPU MODE standings for prefixsum_v2 (H100), histogram_v2 (H100) and grayscale_v2 (B200)"></a>

<!-- live:gpumode -->
| Leaderboard | GPU | Rank | Time | Margin | Submission |
|---|---|---|---|---|---|
| [`prefixsum_v2`](https://www.gpumode.com/leaderboard/541) | NVIDIA H100 | 🥇 **#1** of 31 | **717.291 µs** | +0.395 µs over #2 | `#979165` |
| [`histogram_v2`](https://www.gpumode.com/leaderboard/539) | NVIDIA H100 | 🥈 **#2** of 32 | **11.077 µs** | +0.210 µs over #3 | `#979123` |
| [`grayscale_v2`](https://www.gpumode.com/leaderboard/538) | NVIDIA B200 | 🏅 **#4** of 53 | **589.845 µs** | +0.487 µs over #5 | `#979179` |
<!-- /live:gpumode -->

<details>
<summary><b>What's inside the kernels</b></summary>
<br>

- **`prefixsum_v2` · H100**: single-pass decoupled look-back where each tile publishes one relaxed 64-bit GPU-scope word (no `MEMBAR` / `CCTL.IVALL` in the SASS), 4-lane look-back probing, warp-specialized 2¹⁵-float tiles and a persisting-L2 window.
- **`histogram_v2` · H100**: exact 128×1024 tiling at 29 registers, `bfe.u32` → `PRMT` byte extraction feeding shared-memory `ATOMS.POPC.INC`, rotated bin ownership for a conflict-free epilogue.
- **`grayscale_v2` · B200**: a three-zone L2 write-retention policy sized for Blackwell's L2, 256-bit vector loads/stores and an XOR swizzle, at about 7.28 TB/s effective bandwidth.

Code, 28 correctness tests and write-ups in English and Korean: **[yooeonwoo/gpu-mode-h100-b200-kernels](https://github.com/yooeonwoo/gpu-mode-h100-b200-kernels)**

</details>

## 🧮 Formal mathematics: Lean 4 + Mathlib

<img src="assets/numbers.svg" width="100%" alt="By the numbers: merged PRs, Palomar results, Lean 4 repositories, DOIs and yearly contributions">

Machine-checked Lean 4 formalizations of **published** theorems and counterexamples. Each one builds at a pinned commit and is registered on [Palomar](https://palomar-registry.org/?q=yooeonwoo), and several are linked from Google DeepMind's [formal-conjectures](https://github.com/google-deepmind/formal-conjectures). A few favourites:

| Result | Original work | Lean 4 | Registry | |
|---|---|---|---|---|
| Inscribed squares in C² Jordan curves | Stromquist 1989 | [inscribed-square-c2-lean](https://github.com/yooeonwoo/inscribed-square-c2-lean) | [2026-11-28-000038](https://palomar-registry.org/entry?id=PALOMAR-2026-11-28-000038&version=1) | [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24625491.svg)](https://doi.org/10.5281/zenodo.24625491) |
| Sharp finite-field Kakeya bound | Bukh–Chao 2021 | [kakeya-finite-lean](https://github.com/yooeonwoo/kakeya-finite-lean) | [2026-11-29-000035](https://palomar-registry.org/entry?id=PALOMAR-2026-11-29-000035&version=1) | ✅ [DeepMind #8657](https://github.com/google-deepmind/formal-conjectures/pull/8657) |
| Talagrand's convexity conjecture (Green's Problem 54) | Hua–Song–Tudose 2026 | [green-open-problem-54-lean](https://github.com/yooeonwoo/green-open-problem-54-lean) | [2026-11-28-000082](https://palomar-registry.org/entry?id=PALOMAR-2026-11-28-000082&version=1) | ✅ [DeepMind #8613](https://github.com/google-deepmind/formal-conjectures/pull/8613) |
| Six standard deviations suffice | Spencer 1985 | [spencer-six-standard-deviations-lean](https://github.com/yooeonwoo/spencer-six-standard-deviations-lean) | [2026-11-29-000042](https://palomar-registry.org/entry?id=PALOMAR-2026-11-29-000042&version=1) | ✅ [DeepMind #8659](https://github.com/google-deepmind/formal-conjectures/pull/8659) |
| Hedetniemi's conjecture is false | Shitov 2019 | [hedetniemi-shitov-lean](https://github.com/yooeonwoo/hedetniemi-shitov-lean) | [2026-11-29-000046](https://palomar-registry.org/entry?id=PALOMAR-2026-11-29-000046&version=1) | |
| Kaplansky's unit conjecture fails in every characteristic | Murray 2021 · Gardam 2024 | [kaplansky-unit-conjecture-disproof-lean](https://github.com/yooeonwoo/kaplansky-unit-conjecture-disproof-lean) | [2026-11-29-000045](https://palomar-registry.org/entry?id=PALOMAR-2026-11-29-000045&version=1) | |
| R(3,k) = Θ(k²/log k), a short proof | Harris–Hefty–Horn–King–Pfender 2026 | [ramsey-r3k-short-lean](https://github.com/yooeonwoo/ramsey-r3k-short-lean) | [2026-11-29-000092](https://palomar-registry.org/entry?id=PALOMAR-2026-11-29-000092&version=1) | |
| Claude's Cycles: Hamiltonian decompositions of the 3-D directed torus | Knuth | [claudes-cycles-even-lean](https://github.com/yooeonwoo/claudes-cycles-even-lean) | [2026-11-29-000139](https://palomar-registry.org/entry?id=PALOMAR-2026-11-29-000139&version=1) | |

📚 **[The full catalog: all <!-- live:palomar-count -->80<!-- /live:palomar-count --> registered results →](CATALOG.md)**

## 🤝 Open source

<!-- live:oss -->
| Repository | Contribution | Status |
|---|---|---|
| [**google-deepmind/formal-conjectures**](https://github.com/google-deepmind/formal-conjectures) ★1.6k | Attach machine-checked Lean 4 proofs (via Palomar) to formalized conjecture statements | ✅ [**41 merged**](https://github.com/google-deepmind/formal-conjectures/pulls?q=is%3Apr+author%3Ayooeonwoo+is%3Amerged) · 🟡 [6 in review](https://github.com/google-deepmind/formal-conjectures/pulls?q=is%3Apr+author%3Ayooeonwoo+is%3Aopen) |
| [**lefttosolve2/open-math-agents**](https://github.com/lefttosolve2/open-math-agents) ★430 | Proofs and shorter proofs for the open-problem registry | ✅ [**49 merged**](https://github.com/lefttosolve2/open-math-agents/pulls?q=is%3Apr+author%3Ayooeonwoo+is%3Amerged) · 🟡 [2 in review](https://github.com/lefttosolve2/open-math-agents/pulls?q=is%3Apr+author%3Ayooeonwoo+is%3Aopen) |
| [**vllm-project/vllm**](https://github.com/vllm-project/vllm) ★99.2k | [#70509](https://github.com/vllm-project/vllm/pull/70509) [Bugfix][Frontend] Return text/plain for audio response_format=text | 🟡 in review |
| [**BerriAI/litellm**](https://github.com/BerriAI/litellm) ★65.4k | [#54965](https://github.com/BerriAI/litellm/pull/54965) fix(azure_ai): raise upstream error on SSE error event in stream | 🟡 in review |
| [**leanprover-community/mathlib4**](https://github.com/leanprover-community/mathlib4) ★4.9k | [#46707](https://github.com/leanprover-community/mathlib4/pull/46707) feat(Probability/Combinatorics/BinomialRandomGraph): number of edges is binomial | 🟡 in review |
<!-- /live:oss -->

<!-- live:deepmind -->
<details>
<summary><b>All 41 merged <code>google-deepmind/formal-conjectures</code> PRs</b></summary>

| PR | Merged (UTC) | Change |
|---|---|---|
| [#8612](https://github.com/google-deepmind/formal-conjectures/pull/8612) | 2026-11-29 18:23 | Link formal proof of AuslanderReiten.auslander_reiten.variants.normal |
| [#8614](https://github.com/google-deepmind/formal-conjectures/pull/8614) | 2026-11-29 18:23 | feat(Arxiv/0805.3777): link formal proof of isGenericRank_cube |
| [#8659](https://github.com/google-deepmind/formal-conjectures/pull/8659) | 2026-11-29 18:23 | feat(Wikipedia/SixStandardDeviations): link formal proof for `six_standard_deviations` |
| [#8661](https://github.com/google-deepmind/formal-conjectures/pull/8661) | 2026-11-29 18:23 | feat(Wikipedia/WilfNumericalSemigroupConjecture): link formal proof for `wilf_conjecture_embedding_dim_le_three` |
| [#8657](https://github.com/google-deepmind/formal-conjectures/pull/8657) | 2026-11-29 18:41 | feat(Wikipedia/Kakeya): link formal proof for `kakeya_finite` (Bukh–Chao 2021) |
| [#8640](https://github.com/google-deepmind/formal-conjectures/pull/8640) | 2026-11-29 18:48 | Add formal_proof link for Green18.green_18.bmz_corners (PALOMAR-2026-11-29-000024) |
| [#8613](https://github.com/google-deepmind/formal-conjectures/pull/8613) | 2026-11-29 18:50 | Link formal proof of Green54.green_54 |
| [#8653](https://github.com/google-deepmind/formal-conjectures/pull/8653) | 2026-11-29 18:50 | feat(Arxiv/math.0301027): link formal proof for `cohomologyRing_finiteType_monoidAlgebra` (Evens–Venkov) |
| [#8628](https://github.com/google-deepmind/formal-conjectures/pull/8628) | 2026-11-29 19:03 | Link Palomar formal proof for SmallCohenMacaulayModules dim <= 2 |
| [#8627](https://github.com/google-deepmind/formal-conjectures/pull/8627) | 2026-11-29 19:14 | Link Palomar formal proof for Green82.green_82_lower_bound |
| [#8643](https://github.com/google-deepmind/formal-conjectures/pull/8643) | 2026-11-30 16:58 | feat(UnionClosed): link formal proof for `union_closed.variants.yu` |
| [#8646](https://github.com/google-deepmind/formal-conjectures/pull/8646) | 2026-11-30 16:58 | feat(GreensOpenProblems/22): link formal proof for `green_22.variants.moreira_infinite` |
| [#8669](https://github.com/google-deepmind/formal-conjectures/pull/8669) | 2026-11-30 16:58 | chore(GreensOpenProblems/91): link Palomar formal proof for FKNSS friendly bisections |
| [#8647](https://github.com/google-deepmind/formal-conjectures/pull/8647) | 2026-11-30 17:04 | feat(ErdosProblems/723): link formal proof for `erdos_723.variants.bruck_ryser` |
| [#8582](https://github.com/google-deepmind/formal-conjectures/pull/8582) | 2026-11-30 17:23 | feat(Arxiv/2607.27197/MaxwellConjecture): link Palomar formal proof of three_equal_magnitudes |
| [#8585](https://github.com/google-deepmind/formal-conjectures/pull/8585) | 2026-11-30 18:36 | feat(GreensOpenProblems/16): link Palomar formal proof of green_16_upper_bound |
| [#8726](https://github.com/google-deepmind/formal-conjectures/pull/8726) | 2026-11-30 19:29 | feat(Wikipedia/ButsonHadamardMatrix): link Palomar formal proof of not_forall_odd_prime_mul_exists |
| [#8690](https://github.com/google-deepmind/formal-conjectures/pull/8690) | 2026-11-30 19:32 | feat(Other/GerstenhaberThreeMatrices): link Palomar formal proof of finrank_adjoin_pair_le |
| [#8729](https://github.com/google-deepmind/formal-conjectures/pull/8729) | 2026-11-30 19:48 | feat(Arxiv/2604.08040): link Palomar formal proof for nilpotent_of_cyc_lt and solvable_of_cyc_lt_two_pow_succ |
| [#8735](https://github.com/google-deepmind/formal-conjectures/pull/8735) | 2026-11-30 19:48 | feat(Wikipedia/InverseGalois): link Palomar formal proof for abelian and cyclic groups |
| [#8706](https://github.com/google-deepmind/formal-conjectures/pull/8706) | 2026-11-30 19:57 | feat(Wikipedia/AgohGiuga): link Palomar formal proof for equivalence and Giuga characterizations |
| [#8714](https://github.com/google-deepmind/formal-conjectures/pull/8714) | 2026-11-30 19:57 | feat(Wikipedia/VizingConjecture): link Palomar formal proof for Suen-Tarr and Clark-Suen bounds |
| [#8705](https://github.com/google-deepmind/formal-conjectures/pull/8705) | 2026-11-30 19:57 | feat(GreensOpenProblems/2): link Palomar formal proof for Ruzsa, Choi, and Erdos upper bounds |
| [#8664](https://github.com/google-deepmind/formal-conjectures/pull/8664) | 2026-12-01 09:45 | feat(Wikipedia/ReconstructionConjecture): link formal proof for Kelly's tree reconstruction theorem |
| [#8568](https://github.com/google-deepmind/formal-conjectures/pull/8568) | 2026-12-01 09:56 | feat(Wikipedia/InscribedSquare): link Palomar formal proofs of exists_inscribed_square_of_C2 and exists_inscribed_rectangle |
| [#8629](https://github.com/google-deepmind/formal-conjectures/pull/8629) | 2026-12-01 12:55 | feat(ErdosProblems/503): link formal proofs for R2, R3, and Blokhuis upper bound |
| [#8665](https://github.com/google-deepmind/formal-conjectures/pull/8665) | 2026-12-01 12:55 | feat(Wikipedia/LehmerMahlerMeasureProblem): link formal proofs for Smyth and odd-coefficient theorems |
| [#8604](https://github.com/google-deepmind/formal-conjectures/pull/8604) | 2026-12-01 12:56 | feat(Wikipedia/PierceBirkhoff): link Palomar formal proof of pierce_birkhoff_conjecture_dim_two |
| [#8649](https://github.com/google-deepmind/formal-conjectures/pull/8649) | 2026-12-01 13:15 | feat(ErdosProblems/148): link formal proofs for lower and upper bounds |
| [#8667](https://github.com/google-deepmind/formal-conjectures/pull/8667) | 2026-12-01 13:24 | feat(Wikipedia/BorsukConjecture): link formal proof for Lassak's 4D nine-part bound |
| [#8660](https://github.com/google-deepmind/formal-conjectures/pull/8660) | 2026-12-01 13:40 | feat(Wikipedia/HedetniemiConjecture): link formal proofs for Shitov and El-Zahar–Sauer theorems |
| [#8551](https://github.com/google-deepmind/formal-conjectures/pull/8551) | 2026-12-01 14:01 | feat(OpenQuantumProblems/4): formalize catalytic majorization |
| [#8603](https://github.com/google-deepmind/formal-conjectures/pull/8603) | 2026-12-01 23:39 | feat(Arxiv/2208.14736): link Palomar formal proof of zariski_cancellation_problem.variants.dim_two |
| [#8651](https://github.com/google-deepmind/formal-conjectures/pull/8651) | 2026-12-02 00:24 | feat(ErdosProblems/628): link formal proofs for k_5_a_3_b_3 and independence_number_2 |
| [#8662](https://github.com/google-deepmind/formal-conjectures/pull/8662) | 2026-12-02 00:25 | feat(ErdosProblems/118): link formal proof for `erdos_118` and `erdos_118.variants.larson` |
| [#8724](https://github.com/google-deepmind/formal-conjectures/pull/8724) | 2026-12-09 02:04 | feat(Wikipedia/MeanValueProblem): link Palomar formal proof for Tischler real and equal-norm theorems |
| [#8702](https://github.com/google-deepmind/formal-conjectures/pull/8702) | 2026-12-09 02:06 | feat(Other/VCDimConvex): link Palomar formal proof for 3 convex VC/VC_n dimension theorems |
| [#8658](https://github.com/google-deepmind/formal-conjectures/pull/8658) | 2026-12-09 02:13 | feat(Wikipedia/HajosConjecture): link formal proofs for Hajós disproof, Catlin, and Dirac (k <= 4) |
| [#8668](https://github.com/google-deepmind/formal-conjectures/pull/8668) | 2026-12-09 02:13 | chore(SidorenkoConjecture): link Palomar formal proof for 7 solved cases |
| [#8633](https://github.com/google-deepmind/formal-conjectures/pull/8633) | 2026-12-10 15:39 | feat(Wikipedia/Kaplansky): link formal proofs for char-zero direct finiteness and Unit Conjecture disproof |
| [#8552](https://github.com/google-deepmind/formal-conjectures/pull/8552) | 2026-12-15 02:29 | feat(OpenQuantumProblems/38): formalize PPT-squared conjecture and disproof |

</details>
<!-- /live:deepmind -->

## 🔭 Right now

- ⚡ Tuning vLLM's CUDA hot paths (QK-norm, FP8 block quantization, RoPE) on H100 and B200
- 🧮 Formalizing more published results in Lean 4 and registering them on Palomar
- 🤝 Shepherding the PRs above through review

## 🧰 Toolbox

<p>
<img alt="CUDA" src="https://img.shields.io/badge/CUDA-76B900?style=flat-square&logo=nvidia&logoColor=white">
<img alt="PTX / SASS" src="https://img.shields.io/badge/PTX%20%2F%20SASS-1f2937?style=flat-square">
<img alt="Nsight Compute" src="https://img.shields.io/badge/Nsight%20Compute-76B900?style=flat-square&logo=nvidia&logoColor=white">
<img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white">
<img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white">
<img alt="Modal" src="https://img.shields.io/badge/Modal%20%C2%B7%20H100%20%2F%20B200-111827?style=flat-square">
<img alt="Lean 4" src="https://img.shields.io/badge/Lean%204-312e81?style=flat-square">
<img alt="Mathlib" src="https://img.shields.io/badge/Mathlib-5b21b6?style=flat-square">
<img alt="vLLM" src="https://img.shields.io/badge/vLLM-0f172a?style=flat-square">
<img alt="Transformers" src="https://img.shields.io/badge/Transformers-FFD21E?style=flat-square&logo=huggingface&logoColor=black">
<img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white">
</p>

## 📫 Find me

[ORCID 0009-0007-9145-8904](https://orcid.org/0009-0007-9145-8904) · [Palomar registry](https://palomar-registry.org/?q=yooeonwoo) · [GPU MODE](https://www.gpumode.com/leaderboard/541) (handle `wjdrka`) · [Upwork](https://www.upwork.com/freelancers/~01b3d85ce9a9d63d0c)

<div align="center">
<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/yooeonwoo/yooeonwoo/output/snake-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/yooeonwoo/yooeonwoo/output/snake-light.svg">
  <img alt="Contribution graph eaten by a snake" src="https://raw.githubusercontent.com/yooeonwoo/yooeonwoo/output/snake-light.svg" width="100%">
</picture>

<!-- live:updated -->
<sub>Live numbers 2026-12-21 09:45 KST · refreshed every 6 h by <a href=".github/workflows/refresh.yml">a GitHub Action</a> from the GPU MODE, GitHub, Palomar and ORCID public APIs.</sub>
<!-- /live:updated -->

</div>

# Changelog

## v0.3 (2026-12-10)

- **Qwen4 35B-A3B** is the R9700 router's main model (`main-qwen4` in `recipes/router.ini`): MTP draft from
  the model file, its n-gram lookup table kept in system RAM. Hard set 271/309 in 151 s at 120 tok/s,
  research test 42/42, review test 18/19 with thinking on.
- **Qwen4 on the B60 too**, as its default model (`recipes/router-b60.ini`): 12 layers' experts in system RAM,
  about 55 tok/s on code, same quality as on the R9700 in a short check. fast-qwen now loads on demand there.
- **SYCL b13146 on the B60** (was b12613, which can't load Qwen4 and no longer loaded Qwen3.8 27B).
- **llama.cpp b1404** on the R9700 and the 9060 XT (was b1359; Qwen4 needs it). Glimmer and Bolt 7-14%
  faster on the same prompts.
- `recipes/router.ini`: Qwen3.6 27B and Qwen3.8 27B taken off the R9700 router (Qwen3.8 stays on the B60),
  and Recursive Flint, Nemotron Super 49B and GLM-4.7-Flash (taken off on 2026-12-08); all five kept at the
  end, commented out.
- `BENCHMARKS.md`: Qwen4 on the B60 (fit, speed, quality check), b13146 against b12613; Qwen4 and fast-qwen on
  the hard set, the two Qwen 27Bs re-run (245 and 266, against 278 and 256 in October), Qwen4 speed and VRAM,
  new research test and R9700 review test sections, b1404 against b1359.
- `bench/research_test.py` (new): can a model research with a search tool and stick to the sources?
- `bench/review_test.py`: the default writer is `main-qwen4` (was `research-qwen3.6`, no longer on the router);
  usage examples in `code_test.py` and `review_eval.py` name the current models.
- README, `docs/HARDWARE.md`, `docs/LESSONS.md`, `recipes/README.md`, `recipes/router-b60.ini`: the new
  lineup and builds; main-qwen4 and fast-qwen are on both routers, review-qwen3.8 only on the B60.

## v0.2 (2026-11-22)

- **Intel Arc Pro B60 24 GB** added (2026-11-21) as a third card, on PCIe 4.0 x8. It runs a second llama.cpp
  router on port 9704 with the SYCL build b12613: fast-qwen (Qwen3.6 35B-A3B) at start, Qwen3.8 27B as
  code reviewer with its built-in MTP draft.
- `docs/HARDWARE.md`: B60 in the parts, PCIe and power tables, its Level Zero numbering, software, and
  quirks (Gemma 4 crashes past 10-12K tokens, `libumf` needed, no flash attention).
- `BENCHMARKS.md`: B60 speed, MTP, batch sizes, and a 25-sample code review test.
- `recipes/`: `router-b60.ini`, `start-b60.sh`, `systemd/locai-b60.service`, and setup steps.
- `docs/LESSONS.md` additions: drafts built into model files, verdict-only reviews, long-context tests on a new
  backend.
- `bench/review_eval.py`, `bench/review_test.py` and `bench/review_samples.json`: the code review test, with
  its 25 samples; `--check` re-runs them against the hidden checks.
- `scripts/report.sh`: lists Intel cards on the `xe` driver too (VRAM, power limit, real PCIe link), the
  oneAPI runtime and the SYCL llama.cpp build.
- README: how to run the tests on Ubuntu, which blocks the sandbox's user namespaces by default.
- BIOS: factory defaults, nothing changed, also after adding the B60.
- `docs/LESSONS.md`: lessons learned building and testing the server (first version; written after the
  v0.1 tag).

Not yet: the coding sets on the B60.

## v0.1 (2026-11-08)

First version.

- README with the build, photos and a results summary.
- `docs/HARDWARE.md`: parts, PCIe layout (both GPUs PCIe 4.0 x16 to the CPU), memory bandwidth, power,
  quirks (9060 XT SMU hang at boot, reversed HIP order).
- `BENCHMARKS.md`: coding hard and basic sets for 15 model configurations, speed and VRAM, DFlash draft
  sizes, R9700 power limit 250/285/300 W, 9060 XT services. Measured 2026-10-23 to 2026-11-03.
- `recipes/`: llama.cpp router presets, start scripts, systemd units, R9700 power-cap service.
- `bench/code_test.py`: the coding benchmark.
- `scripts/report.sh`: rig report for AMD GPU machines.
- BIOS: the state in effect as seen from Linux (UEFI, Resizable BAR, IOMMU, ASPM, SMT, NPS1, boost,
  C-states).
- Benchmark checks validated against the reference solutions.

Not yet: Qwen3.5 9B speed on the 9060 XT, results from other machines; the system monitor (HUD),
certificates, firewall ports and Docker setup.

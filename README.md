# epyc-amd-intelarc-llm

Local LLM server on a **Huananzhi H12D-8D** with an **AMD EPYC 7402** and two RDNA 4 Radeons: a
**Radeon AI PRO R9700 32 GB** and an **RX 9060 XT 16 GB**, running llama.cpp on ROCm. Since 2026-11-21 an
**Intel Arc Pro B60 24 GB** runs a second router on llama.cpp's SYCL build.
Working configs, measured numbers and the quirks of this board, all from one machine.

![The build: Huananzhi H12D-8D on an open test bench with a Radeon AI PRO R9700 and an RX 9060 XT](images/build-overview.jpg)

## The build

| Part | Model |
|---|---|
| Board | Huananzhi H12D-8D (rev V3.0, BIOS 3.0) |
| CPU | AMD EPYC 7402, 24 cores (SP3) |
| CPU cooler | Dynatron A26 (2U active, heatpipes) |
| RAM | 128 GB: 8 × 16 GB Micron DDR4-2400 RDIMM ECC, all 8 channels |
| GPU 0 | AMD Radeon AI PRO R9700 32 GB, power limit 250 W |
| GPU 1 | AMD Radeon RX 9060 XT 16 GB |
| GPU 2 | Intel Arc Pro B60 24 GB (added 2026-11-21) |
| Storage | Acer Predator GM9 1 TB NVMe (PCIe 5.0 drive, runs at Gen4 here) |
| PSU | ASRock Phantom Gaming PG-1600G, 1600 W, ATX 3.1 |
| Case | open-air stackable test bench |
| Software | Ubuntu 26.04.1, kernel 7.0, llama.cpp ROCm (gfx120X) b1404; SYCL b13146 on the B60 |

Each GPU has its own PCIe 4.0 link to the CPU at the card's full width: x16 for the Radeons, x8 for the B60.
Details, PCIe map and quirks: [docs/HARDWARE.md](docs/HARDWARE.md).

## What runs where

- **R9700 (32 GB):** one llama.cpp router on port 9700 with five models (30-74B), one loaded at a time,
  swapped on demand by model name. Since 2026-12-10 the main model is Qwen4 35B-A3B (about 120 tok/s on code).
- **RX 9060 XT (16 GB):** three small always-on servers: a 9B chat model, an embedding model and a reranker.
- **Arc Pro B60 (24 GB):** a second router on port 9704: Qwen4 35B-A3B (loaded at start, about 55 tok/s
  with part of its experts in system RAM) and Qwen3.6 35B-A3B, both also on the R9700 under the same names,
  so a client picks the card by port; and Qwen3.8 27B as code reviewer (29 tok/s with its built-in MTP draft;
  only on the B60 since 2026-12-10).

Scripts, presets and systemd units: [recipes/](recipes/).

## Results

Hard coding set: 7 Python tasks × 3 attempts, 309 hidden checks, run in a sandbox. Everything on the R9700.

| Model | Quant | Checks passed | Fully solved | Gen tok/s |
|---|---|---|---|---|
| Meta Muse-Glimmer 30B | UD-Q4_K_XL | 302/309 (97.7%) | 19/21 | 31.7 (62 with DFlash) |
| Recursive Flint 40B-A2.5B | UD-Q4_K_XL | 299/309 (96.8%) | 19/21 | 73.7 |
| Qwen3.6 27B | UD-Q4_K_XL | 278/309 (90.0%) | 14/21 | 27.8 |
| **Qwen4 35B-A3B** + MTP (12-10) | UD-Q4_K_XL | 271/309 (87.7%) | 15/21 | 119.7 |
| Qwen3.6 35B-A3B (12-10) | UD-Q4_K_XL | 269/309 (87.1%) | 12/21 | 76.7 |
| Nemotron 3.5 Bolt 74B-A9B "24GB" + DFlash | NVIDIA 2-bit | 259/309 (83.8%) | 19/21 | 100.2 |
| Qwen3.8 27B | UD-Q4_K_XL | 256/309 (82.8%) | 15/21 | 27.9 |
| Nemotron 3.5 Lightning 30B-A3B | UD-Q4_K_XL | 178/309 (57.6%) | 5/21 | 107.2 |

The Qwen 27B rows are from October 23; re-run on December 10 (newer llama.cpp build) they scored 245
(Qwen3.6) and 266 (Qwen3.8), so compare models measured on the same day. Also measured:

- **DFlash speculative decoding** doubles Glimmer's speed (31 → 60 tok/s), at the cost of longer answers
  that now and then don't finish.
- **R9700 at 250 W instead of 300 W:** −3.5% prompt speed, −1% generation, peak junction 6 °C lower.
- **120B MoE models** run with experts in system RAM at 6-13 tok/s.
- **Qwen4 35B-A3B** took the hard set in 151 s (the 27Bs: 504-758 s), scored 42/42 on a research test with a
  search tool, and as a reviewer caught 7/7 bugs with no false alarms when allowed to think.
- **llama.cpp b1404** made Glimmer and Bolt 7-14% faster than b1359.
- **Arc Pro B60:** Qwen4 35B-A3B at about 55 tok/s on code with 12 layers' experts in RAM (R9700: 117),
  same results as the R9700 on a quality check. Qwen3.6 35B-A3B at 53.7 tok/s (R9700: 65). As a code
  reviewer, Qwen3.8 27B flagged all 12 buggy samples out of 25, at 29.4 tok/s with MTP against 15.7 without.

Full tables, method and caveats: **[BENCHMARKS.md](BENCHMARKS.md)**.

## Repository

| Path | What |
|---|---|
| [`BENCHMARKS.md`](BENCHMARKS.md) | every measured result |
| [`docs/HARDWARE.md`](docs/HARDWARE.md) | parts, PCIe layout, memory, power, BIOS, quirks |
| [`docs/LESSONS.md`](docs/LESSONS.md) | lessons learned: fitting models, running the router, benchmarking |
| [`recipes/`](recipes/) | llama.cpp router presets (R9700 and B60), start scripts, systemd units, R9700 power cap |
| [`bench/code_test.py`](bench/code_test.py) | the coding benchmark (Python stdlib only) |
| [`bench/review_eval.py`](bench/review_eval.py), [`review_test.py`](bench/review_test.py) | the code review test: can a model spot buggy code? ([samples](bench/review_samples.json)) |
| [`bench/research_test.py`](bench/research_test.py) | the research test: search with a tool, stick to the sources, don't invent |
| [`scripts/report.sh`](scripts/report.sh) | prints a rig report for a machine with AMD and Intel GPUs |

## Run the benchmark on your machine

```bash
python3 bench/code_test.py --validate                     # check the tests themselves
python3 bench/code_test.py --url http://localhost:8080 --key-file ~/key.txt \
        --models <your-model> --set hard --repeat 3 --thinking --max-tokens 32000
python3 bench/review_eval.py --check                       # check the 25 review samples
python3 bench/review_eval.py --url http://localhost:8080 --key-file ~/key.txt --model <your-model> --out review.json
python3 bench/research_test.py --url http://localhost:8080 --key-file ~/key.txt --models <your-model>
bash scripts/report.sh > my-rig.md                         # hardware and software summary
```

The coding and review tests run model-written code with no network through `unshare -rn`, as your own user
(never with sudo: the code would run as root). If every check fails with `unshare: write failed
/proc/self/uid_map: Operation not permitted`, the system blocks unprivileged user namespaces. Ubuntu does by
default; allow them for the run and switch the protection back on afterwards:

```bash
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
python3 bench/code_test.py --validate
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=1
```

A reboot also switches it back on. Containers and some sandboxed apps block namespaces in other ways.

## License

[MIT](LICENSE). Model files are not included; each model has its own license.

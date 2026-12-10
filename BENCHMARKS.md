# Benchmarks

Every number measured on this one machine: Huananzhi H12D-8D, EPYC 7402, 128 GB DDR4-2400 (8 channels),
Radeon AI PRO R9700 32 GB, Ubuntu 26.04, kernel 7.0, llama.cpp ROCm builds from
[lemonade-sdk/llamacpp-rocm](https://github.com/lemonade-sdk/llamacpp-rocm) (gfx120X).
All router models ran on the **R9700**, one at a time, from October 23 to November 3 and on December 10, 2026,
except the [Intel Arc Pro B60](#intel-arc-pro-b60) section (SYCL builds b12613, November 21-22, and b13146,
December 10).

- [Coding: hard set](#coding-hard-set): how often each model writes correct code, and how fast
- [Coding: basic set](#coding-basic-set)
- [Research test](#research-test): web search with fixed results, sticking to the sources
- [Code review test](#code-review-test): one model writes, every model reviews
- [Speed and VRAM](#speed-and-vram)
- [Speculative decoding (DFlash)](#speculative-decoding-dflash)
- [R9700 power limit](#r9700-power-limit)
- [RX 9060 XT services](#rx-9060-xt-services)
- [llama.cpp b1404 against b1359](#llamacpp-b1404-against-b1359)
- [Intel Arc Pro B60](#intel-arc-pro-b60): Qwen4 on 24 GB, speed, MTP, batch size, a code-review test

## How the coding tests work

[`bench/code_test.py`](bench/code_test.py) gives every model the same Python tasks, takes the code out of
its reply and runs it against hidden checks in a sandbox (no network, 1 GB memory, time limits). Stdlib only.

- **Hard set:** 7 tasks (`eval_expr`, `parse_csv_line`, `semver_compare`, `keys_maze`, `lfu_cache`,
  `diff_lines`, `fix_spiral`), **3 attempts each** = 21 answers, **309 checks**.
- **Basic set:** 6 easier tasks, 1 attempt each, 67 checks.
- The checks themselves are tested: `python3 bench/code_test.py --validate --set all` runs each task's
  reference solution (all 13 pass every check) and an empty answer (passes none).
- **Checks** = checks passed out of all checks. **Solved** = answers that passed every check.
  **Cut off** = answers that hit the token limit before finishing (they score what they got, usually 0).
  An answer with no code, or code that fails to run (syntax or import error), scores 0.
- Sampling is each model's own (from [`recipes/router.ini`](recipes/router.ini)) unless noted.
- "Thinking off" means the request asked the model not to reason first; models that always reason
  (Glimmer) reason anyway.

```bash
python3 bench/code_test.py --set hard --repeat 3 --models main-qwen4 --thinking --max-tokens 32000
```

## Coding: hard set

7 tasks × 3 attempts, 309 checks. Sorted by checks passed.

| Model | Size / quant | Thinking | Checks | Solved | Cut off | Time | Gen tok/s | Date | llama.cpp |
|---|---|---|---|---|---|---|---|---|---|
| Meta Muse-Glimmer 30B ⁴ | dense, UD-Q4_K_XL | always | **302/309 (97.7%)** | 19/21 | 0 | 4,146 s | 31.7 | 10-23 | b1350 |
| Recursive Flint 40B-A2.5B | MoE, UD-Q4_K_XL | on | **299/309 (96.8%)** | 19/21 | 0 | 1,828 s | 73.7 | 10-31 | b1359 |
| Meta Muse-Glimmer 30B | dense, UD-Q6_K_XL | always | 299/309 (96.8%) | 16/21 | 0 | 6,336 s | 21.4 | 10-27 | b1350 |
| Qwen3.6 27B | dense, UD-Q6_K_XL | off | 283/309 (91.6%) | 15/21 | 0 | 959 s | 20.8 | 10-27 | b1350 |
| Qwen3.6 27B | dense, UD-Q4_K_XL | off | 278/309 (90.0%) | 14/21 | 0 | 747 s | 27.8 | 10-23 | b1350 |
| Nemotron 3.5 Super VL 120B-A12B ¹ ³ | MoE, experts in RAM | off | 276/309 (89.3%) | 13/21 | 0 | 2,275 s | 6.0 | 10-27 | b1350 |
| **Qwen4 35B-A3B + MTP 2** | MoE, UD-Q4_K_XL | off | 271/309 (87.7%) | 15/21 | 0 | **151 s** | **119.7** | 12-10 | b1404 |
| Qwen3.6 35B-A3B (fast-qwen) ³ | MoE, UD-Q4_K_XL | off | 269/309 (87.1%) | 12/21 | 0 | 319 s | 76.7 | 12-10 | b1404 |
| Qwen3.8 27B | dense, UD-Q6_K_XL | off | 267/309 (86.4%) | 12/21 | 0 | 705 s | 21.1 | 10-27 | b1350 |
| Qwen3.8 27B ⁵ | dense, UD-Q4_K_XL | off | 266/309 (86.1%) | 12/21 | 0 | 504 s | 30.3 | 12-10 | b1404 |
| Muse-Glimmer 30B + DFlash 15 ² | dense, UD-Q4_K_XL | always | 264/309 (85.4%) | 16/21 | 2 | 2,604 s | 62.3 | 10-30 | b1350 |
| Nemotron 3.5 Bolt 74B-A9B "24GB" + DFlash 6 | MoE, NVIDIA 2-bit | on | 259/309 (83.8%) | 19/21 | 2 | 2,461 s | 100.2 | 11-01 | b1359 |
| Qwen3.8 27B ³ | dense, UD-Q4_K_XL | off | 256/309 (82.8%) | 15/21 | 0 | 646 s | 27.9 | 10-23 | b1350 |
| Qwen3.6 27B ³ ⁵ | dense, UD-Q4_K_XL | off | 245/309 (79.3%) | 16/21 | 0 | 758 s | 30.1 | 12-10 | b1404 |
| Poolside Laguna XS 2.1 33B-A3B | MoE, Q4_K_M | off | 242/309 (78.3%) | 6/21 | 2 | 290 s | 99.6 | 10-27 | b1350 |
| Poolside Laguna S 2.1 118B-A8B ¹ ³ | MoE, experts in RAM | off | 241/309 (78.0%) | 10/21 | 1 | 1,600 s | 13.2 | 10-27 | b1350 |
| Nemotron 3.5 Bolt 74B-A9B ¹ | MoE, UD-Q4_K_XL, experts in RAM | off | 233/309 (75.4%) | 10/21 | 0 | 823 s | 19.1 | 10-27 | b1350 |
| Ornith 1.5 122B ¹ (temp 0.2) | MoE, experts in RAM | off | 204/309 (66.0%) | 6/21 | 0 | 970 s | 11.5 | 10-27 | b1350 |
| Nemotron 3.5 Lightning 30B-A3B ³ | MoE, UD-Q4_K_XL | off | 178/309 (57.6%) | 5/21 | 0 | 179 s | 107.2 | 10-27 | b1350 |

¹ Too big for 32 GB: expert weights partly in system RAM (`n-cpu-moe`), so generation speed is limited by
the 8-channel DDR4-2400 (about 154 GB/s in theory).

² Same model as the top row with a DFlash draft, answers limited to 16,000 tokens. Answers ran about a
third longer with the draft, and two were cut off. A 32,000-token limit helps but does not fix it; see
[DFlash](#speculative-decoding-dflash).

³ Includes answers scored 0 because the code did not run (syntax or import error) or the reply had no code:
Qwen3.8 1, Nemotron Super 1, Laguna S 1, Lightning 2; on December 10 Qwen3.6 35B-A3B 1 and Qwen3.6 27B 2
(all `eval_expr`).

⁴ On October 23 the prompt did not yet say "use only the Python standard library", and all three of Glimmer's
`diff_lines` answers imported `numpy`, which the sandbox lacks. That line was added to the prompt and those three
answers re-run (22/27); the other 18 are from the first run. Without the re-run: 280/309. Every run from
October 27 on used the new prompt; the Qwen 27B rows of October 23 did not, but they did not use `numpy`.

⁵ Re-run on December 10 next to Qwen4: same tasks, sampling and thinking setting as the October 23 rows, but
llama.cpp b1404 instead of b1350 and the prompt that says "use only the Python standard library" (⁴).
Qwen3.6 27B went from 278 to 245, mostly on `eval_expr` (65/75 → 25/75, two of its answers didn't run);
Qwen3.8 27B went from 256 to 266, mostly on `parse_csv_line` (34/51 → 49/51). Scores can move this much
(up to 33 checks, 11%) between runs; compare models measured on the same day rather than across dates.

**What it shows**

- **Qwen4 35B-A3B was the best of the four Qwens run on December 10 and by far the fastest:** 271/309 in
  151 s, at 120 tok/s with its built-in MTP draft. The two Qwen 27Bs took 504-758 s that day for 245-266.
- **Flint scores like Glimmer in less than half the time.** Same 19/21 solved; 1,828 s against about 4,150 s.
- **6-bit quants gave no clear gain** over 4-bit for Glimmer, Qwen3.6 and Qwen3.8, at 25-33% lower speed.
- **Bolt "24GB" solves 19/21 at 100 tok/s** but sometimes loops on an edge-case checklist until the token
  limit (`eval_expr`). A reasoning budget fixes it: with `reasoning-budget 24000`, 4 of 4 `eval_expr`
  attempts finished (95/100 checks), against 1 of 2 with a 64,000-token limit and no budget.
- **Models with experts in RAM** work (120B on a 32 GB card) but run at 6-19 tok/s.

## Coding: basic set

6 tasks, 1 attempt each, 67 checks. 2026-10-23, llama.cpp b1350.

| Model | Thinking off | Time | Thinking on | Time |
|---|---|---|---|---|
| Meta Muse-Glimmer 30B | 67/67 | 404 s | 67/67 | 431 s |
| Qwen3.6 27B | 67/67 | 96 s | 67/67 | 874 s |
| Qwen3.8 27B | 67/67 | 84 s | 53/67 (1 cut off) | 1,292 s |
| Qwen3.6 35B-A3B | 64/67 | 44 s | 67/67 | 595 s |
| Devstral Small 2 24B | 63/67 | 47 s | 65/67 | 48 s |

The basic set is too easy to separate the good models; the hard set does.

## Research test

[`bench/research_test.py`](bench/research_test.py): 6 questions about made-up companies (so no model can
answer from memory), each with a `web_search` tool. The script answers every search with the same fixed
results; the final answer is scored by checks: the right number, no invented numbers, saying when something
isn't in the sources, preferring the newer or official source when two disagree, a small calculation.
3 attempts each = 18 answers, 42 checks. **Tool** = first reply was a valid `web_search` call.
Thinking on (each model's default), 2026-12-10, llama.cpp b1404, R9700.

| Model | Checks | Solved | Tool | Time |
|---|---|---|---|---|
| **Qwen4 35B-A3B + MTP** | **42/42** | **18/18** | 18/18 | **81 s** |
| Qwen3.8 27B | 41/42 | 17/18 | 18/18 | 214 s |
| Qwen3.6 35B-A3B (fast-qwen) | 38/42 | 15/18 | 17/18 | 166 s |
| Qwen3.6 27B | 38/42 | 16/18 | 18/18 | 411 s |

The usual failure is the missing fact: asked for a dividend yield the sources don't give, Qwen3.6 27B
once answered "0%" (invented) and Qwen3.8 once hedged "would effectively be 0%". Both Qwen3.6 models once
kept calling `web_search` for 4 rounds without answering, and fast-qwen once answered from memory without
searching.

## Code review test

[`bench/review_test.py`](bench/review_test.py): one model writes code for each task of the hard and basic
sets, the hidden checks decide whether it is right, and every model reviews it (task and code, no tests)
and must end with `VERDICT: PASS` or `VERDICT: FAIL`. `--seeded` adds a planted-bug version of each basic
task, so a reviewer that always says PASS can't look perfect. December 10, b1404, R9700: Qwen3.6 27B wrote
13 samples (12 correct, 1 buggy) plus 6 planted bugs = **19 samples, 7 buggy**.
(The 25-sample [B60 review test](#code-review-test-b60) below uses fixed samples instead.)

| Reviewer | Thinking | Right | Bugs caught | False alarms | No verdict | Time |
|---|---|---|---|---|---|---|
| Qwen3.6 35B-A3B (fast-qwen) | on | **19/19** | 7/7 | 0/12 | 0 | 1,017 s |
| Qwen4 35B-A3B + MTP | on | 18/19 | 7/7 | 0/12 | 1 | 883 s |
| Qwen3.6 35B-A3B (fast-qwen) | off | 18/19 | 7/7 | 1/12 | 0 | 236 s |
| Qwen3.6 27B | off | 18/19 | 7/7 | 1/12 | 0 | 634 s |
| Qwen3.8 27B | off | 18/19 | 7/7 | 1/12 | 0 | 1,098 s |
| Qwen4 35B-A3B + MTP | off | 16/19 | 6/7 | 2/12 | 0 | **89 s** |

With thinking off Qwen4 was by far the fastest but the least accurate (it missed one bug and flagged two
correct samples); with thinking on it caught every bug with no false alarms, and its one miss was a reply
that ended without a verdict. So for reviews, leave Qwen4's thinking on.

## Speed and VRAM

Single request on the R9700: load checks when each model was added, or the average over a coding run.
"Prompt" is prompt processing. Empty cells were not measured.

| Model | Quant | Context | VRAM used | Gen tok/s | Prompt tok/s |
|---|---|---|---|---|---|
| Nemotron 3.5 Lightning 30B-A3B | UD-Q4_K_XL | 49,152 | 24.2 GB | 110 | 3,600 |
| Poolside Laguna XS 2.1 33B-A3B | Q4_K_M | 49,152 | 22.1 GB | 105 | 2,800 |
| Qwen4 35B-A3B + MTP 2 (b1404) | UD-Q4_K_XL, lookup table in RAM | 49,152 | 27.3 GB | 91 prose / 117 code | 2,422 (10K-token prompt) |
| Nemotron 3.5 Bolt 74B-A9B "24GB" + DFlash | NVIDIA 2-bit | 131,072 | 30.1 GB | 74 prose / 122 code | |
| Recursive Flint 40B-A2.5B | UD-Q4_K_XL | 65,536 | 26.2 GB | 74 | |
| Muse-Glimmer 30B + DFlash 15 (300 W) | UD-Q4_K_XL | 49,152 | | 67.6 | 1,044 (9.7K-token prompt) |
| Qwen4 35B-A3B, no draft (b1404) | same | 49,152 | 26.0 GB | 67 | |
| Qwen3.6 35B-A3B | UD-Q4_K_XL | 49,152 | | 65 | |
| Muse-Glimmer 30B, no draft | UD-Q4_K_XL | 49,152 | | 31.6 | |
| Qwen3.6 / Qwen3.8 27B | UD-Q4_K_XL | 49,152 | | 28 | |
| Nemotron Super 49B v1.5 | UD-Q3_K_XL, KV q8_0 | 32,768 | 27.1 GB | 21.7 | |
| Muse-Glimmer 30B | UD-Q6_K_XL | 49,152 | 25.3 GB | 21.7 | |
| Qwen3.6 27B / Qwen3.8 27B | UD-Q6_K_XL | 49,152 | 27.6 / 27.1 GB | 21.2 / 21.6 | |
| Nemotron 3.5 Bolt 74B-A9B ¹ | UD-Q4_K_XL, n-cpu-moe 52 | 49,152 | 29.3 GB | 19.4 | 538 |
| Poolside Laguna S 2.1 118B-A8B ¹ | UD-Q4_K_XL, n-cpu-moe 32 | 49,152 | 30.5 GB | 13.4 | 372 |
| Ornith 1.5 122B ¹ | UD-Q4_K_XL, n-cpu-moe 33 | 49,152 | | 11.3 | 293 |
| Nemotron 3.5 Super VL 120B-A12B ¹ | n-cpu-moe 72 | 49,152 | 27.5 GB | 6.1 | 234 (39K-token prompt) |

¹ Experts partly in system RAM.

## Speculative decoding (DFlash)

Muse-Glimmer 30B with Meta's 1.6 GB DFlash drafter, tasks `eval_expr` + `lfu_cache`, 2026-10-30:

| Draft tokens per step | Checks | Time | Gen tok/s |
|---|---|---|---|
| none | 34/34 | 676 s | 31.2 |
| 3 (default) | 34/34 | 360 s | 47.8 |
| 8 | 33/34 | 277 s | 58.8 |
| 15 | 34/34 | 247 s | **59.7** |

About **1.9x faster** at 15. But answers with the draft ran about a third longer, and some never finish.
With a 32,000-token limit (`diff_lines` + `eval_expr`, 3 attempts each, 2026-10-30):

| | Checks | Cut off | Time | Gen tok/s |
|---|---|---|---|---|
| no draft | 100/102 | 0 of 6 | 1,892 s | 31.5 |
| DFlash 15 | 91/102 | 1 of 6 | 1,584 s | 59.7 |

So the draft doubles the speed but costs some reliability on long reasoning; this build keeps it on for
everyday use and sends a large `max_tokens`.

**Measuring tip:** with a draft model, generation speed depends on how many drafted tokens are accepted,
which depends on the exact text. Giving each run a different prompt prefix made generation speed swing
between 56 and 88 tok/s. Send the identical prompt each run (`cache_prompt: false`) and compare draft acceptance.

## R9700 power limit

Same 9,691-token prompt and 512-token answer, Muse-Glimmer 30B + DFlash, greedy, 3 runs per limit,
2026-11-03:

| Limit | Prompt tok/s | Gen tok/s | Avg power (prompt / gen) | Peak junction |
|---|---|---|---|---|
| 300 W (default) | 1,044 | 67.6 | 245 / 275 W | 91 °C |
| 285 W | 1,036 (−0.8%) | 67.6 | 231 / 277 W | 89 °C |
| 250 W | 1,007 (−3.5%) | 66.9 (−1.0%) | 207 / 248 W | 85 °C |

**250 W costs about 3.5% prompt speed and 1% generation speed, for 10-15% less power and a 6 °C lower peak junction temperature.**
This build runs at 250 W ([`recipes/power-cap/`](recipes/power-cap/)). The card accepts 210-300 W.
Dense models that keep the GPU busier may lose more; measure your own.

## RX 9060 XT services

The 16 GB card runs the small always-on services, measured 2026-10-27:

| Service | Model | VRAM | Result |
|---|---|---|---|
| Embeddings (port 9702) | Qwen3-Embedding-4B Q8_0 | about 5.2 GB | 32 chunks of ~380 tokens in 3.1 s, 2,560-dim vectors |
| Reranker (port 9703) | Qwen3-Reranker-0.6B Q8_0 | about 1.4 GB | 30 documents reranked in 0.8 s |
| Quick chat (port 9701) | Qwen3.5 9B UD-Q4_K_XL | | not benchmarked yet |

## llama.cpp b1404 against b1359

The router moved from b1359 to b1404 on 2026-12-10 (Qwen4 needs it). Same prompts on both builds,
temperature 0, 3,000-token limit, on spare test routers, R9700:

| Model | Prompt | b1359 | b1404 |
|---|---|---|---|
| Muse-Glimmer 30B + DFlash 15 | code | 78.7 tok/s | 85.0 tok/s (+8%) |
| Muse-Glimmer 30B + DFlash 15 | prose | 54.6 tok/s | 62.2 tok/s (+14%) |
| Nemotron 3.5 Bolt 74B-A9B "24GB" + DFlash 6 | code | 125.5 tok/s | 134.1 tok/s (+7%) |
| Nemotron 3.5 Bolt 74B-A9B "24GB" + DFlash 6 | prose | 87.1 tok/s | 96.6 tok/s (+11%) |

Every model on the router, the 9060 XT services and a tool call passed a check after the switch.

## Intel Arc Pro B60

24 GB, PCIe 4.0 x8, 200 W limit, memory bandwidth 456 GB/s. Its own router on port 9704
([`recipes/router-b60.ini`](recipes/router-b60.ini)). Measured 2026-11-21 and 22 on llama.cpp SYCL build b12613,
and on 2026-12-10 on b13146 (Qwen4 needs it), on a spare test router before the switch.
Only a short quality check of the coding and research tests has been run on it (below).

### Qwen4 35B-A3B on the B60

Same model file and settings as on the R9700, but its 24.7 GB GPU part doesn't fit: the experts of some
layers stay in system RAM (`n-cpu-moe`), on top of the 11.5 GB lookup table that stays in RAM on both cards.
Short prompts (a code task and a prose task), thinking off, b13146, 2026-12-10:

| Setup | VRAM free | Code tok/s | Prose tok/s | Prompt tok/s at 40K tokens | Notes |
|---|---|---|---|---|---|
| `n-cpu-moe 8` + MTP 2 | 0 MB | 63.1 | 51.3 | 982 | failed to allocate the vision buffer: too tight |
| `n-cpu-moe 10` + MTP 2 | 0.5 GB | 54.1 | 51.2 | 946 | |
| **`n-cpu-moe 12` + MTP 2** | **1.6-1.7 GB** | 54.6 | 44.5 | 908 | **the preset** |
| `n-cpu-moe 8`, no draft | 1.0 GB | 41.0 | 39.4 | 1,009 | |
| R9700, all in VRAM + MTP 2 (b1404) | 5 GB | 117 | 91 | | for comparison |

- **About half the R9700's speed.** With MTP, code ran at 54-69 tok/s across these runs and the quality check.
- **Every setup read the test image right and found a needle in 15.6K- and 40K-token prompts.** No card
  errors in the kernel log, also at 40K tokens.
- **First load after a reboot: 330 s,** reading 36 GB from disk; later loads 14 s.
- **Same quality as the R9700**, as it should be with the same file: research test 14/14 (1 attempt, 73 s).
  Hard set, 1 attempt: 79/103, 5/7 solved, 76 s at 63 tok/s. The gap was `eval_expr` (9/25) and
  `keys_maze` (5/13), so both were re-run 3 times: `eval_expr` 22, 8, 22 /25 (R9700: 22, 3, 22) and
  `keys_maze` 13/13 every time on both cards. The first run was a bad draw.

### b13146 against b12613

- **Qwen3.8 27B stopped loading on b12613** by December 10, with the same preset that worked in November:
  the vision buffer came up 248 MiB short (twice, on an empty card). On b13146 it loads with about 1.2 GB free.
- **fast-qwen:** 56-58 tok/s on short answers on b13146, against 53.7 on b12613 in November (not the same
  prompts).
- **Image test:** fast-qwen and Qwen3.8 misread the test image on b13146, and fast-qwen also on b12613 with the
  same image, so it is not the new build; Qwen4 read it right every time.

### Speed (November, b12613)

| Model | Setup | VRAM free | Gen tok/s | Same model on the R9700 |
|---|---|---|---|---|
| Qwen3.6 35B-A3B (fast-qwen) | UD-Q4_K_XL, ctx 49,152, `n-cpu-moe 4` | 2.4 GB | 53.7 | 65 (all in VRAM) |
| Qwen3.8 27B + MTP | UD-Q4_K_XL, ctx 49,152, vision file | 0.02-0.25 GB | 29.4 on reviews, 22-24 on short answers | 27.9 (no draft) |
| Qwen3.8 27B, no draft | same | | 15.7 on reviews | 27.9 |

- **fast-qwen doesn't fit whole:** the 22.4 GB file plus context needs the experts of 4 of its 40 layers in
  system RAM. With 2 layers it was no faster and left 1.4 GB free.
- **A dense 27B is limited by the card's memory bandwidth** (456 GB/s): 15.7 tok/s without a draft.
  Qwen3.8's file carries its own next-token (MTP) layer; `spec-type = draft-mtp` uses it as a draft for free
  and nearly doubles generation. Qwen3.6 27B, fast-qwen and Gemma 4 have no MTP layer. An n-gram draft only
  helps when the answer copies the prompt, so it gave nothing on reviews.
- **Prompt batch size** (Qwen3.8, 4,096-token prompt): `-ub 512` 612 tok/s, `-ub 1024` 776, `-ub 2048` 870.
  2048 ran out of memory on an image request with the vision file and MTP loaded, so the preset uses 1024.
- **Long prompts:** both Qwens answered a 44,574-token prompt (prompt speed: Qwen3.8 630 tok/s, fast-qwen
  1,499 tok/s), and both passed an image test.
- **Model swap:** 12-15 s on the live service.

### Code review test (B60)

25 Python samples with known answers from the hard and basic sets: 12 have a bug (6 planted in reference
solutions, 6 wrong answers models wrote in the hard set) and 13 are correct (6 reference solutions, 7 correct
model answers); the hidden checks decide which is which. The model reads each one
and answers PASS or FAIL. Thinking off, one attempt per sample.
Script: [`bench/review_eval.py`](bench/review_eval.py), samples in [`bench/review_samples.json`](bench/review_samples.json)
(`--check` re-runs them against the hidden checks: 12 buggy, 13 correct).

| Model | Right | Bugs caught | False alarms | Time |
|---|---|---|---|---|
| Qwen3.8 27B + MTP | **23/25** | **12/12** | 2/13 | 1,262 s |
| Qwen3.6 27B | 23/25 | 10/12 | 0/13 | 1,339 s |
| Qwen3.8 27B, no draft | 22/25 | 12/12 | 3/13 | 3,030 s |
| Gemma 4 31B (ctx 16,384, no vision file; before it was taken off the B60) | 22/25 | 9/12 | 0/13 | 638 s |

Qwen3.8 caught every bug with and without the draft; with MTP it took less than half the time, so it is the B60's
reviewer. GLM-4.7-Flash 30B-A3B did badly and was stopped after 18 samples. Asking for a short verdict-only
review made the reviews much faster (Qwen3.8: 56 s for all 25) but cost accuracy: Qwen3.8 18/25, Qwen3.6 14/25.

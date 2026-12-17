> English translation for readers. The Chinese file codebook_v2.1.md (sha256 5f0847412d3cbd2b4a70b5bb3b26cb87e1181804fa241c31dbb0d10c89147ab2) is the frozen version that the models received; if the two differ, the Chinese file governs.

# Codebook v2.1 (draft, to be frozen as prereg-v5 after review by the advisor)

> v2.1 (2026-10-29) builds on v2.0 and adds decision rules M-g to M-j according to the cases in which the two models disagreed on the 80 pilot-run items. M-j (memory optimization) was made a separate category by decision of the advisor on 2026-10-29.

> This codebook is used by coders and also serves as the instructions for model labeling; both use the same codebook.
> Basis: `plan/plan_memory_bugs_20261028.html` (approved by the advisor on 2026-10-28). The object of study is memory bugs in RL post-training frameworks.
> When labeling, read only the text file of each bug; do not open GitHub links and do not guess information outside the record.
> Dimension 1 is labeled for every candidate bug; dimensions 2 to 8 and dimension 10 are labeled only for bugs judged as "memory bug" in dimension 1; dimension 9 is labeled when dimension 1 is judged as "memory bug" or "configuration or capacity problem". When the judgment is "memory optimization", fill in dimension 1 only. Dimensions that need not be labeled are filled with "not applicable", and multi-choice dimensions are filled with an empty list.

## 0. Unit of labeling

- A bug may contain one issue and one or more pull requests, and may also come with items outside the candidate set that closed it or were closed by it. Judge them together as one problem.
- If the record contains several unrelated problems, label according to the problem that the report mainly discusses.

## 1. Dimension 1: Category (single choice)

| Value | Definition |
|---|---|
| Memory bug | An error exists in the software that makes the request, holding, retention, or release of GPU memory, host memory, pinned memory, inter-process shared memory, or KV cache go wrong. The consequence is exhaustion of GPU memory or memory, continuously growing memory, fragmentation, peak usage beyond what is necessary, or slowdowns and hangs caused by these problems. The error may lie in the code, or in a default configuration or memory estimate, i.e., a user who uses the software normally according to the documentation still runs into the problem. |
| Configuration or capacity problem | The reported phenomenon is insufficient memory or excessive usage, but the software itself has no error. The problem comes from the user's configuration (batch size, sequence length, degree of parallelism, GPU memory utilization parameter, etc.), insufficient hardware capacity, or a model that simply does not fit. The maintainer or the reporter confirms that it works normally after lowering the configuration or switching to larger hardware, and no one points out an error in the software. |
| Unrelated to memory | The record mentions memory, but the reported problem itself is not a memory problem. Examples: a numerical error accompanied by GPU memory information, a feature request, a documentation problem; or a memory-safety error, i.e., illegal memory access, segmentation fault, out-of-bounds read or write (per Decision 1 of 2026-10-28, such errors are only counted, and when labeling, write "memory safety" in the reason). |
| Memory optimization | The existing code works normally, no one in the record reports a failure, abnormal usage, or version regression, and the change is only meant to reduce memory usage, improve efficiency, or support larger models. See decision rule M-j. |
| Unknown | The record does not contain enough information to distinguish a memory bug from a configuration or capacity problem, and the comments and pull requests do not add information either. |

**Decision rules.** All examples are fictitious.

- **M-a The fix is the evidence.** If the merged or proposed fix changes framework code or a default configuration and thereby reduces memory usage or removes the exhaustion, judge "memory bug". Example: the report says OOM at batch size 8, and the pull request changes the full-parameter gathering during synchronization into chunked gathering; judge "memory bug".
- **M-b Resolved only by tuning parameters.** If the only solution in the discussion is that the user lowers the batch size, sequence length, or GPU memory utilization, or enables an existing offloading option, and no one points out that the framework's estimate or default value is wrong, judge "configuration or capacity problem". Example: full-parameter training of a 7B model on a 24 GB GPU runs OOM, the maintainer suggests enabling parameter offloading, and the reporter confirms that it works and closes the issue; judge "configuration or capacity problem".
- **M-c Wrong default value or estimate.** The user still runs OOM with the configuration recommended by the documentation or with the default configuration, and the maintainer admits that the default value or the memory estimate is wrong; judge "memory bug". Example: after the engine starts with the default GPU memory utilization, the trainer on the same GPU runs OOM, and the maintainer confirms that the engine does not subtract the trainer's usage in colocated mode; judge "memory bug".
- **M-d Regression relative to normal behavior.** The report points out that a new version uses more memory than an old version under the same configuration, or starts to run OOM, and someone confirms it; judge "memory bug". If it is only suspected and no one confirms it, judge "unknown".
- **M-e Unmerged code.** A problem that exists only during the development of some pull request and is fixed before the merge does not count as a bug of the project; judge "unrelated to memory".
- **M-f New feature request.** A request to add a new memory-saving feature (for example, "please support some kind of offloading"), while the existing features have no error; judge "unrelated to memory".
- **M-g Observation is evidence.** If the reporter gives at least one concrete observation that changes over time or count (numbers at two or more time points, a textual description of comparison screenshots, a curve), or gives a concrete usage number that exceeds expectations, judge "memory bug" even if the maintainer has not confirmed it. If the report only says "leak" or "usage too high" without any concrete observation, judge "unknown". Example: the report says "20 GB at startup, 35 GB after running for 5 minutes, and it keeps rising afterwards", and the maintainer has not replied; judge "memory bug".
- **M-h Configuration problem confirmed by the reporter.** The reporter confirms on their own that the problem disappears after lowering the batch size or sequence length or enabling offloading, and no one in the record points out an error in the framework code, default value, or memory estimate; judge "configuration or capacity problem". Confirmation by the maintainer is not required.
- **M-i Not reproduced on a newer version.** The reporter gives a concrete observation on some version, and later someone fails to reproduce it on a newer version; still judge "memory bug", and write "not reproduced on a newer version" in the rationale. If someone points out that the reporter's environment or configuration is the cause, handle it by M-b or M-h.
- **M-j Memory optimization.** The existing code works normally, no one in the record reports a failure, abnormal usage, or regression, and the change is motivated only by improving efficiency, lowering the peak, or supporting larger models; judge "memory optimization". As long as someone in the record reports a failure, abnormal usage, or regression caused by the existing code, judge "memory bug". Example: the pull request says "load weights tensor by tensor to lower peak GPU memory" and does not cite any OOM report; judge "memory optimization"; the same change citing an issue "OOM when loading a 70B model"; judge "memory bug".

## 2. Dimension 2: Memory type (multiple choice)

Values: GPU memory; host memory; pinned memory; inter-process shared memory; KV cache; not stated.

- The KV cache resides in GPU memory. When the problem concerns the size, allocation, or reclamation of the KV cache, select "KV cache" and also select "GPU memory".
- Host memory includes the resident memory of processes (RSS) and the Ray object store.

## 3. Dimension 3: Temporal pattern (single choice)

| Value | Definition |
|---|---|
| Accumulation | Usage grows with the number of repeated operations or the running time, for example each step, each synchronization, or each request leaves a little more behind. The judgment follows decision rules R-a and R-d of the aging definition: there must be at least one observation that changes with steps, counts, or time; when only the word "leak" appears without any observation that changes with counts, judge "unknown". |
| One-time peak | An operation briefly needs too much memory while it runs, and usage falls back after the operation ends, but the peak has already caused exhaustion. For example, gathering all parameters at once during synchronization. |
| Fixed excess usage | Usage does not grow over time, but stays above the necessary level. For example, an extra buffer that is never used is allocated at startup, or the weights are still retained after sleep. |
| Unknown | The record is not sufficient to distinguish among the three cases above. |

## 4. Dimension 4: Failure manifestation (single choice, take the most severe one)

Severity from high to low: out-of-memory error (GPU memory or memory exhausted); killed by the system (process killed by the operating system or Ray); hang or timeout; incorrect result; performance degradation; no failure (only growth or high usage observed); not stated.

## 5. Dimension 5: Stage and boundary (single choice)

First judge whether the problem occurs "at a handoff" or "not at a handoff", then select the specific value.

**At a handoff** means a place where the user of the memory changes within one step:

| Value | Criterion |
|---|---|
| Handoff: weight synchronization and resharding | The problem occurs when the training side transfers weights to the inference side, or when resharding between the parallel layouts of the two |
| Handoff: sleep and wake-up | The problem occurs when the inference engine enters sleep, is woken up, paused, or resumed |
| Handoff: offloading and loading | The problem occurs when parameters, gradients, optimizer states, or the model are offloaded and loaded between the GPU and the host |
| Handoff: switch between training and generation | The problem occurs when switching from generation to training, or from training back to generation, within one step, but the record does not indicate which of the three mechanisms above it is |

**Not at a handoff**:

| Value | Criterion |
|---|---|
| Within generation | Inside the process in which the inference engine generates responses in an RL job |
| Training forward and backward | Forward pass, backward pass, loss, log-probability computation, and gradient accumulation within a training step |
| Optimizer update | The state and update of the optimizer |
| Checkpointing | Saving, restoring, and merging checkpoints |
| Initialization and model loading | Startup, loading weights, KV cache initialization, CUDA graph capture, compilation |
| Reward computation | Computation of the reward model or reward function |
| Data processing and transfer | Dataset preprocessing, DataLoader, transferring data between processes via Ray or serialization |
| Inference serving requests | The inference engine processes requests in a non-RL serving scenario |
| Other or not stated | Does not belong to the categories above, or the record does not state it |

Decision rules:
- When the problem is caused by a handoff but is exposed only in a stage after the handoff, select the handoff. For example, each wake-up occupies more GPU memory and OOM occurs only in the training stage; select "Handoff: sleep and wake-up".
- When the record only says "OOM at step N" without stating the stage, select "Other or not stated"; do not guess.

## 6. Dimension 6: Component (single choice)

Use the 12-category component table of Section 4 of v1.4, with unchanged criteria: GPU memory and memory allocation management; inference engine scheduling and execution; model implementation and weight loading; operator kernels and attention backends; trainer and training engine; training-inference synchronization and offloading/sleep; distributed communication and parallelism; data processing and transfer; tests, documentation, and dependency configuration; code outside the framework; not stated in the record; other.

In addition, one new category is added: upstream dependency. Select this category when the record points out that the problem lies in an upstream dependency such as PyTorch, NCCL, the CUDA driver, Ray, or transformers.

## 7. Dimension 7: Scenario tags (multiple choice)

Only tag scenarios that are explicitly written in the record or explicitly appear in configuration snippets; do not guess.

| Tag | Basis for judgment |
|---|---|
| Colocated training and inference | Training and inference share the same group of GPUs, e.g., hybrid engine, colocate |
| Disaggregated training and inference | Training and inference use different GPUs, e.g., disaggregated, separate rollout nodes |
| Offloading enabled | Parameter, gradient, or optimizer offloading is enabled |
| Sleep mode | The inference engine uses sleep mode |
| LoRA | LoRA or QLoRA is used |
| Multi-turn or agentic rollout | Multi-turn dialogue, tool calls, agentic generation |
| Vision-language model | The input contains images or videos |
| MoE | The model is a mixture-of-experts model |
| Backend: FSDP, FSDP2, Megatron, DeepSpeed | One tag each |
| Inference engine: vLLM, SGLang | One tag each |
| Non-NVIDIA hardware | AMD, Ascend, etc. |

## 8. Dimension 8: Diagnostic evidence (four independent yes or no items)

- Reproduction steps: the record contains runnable reproduction steps or a script.
- Values over time: the record contains memory values or curves that change with steps, counts, or time.
- Located the introducing version or commit: the record points out the version or commit that introduced the problem.
- Used a memory analysis tool: the record uses tools such as memory snapshots, `memory_summary`, tracemalloc, memray, or step-by-step nvidia-smi logging.

## 9. Dimension 9: Configuration items involved (multiple choice)

Values: batch size and sequence length; GPU memory utilization parameter; offloading switch; degree of parallelism; allocator parameters; KV cache size; other; none.

Only record configuration items that the discussion points out as related to the memory problem.

## 10. Dimension 10: User workarounds (multiple choice)

Values: reduce batch size or sequence length; enable offloading or gradient checkpointing; adjust GPU memory utilization; set allocator parameters; periodic restart; change dependency version; none.

Only record methods that someone proposed in the discussion and that the reporter or other users stated to be effective.

## 11. Verbatim excerpt of the growth amount

When the temporal pattern is "accumulation", excerpt verbatim one sentence in the record that states the amount of growth, at most 200 characters; leave it empty when there is no such sentence. The excerpt must be found verbatim in the original text of the record.

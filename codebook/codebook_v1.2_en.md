# Codebook of the two annotators (version 1.2), English translation

This is an English translation of the Chinese codebook (version 1.2) that the annotators used.
The codebook was frozen before the formal round of labeling. Version 1.2 revised only the definitions of the root cause (Section 2.1) and the symptoms (Section 2.2) after the first calibration round, and the revised rules are marked "(revised in version 1.2)" or "(added in version 1.2)". The appendix holds the clarifications of the criteria of Section 1, which the annotators received before groups 2 and 3.
**All examples in this codebook are fictitious.** None is taken from the records that the annotators labeled.

## 0. General rules

- **Unit of labeling.** One row is one fix. If a bug has several merged pull requests, the sheet puts them in the same row, and the annotator judges them as one fix.
- **Only the record.** The record consists of the title, body, and comments of the pull request, the issues that it closes or references, and the merged code diff. Annotators do not consult information outside the record and do not infer from their knowledge of the framework.
- **Independent labeling.** During labeling, an annotator does not discuss with the other annotator and does not look at the labels of the models or any other existing labels.
- **Every cell is filled.** Every dimension gets one value. When no category fits, choose "Other" and explain in one sentence in the reason column. When the record does not allow a decision, choose "Unknown". Do not choose a category that fits only partly in order to avoid "Other".
- **Reason column.** Each row gets one sentence of reason, preferably a sentence quoted from the record. The reason column is used in the discussion of disagreements.
- **Order.** Group 1 (memory bug or not) is labeled first. The annotators receive the sheet of group 2 only after the final decisions of group 1 are made, and likewise for group 3.

## 1. Group 1: memory bug or not (single choice: yes, no)

Choose "yes" when a fix meets all three criteria below, otherwise choose "no" and state in the reason column which criterion it fails.

### 1.1 Criterion 1: the record states a failure or abnormal behavior

The record must state that the existing code or the existing configuration has already shown one of the following.

- An error that GPU memory or host memory is exhausted.
- The process is killed by the operating system or by Ray.
- A test or continuous-integration job of the framework itself fails.
- Compared with an earlier version, the same configuration uses more memory or starts to fail, and someone confirms this.
- Memory usage grows with the number of steps, the number of runs, or time.
- A feature does not work as the documentation or the configuration states, for example offloading has no effect after its switch is turned on.

Usage numbers alone, or a comparison of usage before and after the fix, do not meet this criterion. Wording that only states the purpose of the change does not meet it either, for example "to avoid OOM" or "reduce memory pressure".

> Example (fictitious): a pull request says "compute attention in chunks, peak GPU memory drops from 40 GB to 12 GB" and cites no error. The answer is "no" (a memory optimization). If the same change states "fix CUDA out of memory in long-sequence training", it meets criterion 1.

### 1.2 Criterion 2: the fix changes memory behavior

The fix must change how memory is requested, used, held, or released, and the change must remove the memory problem of the record. A fix that only adds a configuration option, a test, or documentation and mentions memory in passing does not meet this criterion.

> Example (fictitious): a fix exposes an existing parameter as a configuration option, the default value is unchanged, and the body says "lower it when memory is tight". The answer is "no".

### 1.3 Criterion 3: the bug is in the framework itself

- If the user chose a wrong configuration value and neither the framework code nor the configurations shipped with the framework change, the fix does not meet this criterion.
- A wrong default value, example configuration, or test configuration shipped by the framework counts as a bug of the framework.
- When the bug is inside a library that the framework depends on, it counts as a bug of the framework only if the fix changes the framework's own code. A fix that only upgrades, downgrades, or replaces the library does not meet this criterion.

### 1.4 Fixes that only change values or switches

When a fix only changes configuration values or switches and does not change code logic, decide as follows.

- If the record states that the original configuration, run as it is in the environment that it declares, showed a failure of criterion 1, the answer is "yes".
- If the original configuration works in the environment that it declares and the change only supports a smaller GPU or a larger model, the answer is "no".
- If the record does not say whether the original configuration failed, the answer is "no", with the reason "cannot confirm that the original configuration failed".

> Example (fictitious): "the 8B example runs out of memory during weight synchronization on the 8 A100 GPUs that the documentation states; lower the GPU memory utilization from 0.8 to 0.6" is "yes". "Lower the GPU memory utilization to 0.6 so that it runs on 24 GB GPUs" is "no".

## 2. Group 2: five dimensions

### 2.1 Root cause (single choice)

The root cause is the kind of mistake in the code, the configuration, or the dependencies that introduced the bug. It is decided from what the fix corrects.

| Category | Definition |
|---|---|
| Incorrect algorithm implementation | The APIs called are right, but the logic of an algorithm or a procedure is wrong, for example the order, scope, or granularity of steps. Example (fictitious): the intermediate results of a whole sequence are materialized at once, and the fix splits the sequence into chunks |
| API misuse | An API call is wrong: a necessary call is missing, a call is superfluous, the wrong API is called, or a call lacks a necessary condition. Example (fictitious): the cache is not emptied after the model is offloaded |
| Misconfiguration | A value or switch in a configuration option, default value, example, or test configuration is wrong. Example (fictitious): a test configuration uses a model that is too large |
| Dependency defect | The fault is inside a library that the framework depends on, and the framework works around it by changing its own code |
| Environment incompatibility | The code does not handle a device, system, or runtime environment, and the problem occurs only in that environment |
| API incompatibility | A new version of a dependency changes an API or its behavior, and the framework code is not adapted |
| Type issue | The data type of a tensor is wrong. Example (fictitious): weights are loaded in float32 instead of their original precision |
| Concurrency issue | Necessary synchronization between processes, threads, or asynchronous tasks is missing |

Decision rules:

- **R1 External causes first.** Whenever the record states that the problem is related to a dependency, a device, or an environment, decide by this rule first, even if the fix only changes the configuration. A problem inside a dependency is "Dependency defect". A problem caused by a change of version of a dependency is "API incompatibility". A problem that occurs only on a certain device, system, or parallel setting is "Environment incompatibility". (Revised in version 1.2) "Environment incompatibility" requires the record to state two things: first, the problem occurs only on that device, system, or parallel setting; second, the cause is that the code does not handle a behavior or object specific to that environment. These two requirements apply only to "Environment incompatibility", not to "Dependency defect" or "API incompatibility". The following three situations do not meet them and are decided by R2 or R3:
  - smaller available capacity, for example a smaller GPU or another process that uses memory on the same GPU;
  - a change in the amount of resources only, for example more nodes or GPUs;
  - a hardware difference that appears together with the memory bug but does not cause it, for example numerical differences on different GPUs.

  A parallel mode that the framework itself supports also counts as a "parallel setting". Example (fictitious): a group of buffers that is created only when tensor parallelism is on is not covered by the existing offloading procedure; choose "Environment incompatibility", because the buffers are objects specific to this parallel mode. Failing only on one GPU model is not enough for "Environment incompatibility"; when the record states that the fix adds a missing call, choose "API misuse" by R2. Counterexample (fictitious): a test runs out of memory on a 16 GB GPU and the fix lowers the batch size from 8 to 2; choose "Misconfiguration".
- **R1a A dependency defect needs evidence of an error inside the dependency.** (Added in version 1.2) A record that only mentions a resource property of a dependency, for example "the inference engine does not strictly limit GPU memory", does not support "Dependency defect". Choose "Dependency defect" only when the record states an error inside the dependency or a violation of its API contract. If the framework's own order of calls is wrong and the fix moves a call, choose "Incorrect algorithm implementation" by R2.
- **R2 API misuse versus incorrect algorithm implementation.** If the fix only adds a missing call, removes a superfluous call, switches to another API, or adds a condition to a call (including a new switch that controls whether the call is made), choose "API misuse", even if it changes several places. If the fix moves a call elsewhere or changes the order, scope, or granularity of data processing, choose "Incorrect algorithm implementation". (Revised in version 1.2) A fix that adds or corrects an argument that controls memory behavior, so that the call uses a capability that the API already has, for example passing a batch size, is also "API misuse". A fix that writes its own chunking logic is "Incorrect algorithm implementation". "API" means a function provided by a library or a framework. A fix that deletes a variable, sets a reference to None, or changes the scope in which a container holds objects is reference management at the language level and is "Incorrect algorithm implementation".
- **R3 Misconfiguration versus API misuse.** If the fix only changes the value of an existing configuration option, a default value, or a test configuration, choose "Misconfiguration". If the fix adds a switch that puts a condition on a call, choose "API misuse" by R2.
- **R4 No guessing.** When neither the record nor the code diff shows the kind of mistake, choose "Unknown".

### 2.2 Symptoms (multiple choice)

The symptoms are what users or developers observe from outside the program when the bug strikes. **They are decided only from the text of the record, not inferred from the code diff.** Every symptom that the record states is selected. (Revised in version 1.2) Each symptom needs evidence in the record that it has occurred or has been reproduced; possible consequences are not selected. Symptoms are not mutually exclusive and are selected together when each has its own evidence. Measurements that maintainers report in comments also count as evidence.

| Category | Definition |
|---|---|
| Out of memory | The record states that memory or GPU memory was exhausted, for example an OOM error or a process killed because memory ran out |
| High memory usage | The record states usage higher than expected that neither grows over time nor is a short peak during one operation |
| Memory spike | The record states a short peak or a doubling of memory during an operation or under a condition |
| Workload-dependent growth | The record states that memory grows with a workload parameter, for example the number of tokens per micro-batch or the number of gradient accumulation steps, and states which expectation or limit this growth violates, for example that the chunk size should bound the usage. A record that only says a larger parameter makes OOM more likely does not qualify (revised in version 1.2) |
| Memory retained after use | The record states that some memory is still held after it should have been released, for example after offloading or sleep, without stating that it grows over time |
| Memory leak | The record states that memory keeps growing with the number of steps, micro-batches, or reruns, or directly states a leak and its amount |
| Ineffective mitigation | Selected only when the record states all three of the following: a memory-saving option or measure was enabled or applied; the memory target that it should reach; and that the target was not reached. A record that only says memory still ran out after an option was turned on does not qualify (revised in version 1.2) |
| Limited functionality | The record states which feature, configuration, model size, or example cannot be used because of the memory problem, and how it cannot be used, for example it is disabled, a startup check fails, or the documentation states that it is not supported. Limited functionality is not inferred from an out-of-memory error, nor from "the fix supports a larger scale" (revised in version 1.2) |
| Interrupted run | The record additionally states that the job stalled, timed out, exited with an error, or crashed |

There are two more options, "Other" and "Unknown". "Unknown" means that the record describes no symptom, and it cannot be selected together with any other option. (Added in version 1.2) "Other" is only for a phenomenon that this bug causes, that the record states has occurred, and that fits none of the categories above. A non-memory phenomenon that the same fix also handles is not "Other", for example a numerical assertion that fails because a test compares too strictly. When "Other" is selected, the reason column states what the phenomenon is and how it relates to this bug.

Decision rules:

- **S1 Out of memory must have occurred.** Selected only when the record states that OOM occurred or can be reproduced. "May cause OOM" is not selected.
- **S2 Leak, retained after use, and workload-dependent growth.** (Revised in version 1.2) The three are decided separately and selected together when each has its own evidence.
  - "Memory leak" has two paths, and either suffices. First, the record states that memory keeps growing with the number of steps, micro-batches, or reruns. Second, the author of the record or a maintainer directly calls it a leak and gives the amount leaked. "Leak" without an amount and without a stated growth is not selected.
  - Memory that should have been released after some point but is still held is "Memory retained after use". It can be selected together with "Memory leak" if each has its own evidence in the record.
  - Memory that grows with a workload parameter rather than with the number of executions is "Workload-dependent growth".
- **S3 High usage versus spike.** A record that describes a short peak during an operation with words such as spike, peak, transient, or doubles is "Memory spike". A record that describes a high level of usage during a stage or the whole run is "High memory usage". "Tried to allocate X GiB" in an error message only shows that one allocation was made and is not evidence of a spike. (Added in version 1.2) "Memory spike" needs the record to name the operation or condition under which the peak occurs. A maximum usage of the whole run that names no operation or condition is not evidence of a spike.
- **S4 An interrupted run needs an additional description.** A record with only an OOM error gets only "Out of memory". "Interrupted run" is added only when the record additionally states a stall, a timeout, an exit, or a crash. (Added in version 1.2) A record stating that a continuous-integration job stopped at the first failure because of this failure states an interruption and gets "Interrupted run". A record that only says a test failed does not.
- **S5 Only the symptoms of this bug.** Symptoms of other, unrelated problems mentioned in the record are not selected.
- **S6 A version regression is evidence of high usage.** (Added in version 1.2) A record stating higher usage than an earlier version supports "High memory usage" without a separate category. If the record also states a peak during an operation or a growth over time, choose the corresponding category; the word "regression" alone does not support "Memory spike" or "Memory leak".

> Example (fictitious): "GPU memory grows by about 0.5 GiB per step and runs out after 30 steps" gets "Memory leak" and "Out of memory".

### 2.3 Stage (single choice)

**Stage rule: a bug belongs to the stage in which its faulty memory behavior arises, not the stage in which its symptom appears.** For example, if offloading misses some memory during the handoff and the OOM is reported in the next training, the stage is "Handoff".

| Category | Definition |
|---|---|
| Initialization | The job loads the models, starts the trainer and the inference engine, and allocates the initial KV cache |
| Generation | The current policy generates responses for a batch of prompts, usually in the inference engine |
| Training | A reward model or rule scores the responses, the reference and critic models compute reference log probabilities and values, and the trainer computes advantages and updates the policy |
| Handoff | The job switches between training and generation, and the switch releases, moves, synchronizes, or reallocates memory |
| Checkpointing | The job saves the policy and its optimizer state |
| Tests | The framework runs its unit, integration, nightly, release, or performance tests |

Decision rules:

- **T1 What counts as a handoff.** A switch between training and generation counts as a handoff only if it releases, moves, synchronizes, or reallocates memory. For example, generating directly with the policy model without changing any memory at the switch is not a handoff; gathering sharded weights before the switch is.
- **T2 Tests.** A bug in the framework's own test code or test configuration is "Tests". A bug in the framework code under test that a test only reveals gets the stage of its faulty memory behavior.
- **T3 A bug that spans several stages** gets the stage in which the faulty memory first arises, and the reason column names the other stages.

### 2.4 Fault pattern (single choice)

The fault pattern is how the code or configuration before the fix handles memory wrongly. It is decided mainly from the code diff.

| Category | Definition |
|---|---|
| Untimely release | Memory that is no longer needed is not released, or it is released at the wrong time or in the wrong order |
| Unnecessary allocation | Memory is allocated that the function does not need, for example an unnecessary copy or materializing all intermediate results at once |
| Oversized allocation | The memory is needed, but its amount is set too large or without a bound, for example a too-high GPU memory reservation ratio or a too-large batch size |
| Disabled memory saving | An existing memory-saving mechanism is not enabled, or it covers only part of the model |

Decision rules:

- **F1 Unnecessary versus oversized.** If the allocated object need not have been created, copied, or materialized at once, choose "Unnecessary allocation". If the amount itself is needed and only its value is too large or unbounded, choose "Oversized allocation".
- **F2 Several changes: take the main cause.** When the fix changes several places, choose the one that corresponds directly to the memory problem of the record and write the others in the reason column.

### 2.5 Fix pattern (single choice)

The fix pattern is the kind of change that plays the main role in the fix.

| Category | Definition |
|---|---|
| Explicit release | Adds or adjusts a release, for example deleting or detaching tensors, offloading a model, emptying the allocator cache, or changing the time or order of a release |
| Allocation avoidance | Rewrites the code so that the same function allocates less memory, for example in-place operations, chunked computation, or buffer reuse |
| Size adjustment | Changes a value that determines the amount of memory, for example the batch size, the sequence length, or the GPU memory reservation ratio |
| Memory-saving option | Enables or extends a memory-saving mechanism, or turns off an optional path that uses extra memory |

Decision rules:

- **X1 The fault pattern describes the code before the fix, and the fix pattern describes the change.** The two are decided separately and need not correspond one to one.
- **X2 Configuration-only fixes.** Changing a value is "Size adjustment"; enabling, disabling, or extending a mechanism is "Memory-saving option".

## 3. Group 3: handoff codes (only for bugs whose final stage is "Handoff"; single choice per code)

| Code | Options and definitions |
|---|---|
| Handoff point | **Weight synchronization and resharding**: after training, the trainer's sharded parameters are gathered, resharded to the parallel layout of the inference engine if needed, and transferred to the inference engine. **Sleep and wake-up**: the inference engine offloads its weights or discards its KV cache when it sleeps and reallocates them when it wakes up. **Offloading and reloading**: the trainer moves its parameters and optimizer states to host memory before generation and back before training. **Cache release**: at another switch, the side whose stage ends returns the memory that its allocator caches. When a bug involves two handoff points, choose the one that causes the memory problem and name the other in the reason column |
| Direction of the switch | Training to generation; generation to training; first switch after initialization |
| Placement of the two systems | Shared GPUs; separate GPUs; not stated. Decided from the configuration or the reproduction command stated in the record, not presumed from the default of the framework |
| Stage in which the symptom surfaces | During the handoff; next generation; next training; not stated |
| System in which the error appears | Trainer; inference engine; other; not stated. Where the error or exception of the record appears |
| System that held the memory at fault | Trainer; inference engine; both; not stated. The system that held or allocated the memory at fault when the error occurred, decided from the code diff and the record together |

## 4. Discussion and adjudication

- After both annotators finish a group, the agreement before discussion is computed and all disagreements are listed.
- The two annotators discuss every disagreement and may reread the record. The discussion is based only on this codebook and the record.
- Disagreements that remain after the discussion are decided by a third researcher, who sees only the record, the codebook, and the reasons of both annotators.
- Every disagreement is recorded with the original labels of both annotators, the final label, whether the discussion or the adjudication decided it, and a one-sentence reason.

## Appendix: clarifications of the criteria of group 1

These clarifications were written after the discussion of group 1, from the decisions of the third researcher on 8 disagreements and the answers to 7 questions about the criteria. They were given to the annotators for groups 2 and 3. The decisions of group 1 already made are not changed by them. All examples are fictitious.

### A.1 Criterion 1 (the failure has occurred)

**1.1-a. Wording of possibility is not an occurred failure.** A record that only says "may", "could", "is likely to", or "can lead to out of memory" does not meet criterion 1, even if the same sentence continues with "causing OOM". Numbers comparing usage before and after are not a failure either. A failure has occurred only when the record states that the OOM has occurred or can be reproduced, or attaches a log, a stack trace, or a test failure.

**1.1-b. A name for a failure is not a record of a failure.** A comment that mentions names such as "the OOM script" or "the OOM case" without stating the result of running it does not show that an OOM has occurred.

**1.1-c. Declarative comments in the code diff count as evidence.** A declarative comment in the merged diff, for example "this uses too much GPU memory and causes out of memory", counts as evidence for criterion 1. A comment that only says "may cause out of memory" is treated by 1.1-a. When both wordings appear, the declarative one governs.

**1.1-d. The fourth item of Section 1.1 (a memory regression between versions) accepts a qualitative description.** The fourth item is met when the record states three things: which commit or pull request changed the earlier behavior; that the same configuration uses more memory than before; and that the author or a maintainer confirmed this. No OOM log or usage number is required. Wording of purpose such as "reduce memory" or "improve efficiency" is not a regression. A memory regression in continuous integration belongs to the fourth item and does not require the job itself to fail.

**1.1-e. A qualitative description of a leak can meet the fifth item (growth with the number of executions).** A record stating that some resource is not released after each call or each initialization and therefore accumulates meets the fifth item without an amount.

**1.1-f. Variation with a configuration value is not growth with the number of executions.** Residual memory that only varies with the value of a configuration parameter does not meet the fifth item.

**1.1-g. Memory still held after offloading belongs to the sixth item (a feature without effect).** A record stating that some memory is still not released after offloading is turned on meets criterion 1 by the sixth item. If the record does not say that the residue grows with time or steps, the reason column does not call it "a leak that grows over time". A memory-saving mechanism without effect, where the record neither cites a promise of the documentation or the configuration nor states that the residue accumulates over steps, does not meet the sixth item.

### A.2 Criterion 2 (the fix changes memory behavior)

**1.2-a. Changing where memory is used also changes memory behavior.** Criterion 2 is not limited to reducing the total or releasing explicitly. A fix that moves the GPU memory of a service to another GPU and so removes contention on the same GPU also meets criterion 2.

**1.2-b. Changing only disk usage does not change memory behavior.** A fix that only cleans disk caches, image layers, or temporary files, where the record does not explain how this removes the memory exhaustion, does not meet criterion 2.

**1.2-c. Two cases of a new optional execution path.** When a fix adds a memory-saving execution path and the default keeps the original behavior, decide by where the failure occurs.
- If the failure of the record occurs with an example or default configuration shipped by the framework and the new path is the way to remove this failure, criterion 2 is met.
- If the failure occurs only with the reporter's own command, the new path is off by default, and the original command still fails without a change of settings, criterion 2 is not met.

### A.3 Criterion 3 (the bug belongs to the framework)

**1.3-a. Memory held by a process outside the framework can still be a framework bug.** If a configuration or call parameter shipped by the framework sets no memory limit for an external worker process and that process runs out of memory, the bug still belongs to the second item of Section 1.3. For criterion 3, which process holds the memory does not matter. For criterion 2, what matters is whether the framework changes this limit.

**1.3-b. A failure caused by a change of version of a dependency and fixed by changing the framework's recipe is still "yes".** If the fix changes a recipe shipped by the framework and the record states that the recipe already failed in the environment that it declares, the second item of Section 1.3 and the first item of Section 1.4 are met. The third item of Section 1.3 covers only the case in which both hold: the bug is inside the dependency, and the fix only upgrades or downgrades the dependency.

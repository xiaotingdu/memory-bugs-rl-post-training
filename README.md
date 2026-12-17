# Replication package: Understanding Memory Bugs in Reinforcement Learning Post-Training Frameworks

This package contains the data and scripts of the paper.
It covers the candidates selected by keywords, the prompts of the two language models and their judgments, the codebook of the two annotators, their judgments and labels before discussion, the records of the discussions, the final labels of the 91 memory bugs and the coding of the 24 transition bugs, and the analysis scripts.

## Scope

| Item | Count | Where |
|---|---|---|
| Studied frameworks | veRL, TRL, NeMo-RL | `data/collection.csv` |
| Pull requests up to 2026-10-05 | 13,281 | `data/collection.csv` |
| Merged pull requests | 8,596 | `data/collection.csv` |
| Candidates selected by keywords | 369 | `data/candidates.csv` |
| Pull requests kept by the screening of the two models | 128 | `data/candidates.csv` (`kept_by_filtering` = 1), `data/model_screening.csv` |
| Memory bugs confirmed by the two annotators | 91 | `data/relabel/filtering_judgments.csv`, `data/labels.csv` |
| Transition bugs | 24 | `data/handoff_coding.csv` |

Identifiers: `M` veRL and TRL, `N` NeMo-RL, `W` veRL and TRL candidates found by searching the full text of the records.
`data/candidates.csv`, `data/labels.csv`, `data/handoff_coding.csv`, `data/pilot_sample.csv`, and the files in `data/relabel/` give the repository and the pull request number of each item. The two model tables give only `bug_id` and are joined with `data/candidates.csv` on it.

## Names in the data files and in the paper

The data files keep the names used during labeling. The paper uses the names on the right.

| Name in the data files | Name in the paper |
|---|---|
| handoff, stage value `Handoff` | transition, stage `Transition` |
| `fault_pattern` | bug pattern |
| `fix_pattern` | repair pattern |
| `handoff_point` | type of operation |
| `switch_direction` | direction of the transition |
| `switch_direction` value `First switch after initialization` | First transition after initialization |
| `symptom_stage` | stage in which the symptom appeared |
| `symptom_stage` value `During the handoff` | During the transition |
| `symptom_stage` values `Next generation` and `Next training` | During the next stage (merged in Table 4) |
| `symptom_stage` value `Not reported`, other values `Not stated` | not stated in the record (the option "not stated" of the codebook) |
| `reporting_system` | component where the error appeared |
| `holding_system` | component holding the memory |
| filtering by the two models (`kept_by_filtering`) | screening by the two language models |

## Contents

| Path | Content |
|---|---|
| `data/collection.csv` | Pull requests, merged pull requests, keyword-selected pull requests, and candidates per framework (Table 1). |
| `data/candidates.csv` | The 369 candidates with the keyword groups that each matches (Table 2) and the result of the screening by the two models. |
| `data/model_screening.csv` | For each of the 369 candidates, the judgment of each model (`<model>_memory_bug`) and the category that it chose (`<model>_category`, in Chinese; see `prompts/en/glossary.md`). |
| `data/relabel/filtering_judgments.csv` | For each of the 128 pull requests that the models kept, the independent judgment of Annotator A and Annotator B (memory bug or not), the final decision, the criterion that an excluded pull request fails, and who reached the final decision: `Independent agreement`, `Discussion`, or `Third researcher`. |
| `data/relabel/labels_before_discussion.csv` | For each of the 91 memory bugs, the labels of Annotator A (`*_a`) and Annotator B (`*_b`) on the five dimensions before discussion, and the round in which the bug was labeled: `Calibration 1` and `Calibration 2` (15 bugs each, before the codebook was frozen) or `Formal` (61 bugs). |
| `data/relabel/discussion_records.csv` | One row per disagreement of the five dimensions: the labels of both annotators, the final label, and whether the discussion or the third researcher decided it. |
| `data/relabel/handoff_coding_before_discussion.csv` | For each of the 24 transition bugs, the six codes of both annotators before discussion. |
| `data/relabel/handoff_discussion_records.csv` | One row per disagreement of the transition codes, as for the five dimensions. All were resolved by discussion. |
| `data/labels.csv` | The final labels of the 91 memory bugs: root cause, symptoms, stage, bug pattern (`fault_pattern`), and repair pattern (`fix_pattern`). |
| `data/handoff_coding.csv` | The final codes of the 24 transition bugs (Table 4): the type of operation, the direction of the transition, the stage in which the symptom appeared, the placement of the trainer and the inference engine stated in the record, the component where the error appeared, and the component holding the memory. |
| `data/pilot_sample.csv` | The 40 pull requests of the symptom open coding, from which the symptom categories were derived. |
| `data/model_symptom_coding.csv` | The symptom codes that the two models wrote for these 40 pull requests, one row per code. The codes are in Chinese. |
| `codebook/codebook_v1.2_en.md` | The codebook of the two annotators, translated from the Chinese version that they used. |
| `prompts/` | The prompts, codebook, and JSON output schemas, as the models received them (in Chinese). `prompts/en/codebook_v2.1_en.md` is an English translation of the model codebook, and `prompts/en/glossary.md` translates the category names in `data/model_screening.csv`. |
| `scripts/` | The script that called the two models, the script that merged their outputs into the two model tables, and the scripts for the numbers, the agreement, and the figures of the paper. |
| `results/paper_numbers.json`, `results/agreement.json` | The numbers reported in the paper and the agreement of Table 3. |

The labels in `data/labels.csv`, `data/handoff_coding.csv`, and `data/relabel/` use English category names. The free-text reasons that the annotators wrote are not included.

## Labeling by the two annotators

The two annotators labeled independently from the text of each pull request, which includes its title, body, comments, code diff, and the issues that it closes, following the codebook, in three groups.
Group 1 decided for each of the 128 pull requests whether it is a memory bug, by the three criteria of the paper.
Group 2 labeled the 91 memory bugs on the five dimensions: two calibration rounds of 15 bugs each, after the first of which the codebook was revised once (version 1.2), and a formal round of 61 bugs with the frozen codebook.
Group 3 coded the 24 transition bugs.
After each group, the annotators discussed every disagreement. In group 1 they also discussed the 8 pull requests on which they agreed but one of them noted that the codebook was unclear. A third researcher, who did not label, decided the pull requests that remained unresolved after the discussion. In group 1 these are 8 pull requests, including TRL pull request 3740 (`M0283`), which both annotators had initially rejected.
The agreement before discussion in Table 3 is computed on the 128 pull requests of group 1, the 61 memory bugs of the formal round, and the 24 transition bugs.

## Screening by the two models

| Step | Prompt and schema | Judgments | Input of each pull request |
|---|---|---|---|
| Screening of the 369 candidates | `label_prompt_v5.1.md` (it contains `codebook_v2.1.md`), `label_schema_v5.1.json` | `data/model_screening.csv` | title, body, and comments of the pull request and of the issues that it closes |
| Symptom open coding of the 40 pilot pull requests | `symptom_opencode_v9.md`, `symptom_opencode_v9.json` | `data/model_symptom_coding.csv` | the same text and the code diff |

Models: Claude Opus 5.5 (`claude-opus-5-5`, Claude Code 2.1.286) and GPT-6 Astra (`gpt-6-astra`, codex-cli 0.162.0-alpha.17.2), both with high reasoning effort.
`scripts/run_models.py` called the models, one call per pull request, and `scripts/merge_model_outputs.py` merged the outputs into the two tables.
The text of the pull requests and their comments is not included, because it was written by GitHub users. Each pull request can be opened on GitHub from its repository and number.

## Reproducing the numbers and figures

```bash
python scripts/paper_numbers.py
python scripts/agreement.py
python scripts/make_figures.py
```

`paper_numbers.py` reads the data tables and writes `results/paper_numbers.json`, including the cells of Tables 7 and 8.
`agreement.py` reads `data/relabel/` and writes `results/agreement.json`.
`make_figures.py` reads `data/labels.csv` and writes Figures 4 to 6 to `figures/`, in colors instead of the gray scale of the paper.
The scripts need Python 3.10 or later and matplotlib.

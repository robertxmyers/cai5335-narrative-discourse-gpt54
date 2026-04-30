# Reproducibility: Are Large Language Models Capable of Generating Human Level Narratives

This repository contains the code used for the CAI5335 final reproducibility report on Tian et al. 2024, Are Large Language Models Capable of Generating Human Level Narratives.

The project reproduces the released comprehension benchmarks from the Narrative Discourse repository and extends the evaluation by running GPT 5.4 on the released turning point identification and story arc classification tasks.

## Project Summary

The original paper evaluates whether large language models can reason about narrative structure beyond sentence level fluency. The released tasks used in this project include:

1. Turning point identification
2. Turning point identification with oracle story arc prior
3. Story arc classification

The extension in the final report evaluates GPT 5.4 on the same released benchmark.

Gemini was originally planned as an additional extension model, but it was excluded from the final reported results because the run did not complete cleanly due to API quota and response issues. The final paper therefore reports only the successful GPT 5.4 extension.

## Repository Structure

```text
live_api_full_experiment/
    README.md
    requirements.txt
    run_full_experiment.py
    api_clients.py
    metrics.py
    prompts.py
    final_gpt54_results/
        raw/
        scores/
        tables/
        figures/

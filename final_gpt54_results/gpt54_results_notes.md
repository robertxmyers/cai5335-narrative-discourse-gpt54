
# GPT 5.4 Final Experiment Results

Model: GPT 5.4  
Provider: OpenAI  
Reasoning effort: low  
Dataset: Narrative Discourse public data release  
Data path: /content/drive/MyDrive/CAI5335/Narrative-Discourse-main/data_release

## Clean successful rows

Turning point identification: 439  
Turning point identification with arc prior: 439  
Story arc classification: 439

## Files generated

Score summary:
/content/drive/MyDrive/CAI5335/live_api_full_experiment/final_gpt54_results/scores/openai__gpt-5.4__score_summary.csv

Overall results:
/content/drive/MyDrive/CAI5335/live_api_full_experiment/final_gpt54_results/tables/overall_results_table.csv

Turning point detail:
/content/drive/MyDrive/CAI5335/live_api_full_experiment/final_gpt54_results/tables/turning_point_accuracy_by_tp.csv

Source group results:
/content/drive/MyDrive/CAI5335/live_api_full_experiment/final_gpt54_results/tables/source_group_results.csv

Excel workbook:
/content/drive/MyDrive/CAI5335/live_api_full_experiment/final_gpt54_results/tables/gpt54_final_results_tables.xlsx

Figures:
/content/drive/MyDrive/CAI5335/live_api_full_experiment/final_gpt54_results/figures

## Overall score table

| task         |   n_scored |   n_total |   parse_rate |   macro_exact |   macro_fuzzy_pm3 |   accuracy |
|:-------------|-----------:|----------:|-------------:|--------------:|------------------:|-----------:|
| tp           |        434 |       439 |     0.98861  |      0.252995 |          0.647465 |  nan       |
| tp_arc_prior |        430 |       439 |     0.979499 |      0.251628 |          0.649302 |  nan       |
| arc          |        439 |       439 |     1        |    nan        |        nan        |    0.52164 |

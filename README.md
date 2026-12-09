Enhancing Sports Predictions: Machine Learning & LLMs
Master's dissertation in Informatics and Computing Engineering | FEUP | 2026
Author: Hugo Miguel Fernandes Gomes  
Supervisor: Prof. André Restivo  
Industry collaboration: ZeroZero  
Dissertation grade: 18/20
Overview
Can information extracted from pre-match football news improve predictions based on historical performance statistics?
This project investigates that question through an end-to-end machine learning pipeline combining structured sports data, Large Language Models (LLMs) and supervised neural networks. It compares the use of an LLM as a contextual feature extractor with its use as a direct match-outcome predictor.
The project treats football forecasting as a three-class probabilistic classification problem: home win, draw or away win.
Project scope	Details
Competition	Liga Portugal Betclic
Seasons	2023/24 to 2025/26
Analytical dataset	918 matches
Final test set	184 matches
Predictive approaches	8
Data source	ZeroZero
LLM	GPT-OSS-20B via OpenRouter
Technical stack
Area	Technologies and methods
Programming and analysis	Python, NumPy, Pandas, Jupyter Notebook
Data engineering	JSON, SQLite, SQL, REST API integration, data preprocessing
Machine learning	PyTorch, scikit-learn, supervised neural networks, team embeddings
Artificial intelligence	GPT-OSS-20B, OpenRouter, prompt engineering, structured information extraction
Evaluation	Chronological validation, early stopping, temperature scaling, log loss, multiclass Brier score, statistical testing
Architecture and workflow
```mermaid
flowchart TD
    A[ZeroZero data] --> B[JSON acquisition]
    B --> C[SQLite database]
    C --> D[Historical feature engineering]
    B --> E[Pre-match news filtering]
    E --> F[LLM contextual extraction]
    D --> G[Supervised neural networks]
    F --> G
    D --> H[Direct LLM prediction]
    E --> H
    G --> I[Held-out evaluation]
    H --> I
    I --> J[Accuracy, calibration and statistical comparison]
```
Historical features include recent team form, matchday, team identities and venue-specific goal statistics. News articles are filtered by publication time before being transformed into structured contextual variables. Cached JSON outputs allow interrupted LLM extraction runs to resume without repeating completed requests.
Predictive approaches
ID	Approach	Inputs and method
1	Historical statistics NN	Team embeddings, matchday and historical performance features
2	Statistics + news NN	Historical inputs and LLM-extracted news features
3	News-only NN	Numeric contextual scores extracted from news
4	Direct LLM: statistics + news	Direct outcome probabilities from historical statistics and eligible articles
5	Direct LLM: statistics only	Direct outcome probabilities from historical statistics
6	Stats-Context NN	Historical inputs and an LLM-derived contextual prior
7	Article-Context NN	Historical inputs and a contextual prior adjusted using article evidence
8	Full-Context NN	Historical inputs and contextual scores cross-checked against statistical history
The three contextual-vector variants represent seven constructs for each team: fatigue, form sustainability, tactical stability, confidence, form trend, match stakes and match difficulty. Each match is represented by 14 bounded contextual values.
Experimental methodology
Chronological 70/10/20 training, validation/calibration and final-test partition.
Historical features calculated exclusively from fixtures with earlier kick-off times.
News restricted to timestamp-verifiable articles published before kick-off.
Controlled neural-network comparisons with consistent training settings, early stopping and temperature scaling.
Evaluation on the same held-out matches using classification and probabilistic metrics.
Paired statistical comparisons, matchday-block bootstrap confidence intervals, McNemar tests, HAC-based loss comparisons and Holm multiple-comparison correction.
Results
The following values come from the saved eight-approach evaluation in `code/test_1_fixed.ipynb`. They describe the archived notebook run, rather than a newly executed experiment.
Approach	Accuracy ↑	Log loss ↓	Brier score ↓
1. Historical statistics NN	52.72%	0.9625	0.5718
2. Statistics + news NN	53.26%	0.9661	0.5734
3. News-only NN	45.65%	1.0678	0.6446
4. Direct LLM: statistics + news	46.74%	1.2196	0.6252
5. Direct LLM: statistics only	41.30%	1.5138	0.6796
6. Stats-Context NN	52.72%	0.9702	0.5766
7. Article-Context NN	52.17%	0.9636	0.5719
8. Full-Context NN	52.17%	0.9650	0.5718
Adding news features increased accuracy by approximately 0.54 percentage points in the primary comparison, corresponding to one additional correct prediction out of 184. However, the dissertation did not establish a statistically supported incremental advantage over the historical baseline. The direct LLM approaches also did not outperform the corresponding supervised models.
The principal contribution is a temporally controlled experimental framework for evaluating whether LLM-derived information provides additional predictive value, rather than assuming that incorporating more data necessarily improves forecasts.
Repository structure
```text
FEUP_DISS/
├── README.md
├── code/
│   ├── test_1_fixed.ipynb          # Eight-approach experimental notebook
│   ├── test_1.ipynb                # Earlier experimental notebook
│   ├── main.ipynb                  # Initial modelling experiments
│   ├── dbCreationScript.py         # SQLite database creation
│   ├── fetch_predictor_edition.py  # League edition data acquisition
│   ├── fetch_predictor_match_news.py # Match news acquisition
│   ├── script_games.py             # Match data acquisition
│   ├── league_editions/            # League edition JSON files
│   ├── match_info/                 # Match information
│   ├── news/                       # News JSON files
│   ├── liga_portugal_last_3_seasons.sqlite
│   ├── llm_features_openrouter_gpt_oss_20b_free/
│   ├── llm_direct_predictions_gpt_oss_20b/
│   ├── llm_direct_predictions_stats_only_gpt_oss_20b/
│   └── llm_thesis_context_gpt_oss_20b/
├── main_results_report.md          # Earlier five-approach results
└── results.png                     # Earlier results visualisation
```
The archive also contains preliminary research notes, reference materials and earlier database snapshots. The five-approach report and results image should not be interpreted as the final eight-approach evaluation.
Getting started
1. Create a Python environment
From the repository root:
```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install jupyter torch numpy pandas scikit-learn requests
```
This is a suggested dependency setup based on the notebook imports, not a version-locked environment.
2. Configure credentials
If fetching fresh ZeroZero data or generating new LLM outputs, obtain the appropriate authorised API credentials and configure them as environment variables:
```bash
export ZEROZERO_APP_KEY="your_zerozero_app_key"
export OPENROUTER_API_KEY="your_openrouter_api_key"
```
Never commit actual credentials. Remove any hardcoded credential defaults from the scripts or notebooks before use or publication. API access, rate limits and model availability may affect reproduction.
3. Open the experimental notebook
```bash
cd code
jupyter notebook test_1_fixed.ipynb
```
Update the notebook's `PROJECT_DIR` to the local `code/` directory, for example `Path.cwd()` when the notebook kernel starts there. Confirm that the SQLite database, JSON directories and required cached outputs are present. Review data-acquisition and LLM extraction cells before running them, since they may issue external requests and write files. Use valid cached outputs where available.
The notebook supports CPU, CUDA and Apple Silicon MPS execution. Exact numerical reproduction may depend on library versions, hardware and the availability of the original LLM outputs.
Limitations and future work
The experiments cover a single competition and three seasons. News coverage varies across teams, and extracted contextual scores depend on the quality of the source text and LLM interpretation. The findings should not be generalised to other leagues without further validation.
Potential extensions include multi-league evaluation, larger datasets, alternative contextual extraction models, comparisons against additional statistical baselines and deeper analysis of draw prediction.
Data availability and usage
The source data were obtained from ZeroZero for academic research. Availability of files in this repository does not establish permission to redistribute third-party data, news articles or reference publications. Verify the applicable permissions before sharing or reusing these materials. No repository-wide open-source licence is asserted here.
Author and academic reference
Hugo Miguel Fernandes Gomes  
Faculty of Engineering, University of Porto (FEUP)  
Master's in Informatics and Computing Engineering  
GitHub | LinkedIn
Gomes, H. M. F. (2026). Enhancing Sports Predictions: Applying Machine Learning to the World's Largest Sports Database [Master's dissertation, University of Porto].
Developed under the supervision of Prof. André Restivo, with support from ZeroZero.

# Main Results Report

## Main results

| Approach | Accuracy ↑ | 95% accuracy CI | Log loss ↓ | Brier ↓ | ECE ↓ | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| **1. Statistics neural network** | 50.0% | 43.5%–56.0% | 3.551 | 0.858 | 0.379 | Reasonable accuracy, but extremely overconfident and poorly calibrated probabilities |
| **2. Statistics + news neural network** | **51.6%** | 45.6%–57.5% | 4.221 | 0.824 | 0.393 | Highest accuracy, but worst log loss and calibration |
| **3. News-only neural network** | 42.9% | 36.4%–50.0% | 1.554 | 0.747 | 0.206 | Lower accuracy than Approaches 1 and 2, but less extreme probabilities |
| **4. Direct LLM: statistics + news** | 46.7% | 39.7%–53.8% | **1.211** | **0.625** | **0.088** | Best probabilistic quality and calibration among the models |
| **5. Direct LLM: statistics only** | 41.3% | 32.6%–50.0% | 1.497 | 0.680 | 0.127 | Lower accuracy, but better calibrated than the neural networks |
| **Training-frequency baseline** | 45.1% | — | **1.076** | 0.650 | — | Simple baseline still has the best log loss |

`↑` means higher values are better. `↓` means lower values are better.

## Primary comparison: Approach 2 vs. Approach 1

| Statistical result | Value | Interpretation |
|---|---:|---|
| Accuracy difference | +1.63 percentage points | Only three additional correct predictions |
| 95% CI of the difference | −3.80 to +7.61 points | Includes zero; improvement is not established |
| Approach 2 correct / Approach 1 wrong | 27 matches | — |
| Approach 2 wrong / Approach 1 correct | 24 matches | Results are very balanced |
| McNemar p-value | 0.780 | No significant accuracy difference |
| Holm-adjusted McNemar p-value | 1.000 | Still not significant after correction |
| Log-loss improvement | −0.670 | Negative: Approach 2 was worse |
| 95% CI of log-loss improvement | −1.746 to +0.380 | Includes zero |
| Holm-adjusted log-loss p-value | 0.513 | No significant difference |
| Brier improvement | +0.034 | Small point-estimate advantage for Approach 2 |
| 95% CI of Brier improvement | −0.093 to +0.166 | Includes zero |
| Holm-adjusted Brier p-value | 0.597 | No significant difference |
| Primary hypothesis supported? | **No** | There is insufficient evidence that news improves the neural network |

## Effect of news on the direct LLM

| Metric | Approach 4: stats + news | Approach 5: stats only | Approach 4 advantage |
|---|---:|---:|---:|
| Accuracy | 46.7% | 41.3% | +5.43 percentage points |
| Log loss | 1.211 | 1.497 | +0.286 improvement |
| Brier | 0.625 | 0.680 | +0.054 improvement |
| ECE | 0.088 | 0.127 | Better calibration |
| 95% CI of Brier improvement | — | — | 0.0038 to 0.1022 |
| Unadjusted Brier p-value | — | — | 0.0165 |
| Holm-adjusted Brier p-value | — | — | 0.0825 |

News improved every point estimate for the direct LLM. However, the result was no longer significant after Holm correction because `0.0825 > 0.05`.

## Main neural-network problem

| Approach | Predictions with ≥90% confidence | Mean confidence | Actual accuracy in that group |
|---|---:|---:|---:|
| Statistics neural network | 112 | 98.3% | 52.7% |
| Statistics + news neural network | 126 | 98.7% | 57.9% |

The neural networks report confidence close to 99% but are correct in only approximately half of those matches. This explains their very high log loss and ECE.

## Summary of conclusions

| Question | Current conclusion |
|---|---|
| Did news improve neural-network accuracy? | Only +1.63 points, without statistical significance |
| Did news improve neural-network probabilities? | No; log loss became worse and Brier did not improve significantly |
| Which approach had the highest accuracy? | Approach 2, with 51.6% |
| Which model produced the best probabilities? | Approach 4 |
| Which model had the best calibration? | Approach 4, with ECE of 0.088 |
| Did any model dominate the baseline? | No, not across every metric |
| What is the main technical problem? | Neural-network overfitting and excessive confidence |
| What is the recommended next step? | A 70/10/20 split, early stopping, a smaller network, stronger regularization and temperature scaling |

## Dissertation-ready conclusion

> Adding LLM-extracted news features produced a small increase in neural-network accuracy, from 50.0% to 51.6%, but the difference was not statistically significant. The direct LLM using statistics and news produced the best probability quality and calibration among the evaluated models. However, the results do not yet demonstrate statistically robust superiority over the remaining approaches and baselines.


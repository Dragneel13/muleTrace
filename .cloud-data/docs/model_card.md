# MuleTrace AI | Phase 3 model card

Team JagteRaho, Incursion 2027 FZ-2. Offline research on synthetic SAML-D events. Predict transaction is_laundering for prioritizing review. No confirmed mule labels exist. Do not use these scores for automated sanctions, account restrictions or assertions of guilt.

## Inputs and versions

The [feature registry](../reports/feature_registry.json) defines exact predictors. The [frozen configuration](../reports/threshold_analysis.json) lists ordered columns for every model, validation cutoffs, selected variant and registry digest. Current and balanced logistic regression use amount, currency_change, hour_of_day and seven source channel indicators. B is behavioural, G graph, T temporal and CTGI adds context to BGT. These are category subsets, so B alone omits hour and currency change. BGT versus CTGI isolates the eight registered context terms. No additional predictors were required.

Only the original temporal benchmark is used. Label alignment uses the stable key. History stops before each timestamp, including ties. IDs and raw time are excluded. No oversampling. The full matrix is float32 with missing history retained as NaN. Current attributes are complete. Logistic uses training means and population scales, balanced class weights, L2 regularization and the default sklearn LBFGS solver. Saved coefficients and scaler are sufficient for inference. Boosters use native missing branches and histogram cuts learned on training only.

## Protocol

The original training window ends May 19, 2023. Search fit 5,801,388 records before April 20 and stopped on April 20 to May 19 using XGBoost aucpr, 60 rounds maximum and patience eight. To bound CPU cost, only the full feature set was searched. Shared settings may favour CTGI. The square root of the negative/positive ratio achieved 0.994423 at round 35 and the ratio achieved 0.999181 at round 59. Refit all six variants sequentially on 6,690,227 events with 59 rounds and scale_pos_weight 6,683,431 / 6,796. See configs/model_config.json for fixed settings. No record sampling before training. Subsample 0.85 is per boosting iteration.

May 20 to July 6 validation selects the highest AP tree for the explanation engine. Each model's high tier starts at its validation maximum F2 threshold, favouring recall. Medium begins at the lower of the validation 99th score percentile and high threshold. Lower scores are low. Only high triggers the static alert. These are illustrative policies without analyst cost estimates. Daily budgets are independent retrospective rankings within each observed calendar day, including partial days, breaking score ties by ascending ID. These rankings require the day to finish and do not promise a live cap.

Test covers July 7 to August 23 after policy freeze. AP sums precision weighted by recall increments. PR area uses trapezoids, as does ROC area. FPR is FP divided by all negatives. Metrics use full score sequences. Display curves retain up to 501 points. Calibration uses 20 equal-width bins on validation with empty bins omitted, plus Brier scores. Weighted sigmoid outputs are uncalibrated. No probability of laundering is exposed. Risk score equals 100 times raw output.

## Explanation and limitations

Native XGBoost TreeSHAP contributions plus bias reconstruct the raw margin before sigmoid. Values reflect model behaviour and correlated predictors can redistribute importance. Global importance averages absolute contributions over 4,096 validation rows sampled uniformly without replacement with seed 2027. Group sums favour larger groups. The example uses the highest margin in that sample. Positive and negative factors describe score changes, never proof. Rare cases can be underrepresented.

Validation slices compare BGT and CTGI at 100 per day. Limited means either endpoint has fewer than five prior events, regular means at least ten prior directed interactions, high GBP means at least 20,000 UK pounds, frequent means at least five sender incidences in 24 hours. Currency uses payment currency. Slices overlap. Interpret small supports cautiously and treat negatives as benchmark labels only. The isolated payroll controls lack aligned source-channel and prior currency histories. Defer them to demo integration.

The synthetic generator has strong regularities. In training 5,946,827 of 6,683,431 negatives repeated a directed pair versus 1,451 of 6,796 positives. Only eight positives had sender activity within the preceding minute. These associations may change substantially in real traffic. Chronological validation cannot eliminate generator bias. No independent Indian deployment validation exists.

Serving requires upstream Phase 2 point-in-time features. Supply exactly the selected keys with None for unavailable values. Missing keys and unknown keys fail closed. Validate current channel vocabulary upstream. Prediction reload tolerance is 1e-6 and reconstructed sigmoid tolerance 1e-5. Rebuilding across library versions or thread counts can change floating-point results. Pin the environment and compare by key. Runtime measurements exclude plotting and tests.

## Interpretation of the frozen run

CTGI won validation AP by about 0.000003 over BGT. This very small advantage reversed on test. The higher CTGI cutoff (0.94719 versus 0.88574 on distinct score scales) produced two false positives and eight misses versus seven and four. Threshold choice affects this comparison. At 50 daily reviews CTGI also found two fewer positives, so a small ranking difference remains. Both saturated recall at 100 and 200. No general context advantage is established.

At 100 reviews per validation day, both models had 3,364 false positives. CTGI shifted false positives away from regular pairs and cross-border transfers toward low-history accounts and sterling transactions. It reduced frequent-account false positives from 34 to 30 but raised high-value sterling false positives from 660 to 678. The contextual terms often summarize counts already available to BGT. Their grouped absolute SHAP sum was 0.79 versus 4.58 for graph features. Redundancy and near-ceiling performance are plausible explanations, not causal findings. The validation Brier score was slightly worse for CTGI than BGT. No calibration transform was fitted. Review the reliability plot before considering any probability interpretation.

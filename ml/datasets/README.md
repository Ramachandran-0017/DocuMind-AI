# Synthetic English documents
The project authors release the generated CSV under CC0 1.0. No personal or customer data is used. Each of eight classes combines pairs of ten hand-written fragments with a random extra fragment and a fictional organization. See training/train.py for seed and cleaning. There are 45 examples per class before deduplication. Mixed signals intentionally introduce ambiguity.

The split is stratified by example. Vocabulary and phrase templates recur across splits. Even strong scores here cannot establish accuracy on real layouts, scans, longer prose, rare types or different languages. Use independently labelled, licensed template-disjoint data before deployment. “Other” and a margin rule provide limited rejection, not calibrated probabilities.

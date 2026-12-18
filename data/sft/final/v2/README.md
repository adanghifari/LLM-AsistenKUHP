# Dataset Q&A fine-tuning final — v2

Status: dataset/schema/provenance checks are ready for a new training run. This does not claim that the model has been retrained or improved.

- Train: 1165 records; validation: 161 records; maximum sequence length: 1024.
- It retains source-grounded supported lookups, adds 100 needs_facts and 100 out_of_scope training examples, and adds behavior examples to validation.
- Every row uses the current runtime system prompt. Original rows that exceed the 1,024-token limit after this prompt update are excluded and listed in manifest.json.
- The five behavior-validation article groups are removed from training and remain validation-only. Broad benchmark and exact-lookup heldout articles are excluded from synthetic data.
- v1 files remain unchanged and are retained for provenance. The next run must start from the base Qwen3-4B model; do not resume attempt-003 or load its adapter.

No human or legal-expert review was performed. Synthetic examples are for model behavior training, not authoritative legal advice.

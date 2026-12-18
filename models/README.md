# Versioned inference artifacts are intentionally tracked because they are small
# and make the API runnable and testable without retraining.
#
# v1.0.0 contains the selected XGBoost pipeline, preprocessor, metadata, metrics,
# training configuration, feature metadata, and global SHAP summary. Binary
# artifacts must only be loaded from trusted sources; SHA-256 integrity is checked
# by src.models.artifacts.load_model_bundle before deserialization.
#
# Future experiment outputs and temporary checkpoints should be placed outside
# this directory or matched by the `*.tmp` ignore rules in the repository root.

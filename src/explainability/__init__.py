"""SHAP-based model explanation components."""

from src.explainability.shap_service import ShapExplainer, global_importance

__all__ = ["ShapExplainer", "global_importance"]
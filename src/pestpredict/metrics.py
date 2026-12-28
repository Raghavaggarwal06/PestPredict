import numpy as np


def confusion(target, prediction, valid=None):
    target, prediction = np.asarray(target), np.asarray(prediction)
    if target.shape != prediction.shape:
        raise ValueError("Metric shape mismatch")
    if valid is None:
        valid = np.ones(target.shape, bool)
    return np.bincount(2 * target[valid].astype(int) + prediction[valid].astype(int), minlength=4).reshape(
        2, 2
    )


def summarize(matrix):
    tn, fp, fn, tp = np.asarray(matrix).ravel().tolist()

    def ratio(n, d):
        return float(n / d) if d else None

    n = tn + fp + fn + tp
    return {
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "iou": ratio(tp, tp + fp + fn),
        "weed_prevalence": ratio(tp + fn, n),
        "predicted_coverage": ratio(tp + fp, n),
        "valid_pixels": n,
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "confusion_order": "rows=true [non-weed, weed]; columns=predicted [non-weed, weed]",
        "undefined_metrics": "null when denominator is zero",
    }

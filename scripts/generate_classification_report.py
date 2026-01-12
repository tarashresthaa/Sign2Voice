#!/usr/bin/env python3
"""
Generate classification report JSON and confusion matrix / precision-recall charts.

Usage examples:
  - From numpy arrays (.npy):
      python scripts/generate_classification_report.py --y-true data/y_true.npy --y-pred data/y_pred.npy

  - From CSV with columns 'y_true' and 'y_pred':
      python scripts/generate_classification_report.py --csv predictions.csv --y-true-col y_true --y-pred-col y_pred

  - Provide class names (optional):
      python scripts/generate_classification_report.py --y-true y_true.npy --y-pred y_pred.npy --classes models/landmark_classes.json

Outputs (default `metrics/`):
  - metrics/classification_report.json
  - metrics/confusion_matrix.png
  - metrics/precision_recall_bar_chart.png
"""

import argparse
import json
import os
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix


def load_labels_from_npy(path):
    return np.load(path, allow_pickle=True)


def load_labels_from_csv(path, y_true_col, y_pred_col):
    import csv
    y_true = []
    y_pred = []
    with open(path, newline='', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            y_true.append(r[y_true_col])
            y_pred.append(r[y_pred_col])
    return np.array(y_true), np.array(y_pred)


def ensure_outdir(outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)


def write_classification_report_json(report_dict, outpath: Path):
    with open(outpath, 'w', encoding='utf-8') as fh:
        json.dump(report_dict, fh, indent=2, ensure_ascii=False)


def plot_confusion_matrix(cm, classes, outpath: Path):
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=classes, yticklabels=classes)
    plt.ylabel('Actual')
    plt.xlabel('Predicted')
    plt.title('Confusion Matrix')
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def plot_precision_recall(report_dict, classes, outpath: Path):
    # Collect precision & recall for classes only (skip macro/weighted/accuracy entries)
    precision = []
    recall = []
    labels = []
    for cls in classes:
        metrics = report_dict.get(cls)
        if metrics is None:
            # If class label keys are ints in report, coerce
            metrics = report_dict.get(str(cls))
        if metrics is None:
            continue
        precision.append(metrics.get('precision', 0.0))
        recall.append(metrics.get('recall', 0.0))
        labels.append(str(cls))

    x = np.arange(len(labels))
    width = 0.35
    plt.figure(figsize=(max(8, len(labels) * 0.25), 6))
    plt.bar(x - width/2, precision, width, label='Precision')
    plt.bar(x + width/2, recall, width, label='Recall')
    plt.xticks(x, labels, rotation=90)
    plt.ylabel('Score')
    plt.title('Precision and Recall per Class')
    plt.legend()
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def main():
    p = argparse.ArgumentParser(description='Generate classification report and confusion matrix')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--csv', help='CSV file containing true/pred columns')
    group.add_argument('--y-true', help='Path to numpy .npy file or generic file for true labels')
    p.add_argument('--y-true-col', default='y_true', help='CSV column name for true labels')
    p.add_argument('--y-pred', help='Path to numpy .npy file or generic file for predicted labels')
    p.add_argument('--y-pred-col', default='y_pred', help='CSV column name for predicted labels')
    p.add_argument('--classes', help='Optional JSON file with class names (list)')
    p.add_argument('--outdir', default='metrics', help='Output directory for report and images')
    args = p.parse_args()

    outdir = Path(args.outdir)
    ensure_outdir(outdir)

    # Load labels
    if args.csv:
        y_true, y_pred = load_labels_from_csv(args.csv, args.y_true_col, args.y_pred_col)
    else:
        if not args.y_pred:
            raise SystemExit('When not using --csv, both --y-true and --y-pred must be provided')
        y_true = load_labels_from_npy(args.y_true)
        y_pred = load_labels_from_npy(args.y_pred)

    # Try to coerce numpy object arrays to basic lists/strings/ints
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    # Load classes if provided; otherwise infer from labels (sorted)
    if args.classes and os.path.exists(args.classes):
        with open(args.classes, 'r', encoding='utf-8') as fh:
            classes = json.load(fh)
    else:
        classes = sorted(list(map(str, sorted(set(list(y_true) + list(y_pred))))))

    # Generate classification report
    report = classification_report(y_true, y_pred, labels=None, target_names=None, output_dict=True, zero_division=0)
    report_path = outdir / 'classification_report.json'
    write_classification_report_json(report, report_path)

    # Confusion matrix (map classes to indices in case labels are strings/ints)
    # We will use the 'classes' list inferred above as tick labels
    # Map labels to indices
    label_to_index = {str(lbl): i for i, lbl in enumerate(classes)}
    y_true_idx = [label_to_index.get(str(v), -1) for v in y_true]
    y_pred_idx = [label_to_index.get(str(v), -1) for v in y_pred]

    # Filter out unknown labels (-1)
    filtered_pairs = [(t, p) for t, p in zip(y_true_idx, y_pred_idx) if t >= 0 and p >= 0]
    if not filtered_pairs:
        raise SystemExit('No overlapping labels between predictions and provided/inferred classes')
    y_true_idx, y_pred_idx = zip(*filtered_pairs)

    cm = confusion_matrix(y_true_idx, y_pred_idx, labels=list(range(len(classes))))
    cm_path = outdir / 'confusion_matrix.png'
    plot_confusion_matrix(cm, classes, cm_path)

    pr_path = outdir / 'precision_recall_bar_chart.png'
    plot_precision_recall(report, classes, pr_path)

    print(f'Wrote: {report_path}')
    print(f'Wrote: {cm_path}')
    print(f'Wrote: {pr_path}')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
SmartPrice AI — Exploratory Data Analysis
================================================================
Produces the EDA charts used by the ML Insights dashboard and the project
report, from the real dataset:
  * price category distribution
  * brand-wise variant distribution
  * average listed price by category
  * RAM / battery / processor tier vs price category
  * display type distribution
  * numeric feature correlation heatmap
"""
from __future__ import annotations

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm

for fp in ("/usr/share/fonts/truetype/chinese/NotoSansSC-Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Noto Sans SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
EDA_DIR = os.path.join(HERE, "eda_output")

CLASS_LABELS = ["<10k", "10k–20k", "20k–35k", "35k–50k", "50k–80k", "80k+"]


def main():
    os.makedirs(EDA_DIR, exist_ok=True)
    df = pd.read_csv(os.path.join(HERE, "dataset", "smartphones_india.csv"))
    palette = ["#8b5cf6", "#6366f1", "#3b82f6", "#0ea5e9", "#06b6d4", "#f59e0b"]

    # 1. price class distribution
    counts = df["price_category"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(8, 4.6), constrained_layout=True)
    bars = ax.bar(CLASS_LABELS, counts.values, color=palette)
    ax.bar_label(bars, fontsize=10)
    ax.set_title("Smartphone variants per price category")
    ax.set_ylabel("Variants")
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(os.path.join(EDA_DIR, "eda_class_distribution.png"), dpi=150)
    plt.close(fig)

    # 2. brand distribution (top 12)
    brands = df["brand"].value_counts().head(12)
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    bars = ax.barh(brands.index[::-1], brands.values[::-1], color="#7c3aed")
    ax.bar_label(bars, fontsize=9)
    ax.set_title("Variants per brand (top 12)")
    ax.set_xlabel("Variants")
    ax.grid(axis="x", alpha=0.25)
    fig.savefig(os.path.join(EDA_DIR, "eda_brand_distribution.png"), dpi=150)
    plt.close(fig)

    # 3. average price by category
    avg = df.groupby("price_category")["price_inr"].mean()
    fig, ax = plt.subplots(figsize=(8, 4.6), constrained_layout=True)
    bars = ax.bar(CLASS_LABELS, avg.values, color=palette)
    ax.bar_label(bars, fmt="₹%.0f", fontsize=9)
    ax.set_title("Average listed price per category")
    ax.set_ylabel("INR")
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(os.path.join(EDA_DIR, "eda_avg_price.png"), dpi=150)
    plt.close(fig)

    # 4. RAM / battery / tier vs class (side-by-side)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), constrained_layout=True)
    grouped = df.groupby("price_category")
    axes[0].bar(CLASS_LABELS, grouped["ram_gb"].mean(), color=palette)
    axes[0].set_title("Mean RAM (GB)")
    axes[1].bar(CLASS_LABELS, grouped["battery_mah"].mean(), color=palette)
    axes[1].set_title("Mean battery (mAh)")
    axes[2].bar(CLASS_LABELS, grouped["processor_tier"].mean(), color=palette)
    axes[2].set_title("Mean processor tier (1–8)")
    for ax in axes:
        ax.tick_params(axis="x", rotation=35, labelsize=8)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Specification profile per price category")
    fig.savefig(os.path.join(EDA_DIR, "eda_specs_by_class.png"), dpi=150)
    plt.close(fig)

    # 5. display type distribution
    disp = df["display_type"].value_counts()
    fig, ax = plt.subplots(figsize=(7.5, 4.2), constrained_layout=True)
    bars = ax.bar(disp.index, disp.values, color=["#8b5cf6", "#3b82f6", "#f59e0b"][:len(disp)])
    ax.bar_label(bars, fontsize=10)
    ax.set_title("Display technology distribution")
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(os.path.join(EDA_DIR, "eda_display_types.png"), dpi=150)
    plt.close(fig)

    # 6. correlation heatmap of numeric features + price
    num = df[["ram_gb", "storage_gb", "battery_mah", "primary_camera_mp",
              "selfie_camera_mp", "processor_tier", "brightness_nits",
              "charging_watts", "refresh_rate_hz", "price_inr"]].corr()
    fig, ax = plt.subplots(figsize=(9, 7.5), constrained_layout=True)
    im = ax.imshow(num, cmap="coolwarm", vmin=-1, vmax=1)
    labels = ["RAM", "Storage", "Battery", "Main cam", "Selfie cam", "Tier",
              "Brightness", "Charging", "Refresh", "Price"]
    ax.set_xticks(range(len(labels)), labels, rotation=40, ha="right", fontsize=9)
    ax.set_yticks(range(len(labels)), labels, fontsize=9)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{num.iloc[i, j]:.2f}", ha="center", va="center",
                    fontsize=7.5, color="black" if abs(num.iloc[i, j]) < 0.6 else "white")
    ax.set_title("Correlation between specifications and price")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(os.path.join(EDA_DIR, "eda_correlation.png"), dpi=150)
    plt.close(fig)

    print("EDA charts saved to", EDA_DIR)


if __name__ == "__main__":
    main()

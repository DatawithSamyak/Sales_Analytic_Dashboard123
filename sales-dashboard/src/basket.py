"""
basket.py
Market Basket Analysis module for the Retail Sales Intelligence Platform.
Implements:
1. Apriori algorithm and association rules mining (Support, Confidence, Lift) using mlxtend.
2. Fast co-occurrence fallback for large item transaction sets.
3. Interactive "Frequently Bought Together" product recommendation engine.
"""

from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
import numpy as np


def generate_market_basket_rules(
    df: pd.DataFrame,
    item_col: str = "sub_category",
    min_support: float = 0.01,
    min_confidence: float = 0.15,
    min_lift: float = 1.05
) -> pd.DataFrame:
    """
    Executes Market Basket Analysis to extract association rules (Antecedent -> Consequent).

    Parameters:
    - df: Transaction DataFrame with order_id and item_col (e.g. sub_category or product).
    - item_col: Column to group items by ('sub_category' recommended for high confidence rules, or 'product').
    - min_support: Minimum frequency threshold for an itemset.
    - min_confidence: Minimum conditional probability of Consequent given Antecedent.
    - min_lift: Minimum lift indicating positive correlation (> 1.0).

    Returns:
    - Formatted rules DataFrame sorted by lift descending.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    # Filter to orders with multiple items to find actual associations
    order_item_counts = df.groupby("order_id")[item_col].nunique()
    multi_item_orders = order_item_counts[order_item_counts >= 2].index
    
    if len(multi_item_orders) == 0:
        return pd.DataFrame()

    df_filtered = df[df["order_id"].isin(multi_item_orders)]

    try:
        from mlxtend.frequent_patterns import apriori, association_rules

        # Pivot to binary one-hot encoded transaction matrix
        basket = (
            df_filtered.groupby(["order_id", item_col])[item_col]
            .count()
            .unstack()
            .fillna(0)
        )
        basket_bool = basket.map(lambda x: True if x > 0 else False)

        frequent_itemsets = apriori(
            basket_bool,
            min_support=min_support,
            use_colnames=True,
            max_len=3
        )

        if frequent_itemsets.empty:
            return pd.DataFrame()

        rules = association_rules(
            frequent_itemsets,
            metric="lift",
            min_threshold=min_lift
        )

        if rules.empty:
            return pd.DataFrame()

        # Filter by confidence
        rules = rules[rules["confidence"] >= min_confidence].copy()

        # Format string columns
        rules["antecedents_str"] = rules["antecedents"].apply(lambda x: ", ".join(list(x)))
        rules["consequents_str"] = rules["consequents"].apply(lambda x: ", ".join(list(x)))
        rules["rule_str"] = rules["antecedents_str"] + "  ➔  " + rules["consequents_str"]

        rules["support"] = rules["support"].round(4)
        rules["confidence"] = rules["confidence"].round(4)
        rules["lift"] = rules["lift"].round(3)
        rules["leverage"] = rules["leverage"].round(4)
        rules["conviction"] = rules["conviction"].replace(np.inf, 99.0).round(2)

        return rules.sort_values("lift", ascending=False).reset_index(drop=True)

    except Exception:
        # High-performance native co-occurrence fallback
        return _cooccurrence_rules_fallback(df_filtered, item_col, min_support, min_confidence, min_lift)


def _cooccurrence_rules_fallback(
    df: pd.DataFrame,
    item_col: str,
    min_support: float,
    min_confidence: float,
    min_lift: float
) -> pd.DataFrame:
    """Native Python co-occurrence calculation ensuring robust results without dependency crashes."""
    order_groups = df.groupby("order_id")[item_col].unique()
    total_orders = len(order_groups)

    from collections import Counter
    from itertools import permutations

    item_counts = Counter()
    pair_counts = Counter()

    for items in order_groups:
        for item in items:
            item_counts[item] += 1
        for p1, p2 in permutations(items, 2):
            pair_counts[(p1, p2)] += 1

    records = []
    for (ant, con), pair_freq in pair_counts.items():
        support = pair_freq / total_orders
        if support < min_support:
            continue
        ant_freq = item_counts[ant]
        con_freq = item_counts[con]
        confidence = pair_freq / ant_freq
        if confidence < min_confidence:
            continue
        expected_prob = con_freq / total_orders
        lift = confidence / expected_prob if expected_prob > 0 else 0
        if lift < min_lift:
            continue

        records.append({
            "antecedents_str": ant,
            "consequents_str": con,
            "rule_str": f"{ant}  ➔  {con}",
            "support": round(support, 4),
            "confidence": round(confidence, 4),
            "lift": round(lift, 3),
            "leverage": round(support - ((ant_freq/total_orders) * expected_prob), 4),
            "conviction": round((1 - expected_prob) / (1 - confidence + 1e-6), 2)
        })

    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records).sort_values("lift", ascending=False).reset_index(drop=True)


def get_frequently_bought_together(
    rules_df: pd.DataFrame,
    selected_item: str,
    top_n: int = 5
) -> List[Dict[str, Any]]:
    """
    Retrieves top recommended complementary items for a chosen product or subcategory.
    """
    if rules_df is None or rules_df.empty or "antecedents_str" not in rules_df.columns:
        return []

    # Find matching rules where selected_item is in antecedent
    matches = rules_df[rules_df["antecedents_str"].str.contains(selected_item, case=False, regex=False)]
    if matches.empty:
        return []

    recommendations = []
    for _, r in matches.head(top_n).iterrows():
        recommendations.append({
            "recommended_item": r["consequents_str"],
            "rule": r["rule_str"],
            "confidence_pct": round(r["confidence"] * 100.0, 1),
            "lift_multiplier": r["lift"],
            "support_pct": round(r["support"] * 100.0, 2),
            "business_note": f"Customers buying {selected_item} are {r['lift']:.1f}x more likely to also add {r['consequents_str']}."
        })
    return recommendations

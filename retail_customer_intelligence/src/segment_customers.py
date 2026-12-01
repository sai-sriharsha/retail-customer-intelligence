"""RFM customer segmentation using K-Means."""
from pathlib import Path
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import joblib

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

def main():
    path = DATA / "customer_rfm.csv"
    if not path.exists():
        raise FileNotFoundError("Run `python src/prepare_data.py` first.")
    rfm = pd.read_csv(path)
    features = ["Recency", "Frequency", "Monetary"]
    X = rfm[features].clip(lower=0).copy()
    # Reduce skew in frequency and spend before standardization.
    import numpy as np
    X["Frequency"] = np.log1p(X["Frequency"])
    X["Monetary"] = np.log1p(X["Monetary"])
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    model = KMeans(n_clusters=4, random_state=42, n_init=20)
    rfm["Cluster"] = model.fit_predict(X_scaled)

    # Give clusters business-friendly labels based on their average spend/frequency.
    summary = rfm.groupby("Cluster").agg(
        Customers=("CustomerID", "count"),
        AvgRecency=("Recency", "mean"),
        AvgFrequency=("Frequency", "mean"),
        AvgMonetary=("Monetary", "mean")
    )
    rank = summary["AvgMonetary"].rank(method="first", ascending=False).astype(int)
    labels = {cluster: ("High Value" if r == 1 else
                        "Potential Loyalist" if r == 2 else
                        "Needs Attention" if r == 3 else "Low Engagement")
              for cluster, r in rank.items()}
    rfm["Segment"] = rfm["Cluster"].map(labels)
    rfm.to_csv(DATA / "customer_segments.csv", index=False)
    summary.reset_index().to_csv(DATA / "segment_summary.csv", index=False)
    joblib.dump({"model": model, "scaler": scaler, "features": features}, DATA / "rfm_kmeans.joblib")
    if len(set(rfm["Cluster"])) > 1 and len(rfm) > 4:
        print(f"Silhouette score: {silhouette_score(X_scaled, rfm['Cluster']):.3f}")
    print("Customer segments saved to data/processed/customer_segments.csv")

if __name__ == "__main__":
    main()

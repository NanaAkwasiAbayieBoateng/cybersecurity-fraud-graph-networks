"""
Production graph features on several million transactions — single-machine demo.

Pattern this demonstrates (Section 5.1.6 of Chapter 5):
  1. Collapse transactions to distinct (account, device) EDGES first.
     Never self-join the raw transaction table — that is where blow-ups happen.
  2. Compute degree / shared-entity / 2-hop features on the edge table with SQL.
  3. Join features back to transactions for training, or write them to a
     feature store / Redis for scoring.

Run:  pip install -r code/requirements.txt   &&   python code/graph_features_production_demo.py
Swap the synthetic generator for read_parquet('transactions/*.parquet') in real use.
"""
import time
import duckdb
import numpy as np

N_TXN = 3_000_000
N_ACCOUNTS = 300_000
N_DEVICES = 400_000
rng = np.random.default_rng(7)

t0 = time.perf_counter()
account = rng.integers(0, N_ACCOUNTS, N_TXN)
# Most accounts stick to 1-2 devices; a small ring shares devices across accounts.
device = (account * 2654435761 % N_DEVICES + rng.integers(0, 2, N_TXN)) % N_DEVICES
ring = rng.random(N_TXN) < 0.002                      # 0.2% planted shared-device ring
device[ring] = rng.integers(0, 500, ring.sum())       # 500 hot devices, many accounts
amount = np.round(rng.lognormal(3.5, 1.0, N_TXN), 2)
print(f"generated {N_TXN:,} transactions in {time.perf_counter()-t0:.1f}s")

con = duckdb.connect()
con.register("txn", {"account_id": account, "device_id": device, "amount": amount})

t0 = time.perf_counter()
features = con.execute("""
WITH edges AS (                       -- step 1: collapse to distinct edges
    SELECT DISTINCT account_id, device_id FROM txn
),
device_stats AS (                     -- degree on the device side
    SELECT device_id,
           COUNT(*)        AS accounts_per_device,
           COUNT(*) - 1    AS other_accounts_on_device
    FROM edges GROUP BY device_id
),
account_stats AS (                    -- degree on the account side
    SELECT account_id, COUNT(*) AS devices_per_account
    FROM edges GROUP BY account_id
),
two_hop AS (                          -- account -> device -> other accounts
    SELECT e.account_id,
           COUNT(DISTINCT e2.account_id) - 1 AS two_hop_accounts_via_device
    FROM edges e
    JOIN edges e2 USING (device_id)
    GROUP BY e.account_id
)
SELECT a.account_id,
       a.devices_per_account,
       t.two_hop_accounts_via_device,
       MAX(d.accounts_per_device) AS max_accounts_on_any_of_my_devices
FROM account_stats a
JOIN two_hop t USING (account_id)
JOIN edges e USING (account_id)
JOIN device_stats d USING (device_id)
GROUP BY a.account_id, a.devices_per_account, t.two_hop_accounts_via_device
""").fetchdf()
elapsed = time.perf_counter() - t0

print(f"edge collapse + degree + 2-hop features for {len(features):,} accounts "
      f"in {elapsed:.1f}s (single machine, DuckDB)")
print("\nMost connected accounts (the planted ring should surface here):")
print(features.nlargest(5, "two_hop_accounts_via_device").to_string(index=False))
print("\nFeature summary:")
print(features.describe().round(2).to_string())

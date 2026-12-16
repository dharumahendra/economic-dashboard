# ml/ — Training & evaluasi model (Python)

Melatih model sendiri dari data historis di lake: fitur `as_of` (bebas look-ahead), backtest
rolling-origin, perbandingan dengan baseline, interval konformal, lalu ekspor model ke ONNX untuk
dijalankan oleh `inference/`.

- **Teknologi:** Python 3.12 + uv, scikit-learn, LightGBM, statsmodels, MAPIE, PyTorch, Transformers,
  MLflow (lokal).
- **Tempat training:** laptop untuk model klasik; Kaggle (GPU gratis) untuk deep learning.
- **Mulai diisi:** SP-2 (Ledger + MLOps) dan SP-3 (model pertama: Rupiah Radar).
- **Rincian:** [`docs/PLAN.md`](../docs/PLAN.md) §7 (protokol ML).

File model (`*.onnx`, `*.pt`, dll.) dan folder `mlruns/` tidak di-commit; model disimpan di model
repo Hugging Face.

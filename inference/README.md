# inference/ — Serving model (Rust)

Menjalankan model ONNX hasil `ml/`: inferensi harian yang menulis prediksi ke Prediction Ledger di
Neon, dan modul WebAssembly untuk simulator yang berjalan langsung di browser.

- **Teknologi:** Rust (Cargo workspace), `ort` (ONNX Runtime), `tract` + `wasm-bindgen` untuk WASM.
- **Crate yang direncanakan:** `i360-infer` (binary harian), `i360-sim-wasm` (simulator, SP-9).
- **Mulai diisi:** SP-4 (Rust serving).
- **Rincian:** [`docs/PLAN.md`](../docs/PLAN.md) §5 (arsitektur) dan §7.7 (ekspor ONNX).

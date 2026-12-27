
# Training HARCH-ZERO on Kaggle

1. Create a Kaggle notebook with **GPU T4 x2** (or better) enabled.
2. Add this repository and `HarchSecurity/datasets` as notebook inputs
   (File -> Add Input -> GitHub).
3. Set `HARCH_BASE_MODEL` if you want a different base snapshot.
4. Run:

```bash
!pip -q install -r /kaggle/input/model-zero/requirements.txt

!python /kaggle/input/model-zero/training/train_qlora.py \
    --config /kaggle/input/model-zero/configs/zero_v01_qlora.yaml
```

The adapter is written to `/kaggle/working/runs/zero_v0.1` — download it and
open a PR against this repository (or push to Hugging Face with the
`harchsecurity` org account) with the run card filled in.

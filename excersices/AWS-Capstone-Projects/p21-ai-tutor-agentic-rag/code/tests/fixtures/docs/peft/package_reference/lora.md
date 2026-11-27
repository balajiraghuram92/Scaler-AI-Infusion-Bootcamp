# LoRA

> FICTIONAL TEST PAGE. Made up for offline tests. It is not the PEFT documentation.

LoRA adds small low-rank matrices to frozen layers, so only those matrices are trained.

<!-- licence comment that the cleaner must remove -->

## Usage

Set the rank `r` and the scale `lora_alpha` in `LoraConfig`. A higher rank gives more trainable parameters and more memory use. The update is scaled by `lora_alpha` divided by `r`.

```python
from peft import LoraConfig

# attach the adapters to the attention projections
config = LoraConfig(r=16, lora_alpha=32, target_modules=["q_proj", "v_proj"])
```

## Merging

Call `merge_and_unload` to fold the adapter weights into the base model. The result is a normal model with no adapter overhead at inference time.

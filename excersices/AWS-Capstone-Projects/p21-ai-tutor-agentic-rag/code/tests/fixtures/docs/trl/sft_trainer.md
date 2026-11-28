# SFT Trainer

> FICTIONAL TEST PAGE. Made up for offline tests. It is not the TRL documentation.

`SFTTrainer` fine-tunes a model on examples of the answer you want it to give.

## Dataset format

Use a `prompt` and a `completion` column in each row, or a single `text` column.

```python
from trl import SFTTrainer

trainer = SFTTrainer(model="my-model", train_dataset=dataset)
```

# DPO Trainer

> FICTIONAL TEST PAGE. Made up for offline tests. It is not the TRL documentation.

`DPOTrainer` learns from preferences. Each row has a `prompt`, a `chosen` answer and a `rejected` answer.

## Dataset format

Each row needs `prompt`, `chosen` and `rejected`. Training raises the probability of `chosen` over `rejected`.

## Loss

The DPO loss compares the policy with a frozen reference model. The `beta` value controls how far the policy may move away from that reference.

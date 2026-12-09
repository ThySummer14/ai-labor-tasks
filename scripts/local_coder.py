"""Re-run two fixed-order, four-choice judgments with a pinned local MLX model."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from pilot import ROOT, read_csv, write_csv

MODEL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
REVISION = "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"
WEIGHTS_SHA256 = "0979f33d1bc58afcf696d13f57977644e7b11a6f0eec3e631d8e9463d18c0717"
DEFINITIONS = {
    "D": "原文要求的主要交付物可由模型根据给定资料直接起草，由人复核。",
    "A": "模型能做一个与原文直接相关的具体文字或分析环节，整项任务还需要人实施、沟通、核验或操作。",
    "N": "任务明确，但主要是操作实物或履行职责，找不到可单独交给文本模型的具体环节。",
    "U": "描述缺少关键动作、输入或交付物，合理解读会跨越上述类别。",
}


def prompt(row, order):
    choices = "\n".join(f"{k} {DEFINITIONS[k]}" for k in order)
    return (
        "对下列一条职业任务做社会科学编码。设想劳动者可以提供已有且获准的文字和表格。"
        "模型只能收发文本，没有传感器、机器人、电话、业务系统写入权或签字权。"
        "阅读整条英文任务，只按原文动作判断。泛泛提供建议不算具体环节，不能自行添加写报告等工作。\n"
        f"{choices}\n职业：{row['occupation_en']}\n任务：{row['task']}\n"
        "选择最合适的一类，只回答一个字母。"
    )


def run(model_dir, output):
    import mlx.core as mx
    from mlx_lm import load

    with (model_dir / "model.safetensors").open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != WEIGHTS_SHA256:
        raise ValueError("模型权重与固定版本的 SHA-256 不同。")
    model, tokenizer = load(str(model_dir.resolve()), tokenizer_config={"trust_remote_code": False})
    labels = tuple(DEFINITIONS)
    ids = []
    for label in labels:
        encoded = tokenizer.encode(label, add_special_tokens=False)
        if len(encoded) != 1 or tokenizer.decode(encoded) != label:
            raise ValueError(f"候选字母 {label} 需要单一 token。")
        ids.append(encoded[0])
    dataset = ROOT / "results/sample.csv"
    rows = read_csv(dataset)
    output.mkdir(parents=True, exist_ok=True)
    responses = []
    for order in ("DANU", "UNAD"):
        for i, row in enumerate(rows, 1):
            messages = [{"role": "user", "content": prompt(row, order)}]
            tokens = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
            logits = model(mx.array([tokens]))[0, -1, ids].astype(mx.float32).tolist()
            label = labels[max(range(len(labels)), key=logits.__getitem__)]
            responses.append(dict(sample_id=row["sample_id"], order=order, label=label,
                                  **{f"logit_{k}": v for k, v in zip(labels, logits)}))
            if i % 25 == 0:
                print(f"{order} {i}/{len(rows)}", flush=True)
    write_csv(output / "qwen_choices.csv", responses)
    meta = dict(model=MODEL, revision=REVISION, weights_sha256=digest,
                sample_sha256=hashlib.sha256(dataset.read_bytes()).hexdigest(),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                packages={k: version(k) for k in ("mlx", "mlx-lm", "transformers")},
                token_ids=dict(zip(labels, ids)), choice_orders=["DANU", "UNAD"],
                method="greedy maximum over four next-token logits; one task per fresh prompt")
    (output / "qwen_run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "results/round1")
    args = parser.parse_args()
    run(args.model_dir, args.output)

"""Post-hoc control: let the same local model generate freely from the full vocabulary."""
import argparse
import hashlib
import re
from pathlib import Path

from local_coder import WEIGHTS_SHA256, prompt
from pilot import ROOT, read_csv, write_csv


def run(model_dir, output):
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    with (model_dir / "model.safetensors").open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != WEIGHTS_SHA256:
            raise ValueError("模型权重与主实验不同。")
    model, tokenizer = load(str(model_dir.resolve()), tokenizer_config={"trust_remote_code": False})
    sampler = make_sampler(temp=0.0)
    rows = read_csv(ROOT / "results/sample.csv")
    results = []
    for order in ("DANU", "UNAD"):
        for i, row in enumerate(rows, 1):
            messages = [{"role": "user", "content": prompt(row, order)}]
            tokens = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
            response = generate(model, tokenizer, prompt=tokens, max_tokens=8, sampler=sampler, verbose=False)
            match = re.fullmatch(r"([DANU])[.。!！]?", response.strip())
            results.append(dict(sample_id=row["sample_id"], order=order, raw_response=response,
                                label=match[1] if match else "invalid"))
            if i % 25 == 0:
                print(f"{order} {i}/{len(rows)}", flush=True)
    write_csv(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "results/round1/qwen_free_decode.csv")
    args = parser.parse_args()
    run(args.model_dir, args.output)

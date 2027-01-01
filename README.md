# dataset-lint

Lint instruction and chat fine-tuning datasets for malformed messages, duplicates, leakage, PII and weak labels.

![CI](https://github.com/piolpro/dataset-lint/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

`dataset-lint` validates JSONL fine-tuning data before training. It finds structural errors, exact/near duplicates, empty responses, invalid roles, train/eval leakage and common PII or secret patterns with stable rule IDs.

## Features

- OpenAI chat-format and instruction/response format validation
- Exact duplicate and cross-split leakage detection
- PII and secret pattern warnings
- Severity-ranked JSON/text reports
- CI-friendly `--fail-on` threshold

## Install

```bash
pip install .
```

For development, clone the repository and run it directly:

```bash
python -m pip install -e .
```

## Quick start

```bash
dataset-lint lint train.jsonl --fail-on error
dataset-lint compare train.jsonl eval.jsonl --fail-on leakage
```

Lint findings include the original source line. Parsing and record-shape errors do not stop the rest of the file from being checked. `compare` ignores unparseable rows or rows with no usable record structure; run `lint` on each split to see validation findings. Both `response` and `output` are recognized for instruction datasets.

## Test

```bash
python -m unittest discover -s tests -v
```

The core library uses only the Python standard library unless explicitly documented otherwise.

## License

MIT. See [LICENSE](LICENSE).

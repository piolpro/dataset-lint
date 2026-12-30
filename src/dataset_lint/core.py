import hashlib
import json
import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SECRET_RE = re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b")
_INVALID_JSON = object()
VALID_ROLES = {"system", "user", "assistant", "tool"}
SEVERITY_ORDER = {"info": 0, "warning": 1, "error": 2, "leakage": 3}


def finding(rule, severity, message, line=None):
    return {"rule": rule, "severity": severity, "message": message, "line": line}


def canonical_text(record):
    if "messages" in record:
        return "\n".join(str(m.get("content", "")) for m in record.get("messages", []) if isinstance(m, dict))
    return str(record.get("instruction", "")) + "\n" + str(record.get("input", "")) + "\n" + str(record.get("output", record.get("response", "")))


def validate_record(record):
    findings = []
    if not isinstance(record, dict):
        return [finding("DL001", "error", "record must be a JSON object")]
    if "messages" in record:
        messages = record["messages"]
        if not isinstance(messages, list) or not messages:
            findings.append(finding("DL002", "error", "messages must be a non-empty list"))
        else:
            for index, message in enumerate(messages):
                if not isinstance(message, dict):
                    findings.append(finding("DL003", "error", "message {} must be an object".format(index)))
                    continue
                role = message.get("role")
                if not isinstance(role, str) or role not in VALID_ROLES:
                    findings.append(finding("DL004", "error", "message {} has invalid role".format(index)))
                if not str(message.get("content", "")).strip():
                    findings.append(finding("DL005", "warning", "message {} has empty content".format(index)))
    else:
        if not str(record.get("instruction", "")).strip():
            findings.append(finding("DL006", "error", "instruction is missing or empty"))
        if not str(record.get("output", record.get("response", ""))).strip():
            findings.append(finding("DL007", "warning", "output/response is missing or empty"))
    if not _can_fingerprint(record):
        return findings
    text = canonical_text(record)
    if EMAIL_RE.search(text):
        findings.append(finding("DL101", "warning", "record contains an email-like value"))
    if SECRET_RE.search(text):
        findings.append(finding("DL102", "error", "record contains a secret-like token"))
    return findings


def load_jsonl(path):
    records = []
    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if line.strip():
                try:
                    records.append((line_number, json.loads(line)))
                except json.JSONDecodeError:
                    records.append((line_number, _INVALID_JSON))
    return records


def _can_fingerprint(record):
    if not isinstance(record, dict):
        return False
    if "messages" in record:
        messages = record["messages"]
        return isinstance(messages, list) and bool(messages) and all(isinstance(m, dict) for m in messages)
    return "instruction" in record


def fingerprint(record):
    return hashlib.sha256(canonical_text(record).strip().encode("utf-8")).hexdigest()


def lint_records(records):
    findings = []
    seen = {}
    for line_number, record in records:
        if record is _INVALID_JSON:
            findings.append(finding("DL000", "error", "invalid JSON", line_number))
            continue
        for item in validate_record(record):
            item["line"] = line_number
            findings.append(item)
        if not _can_fingerprint(record):
            continue
        fp = fingerprint(record)
        if fp in seen:
            findings.append(finding("DL201", "warning", "exact duplicate of line {}".format(seen[fp]), line_number))
        else:
            seen[fp] = line_number
    return findings


def leakage(train_records, eval_records):
    train = {fingerprint(record): line for line, record in train_records if _can_fingerprint(record)}
    findings = []
    for line, record in eval_records:
        if not _can_fingerprint(record):
            continue
        fp = fingerprint(record)
        if fp in train:
            findings.append(finding("DL301", "leakage", "evaluation record duplicates training line {}".format(train[fp]), line))
    return findings


def severity_at_least(value, threshold):
    return SEVERITY_ORDER.get(value, 0) >= SEVERITY_ORDER.get(threshold, 99)

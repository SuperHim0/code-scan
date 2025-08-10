#!/usr/bin/env python3
import argparse, json, pathlib, orjson
from jinja2 import Environment, FileSystemLoader, select_autoescape

def load_json(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sarif", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--html", required=True)
    args = ap.parse_args()

    sarif = load_json(args.sarif)
    summary = load_json(args.summary)

    # Flatten findings for the table
    findings = []
    for run in sarif.get("runs", []):
        tool = (run.get("tool", {}) or {}).get("driver", {}).get("name", "unknown")
        for r in run.get("results", []):
            level = r.get("level", "note")
            rule = r.get("ruleId") or (r.get("rule", {}) or {}).get("id", "")
            msg  = (r.get("message", {}) or {}).get("text", "")
            try:
                loc = r["locations"][0]["physicalLocation"]
                path = loc["artifactLocation"]["uri"]
                line = loc["region"].get("startLine", 0)
            except Exception:
                path, line = "?", 0
            props = r.get("properties") or {}
            findings.append({
                "tool": tool, "level": level, "rule": rule, "message": msg,
                "file": path, "line": line,
                "cwe": ", ".join(props.get("cwe_names", [])),
                "owasp": ", ".join(props.get("owasp_names", [])),
                "verify": props.get("verification", "Unsure"),
            })

    env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape()
    )
    tpl = env.get_template("report.html.j2")
    html = tpl.render(summary=summary, findings=findings)
    pathlib.Path(args.html).write_text(html, encoding="utf-8")

if __name__ == "__main__":
    main()

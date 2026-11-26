import json
import os
import re
import sys

def main():
    comp = sys.argv[1]
    frames_arg = sys.argv[2]
    max_jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 20

    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", frames_arg)
    if not m:
        raise SystemExit(f"Invalid frames range: {frames_arg}")
    req_a, req_b = int(m.group(1)), int(m.group(2))
    if req_b < req_a:
        raise SystemExit(f"Invalid frames range: {req_a} > {req_b}")

    # Map composition to story.ts if present
    comp_slug = re.sub(r"Short$", "", comp).lower()
    candidates = [
        f"src/videos/{comp_slug}/story.ts",
        "src/videos/bridge/story.ts",
    ]
    story_path = next((p for p in candidates if os.path.exists(p)), None)

    slices = []
    if story_path:
        src = open(story_path, encoding="utf-8").read()
        total_m = re.search(r"TOTAL\s*=\s*(\d+)", src)
        total = int(total_m.group(1)) if total_m else req_b + 1
        shots = [
            (int(i), int(a), int(b) if b != "TOTAL" else total)
            for i, a, b in re.findall(r"\{\s*id:\s*(\d+),\s*a:\s*(\d+),\s*b:\s*(\w+)", src)
        ]
        for sid, sa, sb in shots:
            ca = max(req_a, sa)
            cb = min(req_b, sb - 1)
            if ca <= cb:
                slices.append({"shot": sid, "a": ca, "b": cb})

    if not slices:
        slices = [{"shot": 1, "a": req_a, "b": req_b}]

    # Merge adjacent slices if count exceeds max_jobs
    while len(slices) > max_jobs:
        best_i = min(range(len(slices) - 1), key=lambda i: (slices[i]["b"] - slices[i]["a"]) + (slices[i + 1]["b"] - slices[i + 1]["a"]))
        slices[best_i] = {
            "shot": slices[best_i]["shot"],
            "a": slices[best_i]["a"],
            "b": slices[best_i + 1]["b"],
        }
        slices.pop(best_i + 1)

    include = [
        {"idx": f"{i:02d}", "shot": s["shot"], "range": f"{s['a']}-{s['b']}"}
        for i, s in enumerate(slices)
    ]
    print(json.dumps({"include": include}, separators=(",", ":")))

if __name__ == "__main__":
    main()

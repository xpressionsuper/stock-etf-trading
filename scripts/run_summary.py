"""claude -p의 stream-json 기록에서 쓴 스킬·도구 횟수와 마지막 답만 보여준다. 실패했으면 종료 코드 1."""
import collections, json, sys


def summary(lines):
    tools, skills, res = collections.Counter(), collections.Counter(), {}
    for l in lines:
        try: e = json.loads(l)
        except ValueError: continue
        if e.get("type") == "assistant":
            for b in e["message"].get("content", []):
                if b.get("type") == "tool_use":
                    tools[b["name"]] += 1
                    if b["name"] == "Skill": skills[b["input"].get("skill", "?")] += 1
        if e.get("type") == "result": res = e
    return tools, skills, res


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        l = [json.dumps(dict(type="assistant", message=dict(content=[dict(type="tool_use", name="Skill", input=dict(skill="commodities"))]))), "깨진 줄", json.dumps(dict(type="result", is_error=False))]
        t, s, r = summary(l); assert t["Skill"] == 1 and s["commodities"] == 1 and r["is_error"] is False; print("ok"); sys.exit()
    t, s, r = summary(open(sys.argv[1], encoding="utf-8", errors="replace"))
    print("스킬:", dict(s) or "없음"); print("도구:", dict(t)); print("걸린 시간(분):", round(r.get("duration_ms", 0) / 60000, 1), "| 차례:", r.get("num_turns"))
    print("거부된 도구:", [f"{d.get('tool_name')}: {str(d.get('tool_input'))[:150]}" for d in r.get("permission_denials") or []]); print(r.get("result", "결과 없음"))
    sys.exit(1 if r.get("is_error", True) else 0)

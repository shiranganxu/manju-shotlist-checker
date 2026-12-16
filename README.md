# manju-shotlist-checker

> 中文简介：漫剧 / AI 视频生成前的分镜质检工具。把分镜写成 JSON 后先跑一遍检查：每镜时长是否合理（建议 3–5 秒、超 8 秒警告）、有没有完整的动作链（start → action → end）、运镜和相邻镜连续性字段是否齐全、提示词里有没有 "subtle motion / 静态 / 纸片" 这类会把画面掐成近乎静止的词。在烧生成额度之前先把问题拦下来。

Image-to-video clips fail in predictable ways: the prompt says "subtle
motion" and you get a near-static paper cut-out; a shot runs ten seconds and
the action dissolves halfway; nobody wrote down how shot N connects to
shot N+1. This checker validates your shot-list JSON **before** you spend
generation credits.

- Zero third-party dependencies (Python 3.9+ standard library only)
- Errors vs. warnings, with CI-friendly exit codes (`0` pass, `1` fail, `2` unreadable)
- Checks English and Chinese weak-motion phrases

## Shot-list format

```json
{
  "shots": [
    {
      "id": "ep01-s01",
      "duration": 4,
      "start": "A courier stands at a closed gate, parcel in both hands",
      "action": "She pushes the gate open with her shoulder and steps through",
      "end": "She is inside the courtyard, gate swinging shut behind her",
      "camera": "tracking shot following her through the gate",
      "continuity": "opening shot"
    }
  ]
}
```

## Rules

| Check | Level |
|---|---|
| missing / non-numeric / ≤ 0 `duration` | error |
| `duration` > 8s, > 5s, or < 3s | warning (3–5s is the sweet spot) |
| missing `start` / `action` / `end` | error |
| missing `camera` | warning |
| missing `continuity` (from the 2nd shot on) | warning |
| weak-motion phrase (`subtle motion`, `静态`, `纸片`, …) anywhere | warning |
| duplicate shot `id` | warning |

## Usage

```bash
python3 shotlist_checker.py examples/sample_shotlist.json   # PASS, exit 0
python3 shotlist_checker.py examples/bad_shotlist.json      # FAIL, exit 1
python3 shotlist_checker.py --strict my_episode.json        # warnings also fail
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- [ ] Total-runtime and per-scene pacing summary
- [ ] Dialogue / subtitle length vs. shot duration check
- [ ] Configurable phrase list and duration thresholds via JSON config

## License

MIT — see [LICENSE](LICENSE).

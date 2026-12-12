"""Train at Home dashboard activity, separate from payout and token accounting."""
import hashlib
import json
import math
import os
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import net_ssl


def fetch_activity(run, hotkey):
    url = "https://trainathome.macrocosmos.ai/api/iota/miners?" + urlencode({"run_id": run})
    with urlopen(url, timeout=10, context=net_ssl.default_context()) as response:
        return select_activity(json.load(response), run, hotkey, time.time())


def select_activity(payload, run, hotkey, now):
    rows = payload.get("miners") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise ValueError("官方矿工列表格式异常")
    miners = [m for m in rows if isinstance(m, dict) and m.get("run_id") == run]
    matches = [m for m in miners if m.get("hotkey") == hotkey]
    if not matches:
        raise ValueError("当前 Run 暂未列出本机节点")
    if len(matches) != 1:
        raise ValueError("本机节点匹配不唯一")
    row = matches[0]
    for field in ("timestamp", "activation_count", "registration_time", "layer"):
        if type(row.get(field)) is not int or row[field] < 0:
            raise ValueError(f"官方字段异常: {field}")
    speed = row.get("throughput")
    if type(speed) not in (int, float) or not math.isfinite(speed) or speed < 0:
        raise ValueError("官方吞吐量异常")
    if type(row.get("is_active")) is not bool:
        raise ValueError("官方在线状态未知")
    if not -60 <= now - row["timestamp"] <= 600:
        raise ValueError("官方采样时间异常或超过 10 分钟未更新")
    counts = [m["activation_count"] for m in miners
              if type(m.get("activation_count")) is int and m["activation_count"] >= 0]
    rank = 1 + sum(c > row["activation_count"] for c in counts)
    return row, rank, len(counts)


def record_activity(directory, row):
    identity = row["run_id"] + ":" + row["hotkey"]
    key = hashlib.sha256(identity.encode()).hexdigest()
    path = Path(directory) / "dashboard_activity.json"
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(history, dict):
        raise ValueError("活动缓存格式异常")
    ts = row["timestamp"]
    for name, points in list(history.items()):
        if not isinstance(points, list) or not all(
            isinstance(p, list) and len(p) == 3 and all(type(v) is int for v in p)
            for p in points
        ):
            raise ValueError("活动采样格式异常")
        history[name] = [p for p in points if p[0] >= ts - 86400]
        if not history[name]:
            del history[name]
    points = history.setdefault(key, [])
    if points and ts < points[-1][0]:
        raise ValueError("官方采样时间回退，等待刷新")
    if not points or ts > points[-1][0]:
        points.append([ts, row["activation_count"], row["registration_time"]])
        with tempfile.NamedTemporaryFile(dir=directory, mode="w", delete=False) as tmp:
            json.dump(history, tmp)
        os.replace(tmp.name, path)
    return points


def hourly_activity(points, now):
    """Attribute observed increments to the hour of the newer sample."""
    hour = now.replace(minute=0, second=0, microsecond=0)
    totals = {}
    for (t0, a0, reg0), (t1, a1, reg1) in zip(points, points[1:]):
        if reg0 != reg1 or a1 < a0 or not 0 < t1 - t0 <= 600:
            continue
        bucket = datetime.fromtimestamp(t1).replace(minute=0, second=0, microsecond=0)
        totals[bucket] = totals.get(bucket, 0) + a1 - a0
    return [(h, totals.get(h)) for h in (hour - timedelta(hours=i) for i in range(6))]

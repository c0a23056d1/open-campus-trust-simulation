
import csv
from pathlib import Path

from src.simulation.permission import TRUST_THRESHOLDS


def analyze_multi_bottleneck(
    passport_history: list[dict],
    activity_logs: list,
    thresholds: dict | None = None,
) -> dict:
    """
    Multi方式の最終StepにおけるTrust条件と、
    実際の累積権限取得人数を集計する。
    """

    if thresholds is None:
        thresholds = TRUST_THRESHOLDS["Multi"]

    if not passport_history:
        raise ValueError("Trust Passportの履歴がありません")

    # Agentごとの最新Passportを取得
    latest_passports = {}

    for passport in passport_history:
        agent_id = passport["agent_id"]

        if (
            agent_id not in latest_passports
            or passport["step"]
            > latest_passports[agent_id]["step"]
        ):
            latest_passports[agent_id] = passport

    results = {
        "agent_count": len(latest_passports),

        "pt_pass": 0,
        "ct_pass": 0,
        "vote_and_pass": 0,
        "pt_only": 0,
        "ct_only": 0,
        "vote_neither": 0,

        "rt_pass": 0,
        "gt_pass": 0,
        "proposal_and_pass": 0,
        "rt_only": 0,
        "gt_only": 0,
        "proposal_neither": 0,
    }

    for passport in latest_passports.values():

        pt = (
            passport["participation"]
            >= thresholds["vote_pt"]
        )
        ct = (
            passport["contribution"]
            >= thresholds["vote_ct"]
        )

        rt = (
            passport["reliability"]
            >= thresholds["proposal_rt"]
        )
        gt = (
            passport["governance"]
            >= thresholds["proposal_gt"]
        )

        results["pt_pass"] += int(pt)
        results["ct_pass"] += int(ct)
        results["vote_and_pass"] += int(pt and ct)
        results["pt_only"] += int(pt and not ct)
        results["ct_only"] += int(ct and not pt)
        results["vote_neither"] += int(
            not pt and not ct
        )

        results["rt_pass"] += int(rt)
        results["gt_pass"] += int(gt)
        results["proposal_and_pass"] += int(rt and gt)
        results["rt_only"] += int(rt and not gt)
        results["gt_only"] += int(gt and not rt)
        results["proposal_neither"] += int(
            not rt and not gt
        )

    # ActivityLogから累積権限取得者を確認
    vote_agents = set()
    proposal_agents = set()

    for log in activity_logs:
        if isinstance(log, dict):
            agent_id = log["agent_id"]
            action = log["action"]
        else:
            agent_id = log.agent_id
            action = log.action

        if action == "unlocked_vote":
            vote_agents.add(agent_id)

        elif action == "unlocked_proposal":
            proposal_agents.add(agent_id)

    results["vote_unlocked_count"] = len(vote_agents)
    results["proposal_unlocked_count"] = len(
        proposal_agents
    )

    return results


def save_multi_bottleneck_csv(
    results: list[dict],
    output_path: str,
):
    """複数シードの集計結果をCSVへ保存する。"""

    if not results:
        raise ValueError("保存する結果がありません")

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys()),
        )

        writer.writeheader()
        writer.writerows(results)


def analyze_multi_bottleneck_history(
    passport_history: list[dict],
    thresholds: dict | None = None,
) -> dict:

    if thresholds is None:
        thresholds = TRUST_THRESHOLDS["Multi"]

    history = {}

    for passport in passport_history:

        agent_id = passport["agent_id"]

        # Agentが未登録なら初期化する
        record = history.setdefault(
            agent_id,
            {
                "pt": False,
                "ct": False,
                "vote_and": False,
                "rt": False,
                "gt": False,
                "proposal_and": False,
            },
        )

        pt = (
            passport["participation"]
            >= thresholds["vote_pt"]
        )

        ct = (
            passport["contribution"]
            >= thresholds["vote_ct"]
        )

        rt = (
            passport["reliability"]
            >= thresholds["proposal_rt"]
        )

        gt = (
            passport["governance"]
            >= thresholds["proposal_gt"]
        )

        record["pt"] |= pt
        record["ct"] |= ct
        record["vote_and"] |= (pt and ct)

        record["rt"] |= rt
        record["gt"] |= gt
        record["proposal_and"] |= (rt and gt)

    records = list(history.values())

    return {
        "history_agent_count": len(records),

        "ever_pt_pass": sum(
            r["pt"] for r in records
        ),

        "ever_ct_pass": sum(
            r["ct"] for r in records
        ),

        "ever_vote_and_pass": sum(
            r["vote_and"] for r in records
        ),

        "ever_rt_pass": sum(
            r["rt"] for r in records
        ),

        "ever_gt_pass": sum(
            r["gt"] for r in records
        ),

        "ever_proposal_and_pass": sum(
            r["proposal_and"] for r in records
        ),

        "ever_pt_only": sum(
            r["pt"] and not r["ct"]
            for r in records
        ),

        "ever_ct_only": sum(
            r["ct"] and not r["pt"]
            for r in records
        ),

        "ever_rt_only": sum(
            r["rt"] and not r["gt"]
            for r in records
        ),

        "ever_gt_only": sum(
            r["gt"] and not r["rt"]
            for r in records
        ),

        "ever_vote_both_separately": sum(
            r["pt"] and r["ct"]
            for r in records
        ),

        "ever_proposal_both_separately": sum(
            r["rt"] and r["gt"]
            for r in records
        ),
    }


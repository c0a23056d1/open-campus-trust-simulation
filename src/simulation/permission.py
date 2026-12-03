# ============================================================
# Trust-based Permission Control
# ============================================================

TRUST_THRESHOLDS = {
    "PT": {
        "vote": 0.4,
        "proposal": 0.6,
    },
    "CT": {
        "vote": 0.4,
        "proposal": 0.6,
    },
    "Multi": {
        "vote_pt": 0.3,
        "vote_ct": 0.3,
        "proposal_rt": 0.5,
        "proposal_gt": 0.5,
    },
}


# def calculate_multi_trust(passport: dict) -> float:
#     """
#     4種類のTrustを組み合わせて
#     Multi Trust Scoreを計算する。
#     """

#     score = (
#         MULTI_WEIGHTS["participation"]
#         * passport["participation"]

#         + MULTI_WEIGHTS["contribution"]
#         * passport["contribution"]

#         + MULTI_WEIGHTS["reliability"]
#         * passport["reliability"]

#         + MULTI_WEIGHTS["governance"]
#         * passport["governance"]
#     )

#     return max(0.0, min(1.0, score))

# def get_permission_score(
#     passport: dict,
#     method: str,
# ) -> float:
#     """
#     権限制御方式に応じたスコアを取得する。

#     PT：Participation Trust
#     CT: Contribution Trust
#     Multi: 複数Trustの組み合わせ
#     """

#     if method == "PT":
#         return passport["participation"]
#     if method == "CT":
#         return passport["contribution"]
#     if method == "Multi":
#         return calculate_multi_trust(passport)
#     raise ValueError(
#         f"未対応の権限制御方式です：{method}"
#     )

def update_trust_permissions(
    agent,
    passport: dict,
    method: str,
    thresholds: dict | None = None,
) -> list[str]:

    if method not in ("PT", "CT", "Multi"):
        raise ValueError(
            f"未対応のTrust方式です: {method}"
        )

    if thresholds is None:
        thresholds = TRUST_THRESHOLDS[method]

    unlocked_permissions = []

    # ======================================
    # Stage 1：Chat権限（全方式共通）
    # ======================================
    if agent.stamp_count >= 1 and not agent.chat_permission:
        agent.chat_permission = True
        unlocked_permissions.append("chat")

    # ======================================
    # 方式別の権限取得条件
    # ======================================
    if method == "PT":
        vote_condition = (
            passport["participation"] >= thresholds["vote"]
        )
        proposal_condition = (
            passport["participation"] >= thresholds["proposal"]
        )

    elif method == "CT":
        vote_condition = (
            passport["contribution"] >= thresholds["vote"]
        )
        proposal_condition = (
            passport["contribution"] >= thresholds["proposal"]
        )

    else:  # Multi
        vote_condition = (
            passport["participation"] >= thresholds["vote_pt"]
            and passport["contribution"] >= thresholds["vote_ct"]
        )
        proposal_condition = (
            passport["reliability"] >= thresholds["proposal_rt"]
            and passport["governance"] >= thresholds["proposal_gt"]
        )

    # ======================================
    # Stage 2：Vote権限
    # Chat権限を取得していることが必須
    # ======================================
    if (
        agent.chat_permission
        and vote_condition
        and not agent.vote_permission
    ):
        agent.vote_permission = True
        unlocked_permissions.append("vote")

    # ======================================
    # Stage 3：Proposal権限
    # Vote権限を取得していることが必須
    # ======================================
    if (
        agent.vote_permission
        and proposal_condition
        and not agent.proposal_permission
    ):
        agent.proposal_permission = True
        unlocked_permissions.append("proposal")

    return unlocked_permissions


# def update_stamp_permissions(agent):
#     """
#     スタンプ数に応じて権限を更新する。

#     Chat     : 1個以上
#     Vote     : 3個以上
#     Proposal : 5個以上
#     """

#     unlocked_permissions = []

#     # Chat権限
#     if agent.stamp_count >= 1 and not agent.chat_permission:
#         agent.chat_permission = True
#         unlocked_permissions.append("chat")

#     # Vote権限
#     if agent.stamp_count >= 3 and not agent.vote_permission:
#         agent.vote_permission = True
#         unlocked_permissions.append("vote")

#     # Proposal権限
#     if agent.stamp_count >= 5 and not agent.proposal_permission:
#         agent.proposal_permission = True
#         unlocked_permissions.append("proposal")

#     return unlocked_permissions

def update_stamp_permissions(
    agent,
    thresholds: dict | None = None,
) -> list[str]:

    if thresholds is None:
        thresholds = {
            "chat": 1,
            "vote": 3,
            "proposal": 5,
        }

    unlocked_permissions = []

    if (
        agent.stamp_count >= thresholds["chat"]
        and not agent.chat_permission
    ):
        agent.chat_permission = True
        unlocked_permissions.append("chat")

    if (
        agent.chat_permission
        and agent.stamp_count >= thresholds["vote"]
        and not agent.vote_permission
    ):
        agent.vote_permission = True
        unlocked_permissions.append("vote")

    if (
        agent.vote_permission
        and agent.stamp_count >= thresholds["proposal"]
        and not agent.proposal_permission
    ):
        agent.proposal_permission = True
        unlocked_permissions.append("proposal")

    return unlocked_permissions

def update_permissions(
    agent,
    method: str,
    passport: dict | None = None,
    thresholds: dict | None = None,
) -> list[str]:
    """
    権限制御方式に応じて権限を更新する

    Stamp : スタンプ数
    PT    : Participation Trust
    CT    : Contribution Trust
    Multi : 複数Trustの加重平均
    """

    if method == "Stamp":
        return update_stamp_permissions(agent, thresholds=thresholds)

    if method in ("PT", "CT", "Multi"):

        if passport is None:
            raise ValueError(
                f"{method}方式ではTrust Passportが必要です"
            )
        
        return update_trust_permissions(
            agent=agent,
            passport=passport,
            method=method,
            thresholds=thresholds,
        )

    raise ValueError(
        f"未対応の権限制御方式です:{method}"
    )


def evaluate_multi_bottleneck(
    agent,
    passport: dict,
    thresholds: dict | None = None,
) -> dict:
    """
    Multi方式のTrust条件達成状況を評価する。
    
    権限の付与処理は行わず、各条件を満たしているかだけを返す
    """

    if thresholds is None:
        thresholds = TRUST_THRESHOLDS["Multi"]

    # Vote権の条件
    pt_ok = (
        passport["participation"]
        >= thresholds["vote_pt"]
    )
    ct_ok = (
        passport["contribution"]
        >= thresholds["vote_ct"]
    )

    # Proposal権の条件
    rt_ok = (
        passport["reliability"]
        >= thresholds["proposal_rt"]
    )
    gt_ok = (
        passport["governance"]
        >= thresholds["passport_gt"]
    )

    return {
        "agent_id": passport["agent_id"],
        "step": passport["step"],

        "pt_ok": pt_ok,
        "ct_ok": ct_ok,
        "vote_and_ok": pt_ok and ct_ok,

        "rt_ok": rt_ok,
        "gt_ok": gt_ok,
        "proposal_and_ok": rt_ok and gt_ok,

        "chat_permission": agent.chat_permission,
        "vote_permission": agent.vote_permission,
        "proposal_permission": agent.proposal_permission,
    }

def summarize_multi_bottleneck(
    records: list[dict],
) -> dict:
    """
    1seed分のMulti方式の条件達成人数を集計する。
    recordsには同一評価時の各Agentの結果を渡す。
    """

    return {
        "agent_count": len(records),

        "pt_pass": sum(r["pt_ok"] for r in records),
        "ct_pass": sum(r["ct_ok"] for r in records),
        "vote_and_pass": sum(
            r["vote_and_ok"] for r in records
        ),
        "pt_only": sum(
            r["pt_ok"] and not r["ct_ok"]
            for r in records
        ),
        "ct_only": sum(
            r["ct_ok"] and not r["pt_ok"]
            for r in records
        ),

        "rt_pass": sum(r["rt_ok"] for r in records),
        "gt_pass": sum(r["gt_ok"] for r in records),
        "proposal_and_pass": sum(
            r["proposal_and_ok"] for r in records
        ),
        "rt_only": sum(
            r["rt_ok"] and not r["gt_ok"]
            for r in records
        ),
        "gt_only": sum(
            r["gt_ok"] and not r["rt_ok"]
            for r in records
        ),

        "chat_permission_count": sum(
            r["chat_permission"] for r in records
        ),
        "vote_permission_count": sum(
            r["vote_permission"] for r in records
        ),
        "proposal_permission_count": sum(
            r["proposal_permission"] for r in records
        ),
    }
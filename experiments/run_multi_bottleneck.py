
import random
import csv
import statistics
from pathlib import Path

from config.settings import (
    NUM_AGENTS,
    OC_STEPS,
    COMMUNITY_STEPS,
    LABS,
    ISSUE_INTERVAL,
    RANDOM_SEED,
)

from src.utils.random_utils import generate_agents

from src.simulation.simulator import (
    run_open_campus_simulation,
    run_community_simulation,
)

from src.simulation.permission import TRUST_THRESHOLDS

from src.evaluation.multi_bottleneck import (
    analyze_multi_bottleneck,
    analyze_multi_bottleneck_history,
    save_multi_bottleneck_csv,
)


# ==========================================
# 実験設定
# ==========================================

NUM_SEEDS = 30

# 基準値比較と同じシード一覧に変更すること
SEEDS = list(range(RANDOM_SEED, RANDOM_SEED + NUM_SEEDS))

OUTPUT_DIR = Path("results/evaluation")


def run_one_seed(seed: int) -> dict:
    """
    Multi方式を1シード実行して
    ボトルネック分析結果を返す。
    """

    random.seed(seed)

    agents = generate_agents(NUM_AGENTS)

    thresholds = TRUST_THRESHOLDS["Multi"].copy()

    random.seed(seed)

    # ======================================
    # Open Campus Phase
    # ======================================

    environment, activity_logs, passport_history = (
        run_open_campus_simulation(
            agents=agents,
            labs=LABS,
            oc_steps=OC_STEPS,
            community_start_step=OC_STEPS + 1,
            permission_method="Multi",
            permission_thresholds=thresholds,
        )
    )

    # ======================================
    # Community Phase
    # ======================================

    activity_logs, proposals, proposal_metrics = (
        run_community_simulation(
            agents=agents,
            activity_logs=activity_logs,
            community_steps=COMMUNITY_STEPS,
            start_step=OC_STEPS + 1,
            environment=environment,
            issue_interval=ISSUE_INTERVAL,
            passport_history=passport_history,
            total_labs=len(LABS),
            community_start_step=OC_STEPS + 1,
            permission_method="Multi",
            permission_thresholds=thresholds,
            return_proposal_results=True,
        )
    )

    # ======================================
    # 最終Step分析
    # ======================================

    final_result = analyze_multi_bottleneck(
        passport_history=passport_history,
        activity_logs=activity_logs,
        thresholds=thresholds,
    )

    # ======================================
    # 時系列分析
    # ======================================

    history_result = analyze_multi_bottleneck_history(
        passport_history=passport_history,
        thresholds=thresholds,
    )

    # ======================================
    # 権限取得人数の整合性確認
    # ======================================

    vote_count = sum(
        agent.vote_permission for agent in agents
    )

    proposal_count = sum(
        agent.proposal_permission for agent in agents
    )

    assert (
        final_result["vote_unlocked_count"] == vote_count
    ), f"Seed {seed}: Vote取得人数が一致しません"

    assert (
        final_result["proposal_unlocked_count"]
        == proposal_count
    ), f"Seed {seed}: Proposal取得人数が一致しません"

    # 時系列のAND条件を満たした人数は
    # 累積権限取得人数以上になる可能性がある
    assert (
        history_result["ever_vote_and_pass"]
        >= vote_count
    ), f"Seed {seed}: Vote条件の集計を確認してください"

    assert (
        history_result["ever_proposal_and_pass"]
        >= proposal_count
    ), f"Seed {seed}: Proposal条件の集計を確認してください"

    return {
        "seed": seed,
        **final_result,
        **history_result,
    }


def save_summary(results: list[dict]):
    """
    30シードの各指標について
    平均・標準偏差・最小値・最大値を保存する。
    """

    output_path = (
        OUTPUT_DIR / "multi_bottleneck_summary.csv"
    )

    fieldnames = [
        "metric",
        "mean",
        "std",
        "min",
        "max",
    ]

    metrics = [
        key for key in results[0].keys()
        if key != "seed"
    ]

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )
        writer.writeheader()

        for metric in metrics:

            values = [
                row[metric] for row in results
            ]

            writer.writerow({
                "metric": metric,
                "mean": round(
                    statistics.mean(values), 3
                ),
                "std": round(
                    statistics.stdev(values), 3
                ) if len(values) > 1 else 0.0,
                "min": min(values),
                "max": max(values),
            })

    print(f"集計結果を保存: {output_path}")


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    results = []

    print("=" * 60)
    print("Multi Bottleneck Analysis: 30 Seeds")
    print("=" * 60)

    for index, seed in enumerate(SEEDS, start=1):

        print(
            f"[{index}/{len(SEEDS)}] "
            f"Seed {seed} 実行中..."
        )

        result = run_one_seed(seed)
        results.append(result)

        print(
            f"  Vote取得: "
            f"{result['vote_unlocked_count']}人"
        )
        print(
            f"  Proposal取得: "
            f"{result['proposal_unlocked_count']}人"
        )

    # ======================================
    # シード別結果の保存
    # ======================================

    raw_path = (
        OUTPUT_DIR / "multi_bottleneck_30seeds.csv"
    )

    save_multi_bottleneck_csv(
        results=results,
        output_path=str(raw_path),
    )

    print(f"シード別結果を保存: {raw_path}")

    # ======================================
    # 平均・標準偏差の保存
    # ======================================

    save_summary(results)

    print()
    print("30シードの分析が完了しました。")


if __name__ == "__main__":
    main()

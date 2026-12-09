"""Run an explainable, rule-based major recommendation experiment.

No embeddings, model API, grades, or admissions data are used here.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent

# A small, auditable normalization dictionary for this MVP. These are project
# signals, not claims that the student completed any university coursework.
PATTERNS = {
    "accessibility": r"접근성|휠체어|출입구 턱|통로 폭|이동 중 부딪히는",
    "user_research": r"인터뷰|사용자 경험|이용자 관점",
    "field_research": r"현장 조사|살피|관찰|조사",
    "spatial_flow": r"동선|통행 방향|복도|계단|혼잡 구간",
    "information_design": r"안내 지도|안내 표시|정보 항목|정보를 담|지도 시안|지도에 표시",
    "visual_prototype": r"시안|안내 표시",
    "community_problem": r"지역|동네|골목",
    "environmental_issue": r"쓰레기|폐기물",
    "data_mapping": r"지도|위치|분포",
    "product_design": r"제품 설계|제품 디자인",
    "spatial_design": r"공간 설계|실내 설계|공간 디자인",
    "technical_drafting": r"도면|CAD|제도",
    "urban_policy": r"도시 정책|도시계획|토지이용계획",
    "quantitative_analysis": r"통계|정량 분석|회귀 분석",
    "geographic_analysis": r"GIS|지리 분석|위성영상",
    "welfare_practice": r"복지 실천|상담 실습|사례 관리",
    "social_policy": r"사회 정책|복지 정책|사회보장",
    "building_systems": r"건축 구조|건물 설비|건축 법규",
    "environmental_measurement": r"수질 측정|대기 측정|환경 측정",
    "environmental_policy": r"환경 정책|환경영향평가",
    "business_analysis": r"경영 분석|재무 분석|사업 타당성",
    "marketing": r"마케팅|브랜딩|시장 조사",
    "software_build": r"프로그래밍|코딩|앱 개발|웹 개발",
    "algorithmic_problem_solving": r"알고리즘|자료구조",
    "data_engineering": r"데이터베이스|데이터 파이프라인|ETL",
    "graphic_design": r"그래픽 디자인|타이포그래피|편집 디자인",
    "communication_design": r"커뮤니케이션 디자인|시각 전달 디자인"
}

LABELS = {
    "accessibility": "접근성", "user_research": "사용자 조사",
    "field_research": "현장 조사", "spatial_flow": "공간·동선 분석",
    "information_design": "정보 안내 설계", "visual_prototype": "시각 시안",
    "community_problem": "지역 문제", "environmental_issue": "환경 문제",
    "data_mapping": "지도·위치 표시", "product_design": "제품 설계",
    "spatial_design": "공간 설계", "technical_drafting": "기술 도면",
    "urban_policy": "도시 정책", "quantitative_analysis": "정량 분석",
    "geographic_analysis": "지리 분석", "welfare_practice": "복지 실천",
    "social_policy": "사회 정책", "building_systems": "건축 구조·설비",
    "environmental_measurement": "환경 측정", "environmental_policy": "환경 정책",
    "business_analysis": "경영 분석", "marketing": "마케팅",
    "software_build": "소프트웨어 제작",
    "algorithmic_problem_solving": "알고리즘 설계",
    "data_engineering": "데이터 엔지니어링",
    "graphic_design": "그래픽 디자인",
    "communication_design": "시각 전달 디자인"
}


def load_json(name: str) -> dict:
    with (HERE / name).open(encoding="utf-8") as handle:
        return json.load(handle)


def extract_signals(project: dict) -> dict[str, list[dict]]:
    sources = [
        {"id": item["id"], "type": "student_record", "text": item["text"]}
        for item in project["records"]
    ]
    if project.get("confirmed_experience"):
        sources.append({
            "id": "confirmed_experience", "type": "student_confirmed_summary",
            "text": project["confirmed_experience"]
        })

    found: dict[str, list[dict]] = {}
    for signal, pattern in PATTERNS.items():
        evidence = []
        for source in sources:
            match = re.search(pattern, source["text"], re.IGNORECASE)
            if match:
                evidence.append({
                    "source_id": source["id"], "source_type": source["type"],
                    "matched_phrase": match.group(0)
                })
        if evidence:
            found[signal] = evidence
    return found


def rank(profiles: list[dict], signals: dict[str, list[dict]]) -> list[dict]:
    ranked = []
    for profile in profiles:
        weights = profile["signals"]
        total = sum(weights.values())
        matched = {key: weight for key, weight in weights.items() if key in signals}
        matched_weight = sum(matched.values())
        ranked.append({
            "major_id": profile["id"], "major_name": profile["name"],
            "coverage_index": round(100 * matched_weight / total, 1),
            "matched_weight": matched_weight, "total_weight": total,
            "matched_signals": [
                {"id": key, "label": LABELS[key], "major_weight": weight,
                 "evidence": signals[key]}
                for key, weight in matched.items()
            ],
            "not_yet_evidenced": [LABELS[key] for key in weights if key not in signals],
            "source_url": profile["source_url"]
        })
    return sorted(ranked, key=lambda row: (-row["coverage_index"], row["major_name"]))


def run(include_unconfirmed: bool) -> dict:
    profiles_data = load_json("major_profiles.json")
    projects_data = load_json("sample_projects.json")
    projects = [
        project for project in projects_data["projects"]
        if project["confirmed"] or include_unconfirmed
    ]
    all_signals: dict[str, list[dict]] = {}
    project_results = []
    for project in projects:
        signals = extract_signals(project)
        for key, evidence in signals.items():
            all_signals.setdefault(key, []).extend(
                {"project_id": project["id"], **item} for item in evidence
            )
        project_results.append({
            "id": project["id"], "name": project["name"],
            "confirmed": project["confirmed"],
            "signals": [{"id": key, "label": LABELS[key], "evidence": items}
                        for key, items in signals.items()],
            "top_majors": rank(profiles_data["profiles"], signals)[:5]
        })

    portfolio = rank(profiles_data["profiles"], all_signals)
    top_ids = {item["major_id"] for item in portfolio[:5]}
    graph_edges = []
    for project in project_results:
        for major in project["top_majors"]:
            if major["major_id"] in top_ids and len(major["matched_signals"]) >= 2:
                graph_edges.append({
                    "source": project["id"], "target": major["major_id"],
                    "type": "project_supports_major_candidate",
                    "coverage_index": major["coverage_index"],
                    "evidence_note_ids": sorted({
                        evidence["source_id"]
                        for signal in major["matched_signals"]
                        for evidence in signal["evidence"]
                        if evidence["source_type"] == "student_record"
                    })
                })

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_version": profiles_data["dataset_version"],
        "mode": "including_unconfirmed_preview" if include_unconfirmed else "confirmed_only",
        "method": "major-weighted signal coverage; keyword normalization; no embeddings",
        "score_warning": "coverage_index는 예시 분류 태그의 일치율이다. 적성, 합격 가능성 또는 대학 입학 확률이 아니다.",
        "excluded_project_ids": [
            project["id"] for project in projects_data["projects"]
            if project not in projects
        ],
        "projects": project_results,
        "portfolio_top_majors": portfolio[:5],
        "portfolio_all_majors": portfolio,
        "graph_edges": graph_edges
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--include-unconfirmed", action="store_true")
    parser.add_argument("--output", default="results.json")
    args = parser.parse_args()
    result = run(args.include_unconfirmed)
    target = HERE / args.output
    with target.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"mode: {result['mode']}")
    print(f"projects: {', '.join(row['id'] for row in result['projects'])}")
    print(f"excluded: {', '.join(result['excluded_project_ids']) or '-'}")
    print("portfolio recommendation candidates:")
    for item in result["portfolio_top_majors"]:
        labels = ", ".join(signal["label"] for signal in item["matched_signals"])
        print(f"  {item['major_name']}: {item['coverage_index']:.1f} / 100 | {labels}")
    print(f"graph edges: {len(result['graph_edges'])}")
    print(f"saved: {target}")


if __name__ == "__main__":
    main()

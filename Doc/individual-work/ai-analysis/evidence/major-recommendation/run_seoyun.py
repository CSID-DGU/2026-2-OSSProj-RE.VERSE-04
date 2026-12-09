"""Trace a fictional student's project text through graph and career ranking.

This is a deterministic demonstration. It does not call an AI or embeddings API.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def read_json(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def write_json(name: str, data: dict) -> None:
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_input(raw: str) -> list[dict]:
    headings = list(re.finditer(r"^프로젝트\s+(\d+)\.\s*(.+)$", raw, re.MULTILINE))
    projects = []
    for index, heading in enumerate(headings):
        block = raw[heading.end():headings[index + 1].start() if index + 1 < len(headings) else len(raw)]
        lines = [line.strip() for line in block.splitlines() if line.strip() and not line.strip().isdigit()]
        date = next((line for line in lines if re.match(r"^20\d\d년", line)), "")
        team = next((line for line in lines if line.startswith("팀 프로젝트")), "")
        marker = "프로젝트 설명 (학생 시점)"
        if marker not in block or "나의 역할:" not in block:
            raise ValueError(f"Project {heading.group(1)} has no recognizable description/role boundary")
        description = clean(block.split(marker, 1)[1].split("나의 역할:", 1)[0])
        role = clean(re.search(r"나의 역할:\s*([^\n]+)", block).group(1))
        result = clean(re.search(r"결과물:\s*([^\n]+)", block).group(1))
        keywords = clean(re.search(r"경험 키워드:\s*([^\n]+)", block).group(1))
        sentences = [clean(value) for value in re.split(r"(?<=[.!?])\s+", description) if clean(value)]
        pid = f"p{heading.group(1)}"
        records = [{"id": f"{pid}-s{i + 1}", "text": sentence, "source": "student_description"}
                   for i, sentence in enumerate(sentences)]
        records += [
            {"id": f"{pid}-role", "text": role, "source": "student_role_field"},
            {"id": f"{pid}-result", "text": result, "source": "student_result_field"}
        ]
        limitations = [record for record in records if record["source"] == "student_description"
                       and re.search(r"못했|못했습니다|부족|한계|일반화|잘못 해석|검증", record["text"])]
        projects.append({
            "id": pid, "title": heading.group(2).strip(), "period": date, "team": team,
            "description": description, "student_role": role, "student_results": result,
            "self_declared_keywords": [token.strip() for token in keywords.split(",")],
            "problem_statement": sentences[0] if sentences else "",
            "limitations": limitations,
            "records": records
        })
    if len(projects) != 5:
        raise ValueError(f"Expected 5 example projects, found {len(projects)}")
    return projects


# The pattern vocabulary and the major/job weights are authored for this pilot.
# Only matches in description, role, and result fields affect ranking. The
# student's own keyword list is preserved but does not count as proof.
RULES = {
    "accessibility": r"휠체어|접근성|장애물 없는",
    "user_research": r"설문조사|설문 문항|인터뷰|사용자 테스트|학생들의 의견|응답 결과",
    "field_research": r"직접 조사|현장조사|현장 조사|관찰|카페 3곳.*조사",
    "spatial_flow": r"이동 동선|이동 경로|보행 경로|반납 장소.*동선|보행로 폭",
    "information_design": r"정보를 분류|정보 구조 설계|보여줄 정보|정보.*필터링|지도로? 표시",
    "visual_prototype": r"Figma|화면 프로토타입|웹 시연 화면|모바일 화면|웹 프로토타입|화면을 제작",
    "community_problem": r"학교 주변 카페|지역 활동|지역사회|학교 주변의 주요 보행",
    "environmental_issue": r"일회용컵|다회용컵|잔반|음식물 쓰레기|환경문제",
    "data_mapping": r"안전지도|안전한 이동 경로.*지도|지도에 정리|지도 시각화|시각화 지도",
    "quantitative_analysis": r"응답 결과.*정리|pandas|matplotlib|잔반량.*관계|설문 분석 보고서|데이터 분석 결과",
    "software_build": r"웹 시연 화면.*제작|Python으로.*기능을 만들|Python 프로토타입 개발|추천 프로토타입.*제작|웹 프로토타입",
    "algorithmic_problem_solving": r"추천 기능|추천 알고리즘|추천 기준|문장 임베딩.*비교",
    "data_engineering": r"데이터베이스|데이터 파이프라인|ETL",
    "geographic_analysis": r"지도 시각화|위치별 관찰 데이터|보행환경 시각화 지도",
    "service_design": r"시스템을 기획|서비스를 기획|서비스 구조 설계|플랫폼을 기획|서비스 화면 설계|시스템을 제안|서비스 기획",
    "statistical_method": r"pandas|matplotlib|통계",
    "data_visualization": r"지도 시각화|데이터 시각화|그래프로 나타냈|그래프로 시각화",
    "python_programming": r"Python|pandas|matplotlib",
    "data_modeling": r"데이터로 구조화|데이터 모델링|데이터 구조",
    "semantic_embedding": r"문장 임베딩|의미적 유사도",
    "recommendation_design": r"추천 기능|추천 기준|추천하는 플랫폼|팀원 추천|추천 방식을 설계|추천 프로토타입",
    "survey_design": r"설문 문항을 설계|선호도 설문|설문조사를 진행",
    "user_interview": r"인터뷰",
    "ux_design": r"Figma|화면 설계|사용자.*이용할 수 있는 서비스|UX/UI|화면 프로토타입",
    "evaluation": r"사용자 테스트 보고서|학생들의 의견을 받았습니다|사용자에게.*비교할 수 있는",
    "public_safety": r"야간 귀가|안전 수준|보행 환경|가로등|CCTV",
    "education_service": r"외부 프로그램을 탐색|학생의 과거 프로젝트 경험|청소년의 관심 분야",
    "collaboration": r"팀원|협업",
    "graph_modeling": r"관계를 그래프로 시각화|관계 그래프",
    "figma": r"Figma", "sheets": r"Google Sheets",
    "pandas": r"pandas", "machine_learning": r"모델을 학습|기계학습 모델을 훈련"
}

LABELS = {
    "accessibility": "접근성", "user_research": "사용자 조사", "field_research": "현장 조사",
    "spatial_flow": "공간·동선", "information_design": "정보 구조·안내", "visual_prototype": "화면 시안",
    "community_problem": "지역 문제", "environmental_issue": "환경 문제", "data_mapping": "지도·위치 표현",
    "quantitative_analysis": "정량 분석", "software_build": "소프트웨어 구현",
    "algorithmic_problem_solving": "알고리즘 설계", "data_engineering": "데이터 엔지니어링",
    "geographic_analysis": "공간정보 분석", "service_design": "서비스 기획",
    "statistical_method": "통계·표본 조사", "data_visualization": "데이터 시각화",
    "python_programming": "Python 활용", "data_modeling": "데이터 모델링",
    "semantic_embedding": "문장 임베딩 실험", "recommendation_design": "추천 기준 설계",
    "survey_design": "설문 설계", "user_interview": "인터뷰", "ux_design": "UX·화면 설계",
    "evaluation": "사용자 피드백", "public_safety": "공공 안전", "education_service": "청소년 정보 서비스",
    "collaboration": "협업·팀원 매칭", "graph_modeling": "관계 그래프",
    "figma": "Figma", "sheets": "Google Sheets", "pandas": "pandas",
    "machine_learning": "모델 학습"
}


def extract(project: dict) -> dict[str, list[dict]]:
    features = {}
    for key, expression in RULES.items():
        evidence = []
        for record in project["records"]:
            match = re.search(expression, record["text"], re.IGNORECASE)
            if match:
                evidence.append({"record_id": record["id"], "phrase": match.group(0),
                                 "source": record["source"]})
        if evidence:
            features[key] = evidence[:4]
    return features


GRAPH_GROUPS = {
    "topic": (2.0, {"community_problem", "environmental_issue", "public_safety", "education_service", "collaboration"}),
    "method": (1.5, {"user_research", "field_research", "quantitative_analysis", "service_design", "recommendation_design", "semantic_embedding", "data_modeling", "survey_design", "user_interview"}),
    "artifact": (1.0, {"data_mapping", "information_design", "visual_prototype", "software_build", "data_visualization", "graph_modeling"}),
    "tool": (0.5, {"python_programming", "figma", "sheets", "pandas"})
}


def connect_projects(projects: list[dict], features: dict[str, dict]) -> list[dict]:
    n = len(projects)
    df = Counter(key for project in projects for key in features[project["id"]])
    weights = {}
    for _, (base_weight, keys) in GRAPH_GROUPS.items():
        for key in keys:
            weights[key] = base_weight * (math.log((n + 1) / (df[key] + 1)) + 1)
    edges = []
    for i, left in enumerate(projects):
        for right in projects[i + 1:]:
            a, b = set(features[left["id"]]), set(features[right["id"]])
            shared = (a & b) & weights.keys()
            union = (a | b) & weights.keys()
            numerator = sum(weights[key] for key in shared)
            denominator = sum(weights[key] for key in union)
            similarity = numerator / denominator if denominator else 0.0
            edges.append({
                "source": left["id"], "target": right["id"],
                "similarity": round(similarity, 4),
                "shared_weight": round(numerator, 4),
                "union_weight": round(denominator, 4),
                "shared_signals": [
                    {"id": key, "label": LABELS[key],
                     "left_record_ids": [e["record_id"] for e in features[left["id"]][key]],
                     "right_record_ids": [e["record_id"] for e in features[right["id"]][key]]}
                    for key in sorted(shared, key=lambda item: -weights[item])
                ],
                "algorithm": "IDF-weighted Jaccard on topic/method/artifact/tool signals",
                "displayed": similarity >= 0.18
            })
    return sorted(edges, key=lambda item: -item["similarity"])


def rank_profiles(profiles: list[dict], all_features: dict[str, list[dict]]) -> list[dict]:
    ranked = []
    for profile in profiles:
        signal_weights = profile["signals"]
        matched = {key: weight for key, weight in signal_weights.items() if key in all_features}
        total = sum(signal_weights.values())
        ranked.append({
            "id": profile["id"], "name": profile["name"],
            "coverage_index": round(100 * sum(matched.values()) / total, 1),
            "matched_weight": sum(matched.values()), "total_weight": total,
            "matched": [{"id": key, "label": LABELS.get(key, key), "weight": weight,
                         "evidence": all_features[key]}
                        for key, weight in matched.items()],
            "not_evidenced": [LABELS.get(key, key) for key in signal_weights if key not in all_features],
            "source_url": profile.get("source_url"),
            "profile_status": profile.get("profile_status", "curated_from_public_major_info")
        })
    return sorted(ranked, key=lambda item: (-item["coverage_index"], item["name"]))


def rank_portfolio(profiles: list[dict], projects: list[dict],
                   per_project: dict[str, dict], union_features: dict[str, list[dict]]) -> list[dict]:
    """Blend the two strongest *project* matches; avoid a saturated union score."""
    union_rows = {row["id"]: row for row in rank_profiles(profiles, union_features)}
    ranked = []
    for profile in profiles:
        support = [
            {"project_id": project["id"],
             "coverage_index": rank_profiles([profile], per_project[project["id"]])[0]["coverage_index"]}
            for project in projects
        ]
        support.sort(key=lambda row: (-row["coverage_index"], row["project_id"]))
        best = support[0]["coverage_index"] if support else 0.0
        second = support[1]["coverage_index"] if len(support) > 1 else 0.0
        row = union_rows[profile["id"]]
        row["coverage_index"] = round(0.65 * best + 0.35 * second, 1)
        row["aggregation"] = "0.65 × best project coverage + 0.35 × second-best project coverage"
        row["support_projects"] = support[:2]
        support_ids = {item["project_id"] for item in support[:2]}
        row["scoring_matched_signals"] = [
            item for item in row["matched"]
            if any(evidence.get("project_id") in support_ids for evidence in item["evidence"])
        ]
        row["matched_signal_scope"] = "matched = all 5 projects; scoring_matched_signals = the two projects used for the displayed index"
        ranked.append(row)
    return sorted(ranked, key=lambda row: (-row["coverage_index"], row["name"]))


def main() -> None:
    raw = (ROOT / "raw_seoyun.txt").read_text(encoding="utf-8")
    projects = parse_input(raw)
    features = {project["id"]: extract(project) for project in projects}
    all_features: dict[str, list[dict]] = {}
    for project in projects:
        for key, evidence in features[project["id"]].items():
            all_features.setdefault(key, []).extend({"project_id": project["id"], **item} for item in evidence)

    original_profiles = read_json("major_profiles.json")["profiles"]
    case_profiles = read_json("case_profiles.json")
    major_profiles = original_profiles + case_profiles["additional_majors"]
    major_rank = rank_portfolio(major_profiles, projects, features, all_features)
    job_rank = rank_portfolio(case_profiles["job_types"], projects, features, all_features)
    edges = connect_projects(projects, features)

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input": {"student": "김서윤 (가상 사례)", "source": "raw_seoyun.txt", "projects_count": len(projects)},
        "algorithm_notice": "규칙 기반 신호 추출 + IDF 가중 자카드 프로젝트 연결 + 프로젝트별 프로필 가중 커버리지의 상위 2개 집계. AI API/임베딩 생성 호출 없음. 합격·취업 확률 아님.",
        "stage_1_parsed_projects": projects,
        "stage_2_project_signals": [
            {"project_id": project["id"], "signals": [
                {"id": key, "label": LABELS[key], "evidence": value}
                for key, value in features[project["id"]].items()
            ]} for project in projects
        ],
        "stage_3_project_edges": edges,
        "stage_4_major_candidates": major_rank,
        "stage_4_job_type_candidates": job_rank,
        "stage_4_per_project_major_candidates": [
            {"project_id": project["id"], "top_majors": rank_profiles(major_profiles, features[project["id"]])[:3]}
            for project in projects
        ],
        "stage_5_next_data_contract": {
            "school_selection_status": "not_computed",
            "required_inputs": ["실제 대학·학과별 최신 교육과정", "해당 연도 전형 요강", "학생 성적과 지원 조건", "희망 지역·전형"],
            "job_posting_selection_status": "not_computed",
            "required_job_inputs": ["최신 채용 공고", "필수 자격", "근무 지역·형태", "지원 시기"],
            "edge_fields": ["source_project_id", "target_major_or_job_id", "matched_signal_ids", "evidence_record_ids", "source_url", "checked_at"]
        }
    }
    write_json("seoyun_pipeline.json", output)
    print("projects:", len(projects))
    print("displayed project edges:", sum(edge["displayed"] for edge in edges), "/", len(edges))
    print("major top 5:", [(item["name"], item["coverage_index"]) for item in major_rank[:5]])
    print("job type top 5:", [(item["name"], item["coverage_index"]) for item in job_rank[:5]])
    print("saved:", ROOT / "seoyun_pipeline.json")


if __name__ == "__main__":
    main()

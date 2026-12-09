# 학과 유형별 공통 프로필 추천 실험

## 범위

중간 체크인 HTML에 들어 있는 예시 프로젝트를 사용하여, 전공 후보를 근거와 함께 정렬하는 첫 단계의 실험이다. 개별 대학, 전형, 성적, 합격 가능성은 계산하지 않는다. 현재 실험에는 임베딩과 외부 AI API가 없다.

- `major_profiles.json`: 학과 유형 10개, 대표 과목, 추천용 신호 가중치, 원자료 URL
- `sample_projects.json`: 첨부 HTML에서 옮긴 프로젝트 3개와 기록
- `recommend.py`: 기록의 표현을 표준 신호로 정규화하고 학과 후보를 정렬하는 실행 코드
- `results.json`: 경험이 확인된 p1·p2만 사용한 결과
- `results_with_provisional_p3.json`: 확인 전 p3도 포함했을 때의 **미리보기** 결과

## 자료 출처와 가공 경계

학과별 이름과 대표 교과목은 한국고용정보원 [워크넷/고용24 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrch.do)에서 확인했다. 원자료 페이지는 다음과 같다. 확인일: 2026-10-29.

| 학과 유형 | 근거 페이지 |
|---|---|
| 산업디자인학과 | [디자인계열 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=7&empCurtState2Id=1) |
| 시각디자인학과 | [디자인계열 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=7&empCurtState2Id=2) |
| 실내디자인학과 | [디자인계열 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=7&empCurtState2Id=4) |
| 도시계획학과·지리학과 | [도시·지역학과 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=2&empCurtState2Id=14) |
| 사회복지학과 | [사회복지학과 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=2&empCurtState2Id=10) |
| 건축학과 | [건축학과 학과정보](https://work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=5&empCurtState2Id=1) |
| 환경공학 계열 | [환경 관련 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=5&empCurtState2Id=18) |
| 경영학과 | [경영학과 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=2&empCurtState2Id=1) |
| 컴퓨터공학과 | [컴퓨터공학과 학과정보](https://www.work.go.kr/consltJobCarpa/srch/schdpt/schdptSrchDtl02.do?empCurtState1Id=5&empCurtState2Id=22) |

워크넷은 페이지의 과목 목록이 전국 대학의 개설 과목을 대표하지 않는다고 명시한다. 따라서 이 데이터는 **학과 유형을 탐색하기 위한 공통 프로필**이며, 특정 대학의 최신 교육과정으로 취급하면 안 된다. `signals`와 `weights`는 원자료가 제공한 값이 아니라 이 실험에서 과목·학과 설명을 해석해 만든 분류다. 실제 서비스 전에는 교육·진로 담당자가 검토하고, 학생 피드백으로 가중치를 조정해야 한다.

커리어넷도 [학과정보 Open API](https://www.career.go.kr/cnet/front/openapi/openApiMajorCenter.do)를 제공하지만 [인증키 발급과 승인](https://www.career.go.kr/cnet/front/openapi/openApiUseGuideCenter.do)이 필요하다. 이번 실험은 공개 페이지를 수동으로 확인해 소규모 데이터셋을 구성했다. 자동 갱신에는 승인된 API 또는 공식 제공 경로를 연결해야 한다.

## 계산 방법

1. 첨부 HTML의 프로젝트 기록과 학생 확인 경험을 가져온다.
2. `PATTERNS` 사전으로 `접근성`, `현장 조사`, `동선 분석`, `지도·위치 표시` 등 표준 신호를 찾는다.
3. 각 신호에 어떤 기록(`n1`, `n4` 등)이 근거인지 저장한다.
4. 학과의 신호 가중치 합계 중 학생 기록으로 뒷받침된 가중치의 비율을 계산한다.
5. 후보 전공마다 일치한 신호, 아직 기록으로 확인되지 않은 신호, 원자료 URL을 함께 출력한다.

```text
coverage_index = 100 × 일치한 학과 신호 가중치의 합 ÷ 학과 신호 전체 가중치의 합
```

이 값은 **프로필의 설명 가능한 부분이 얼마나 되는지** 나타내는 실험용 지수다. 적성 검사, 합격 가능성, 취업 확률이 아니다. 단어 규칙이기 때문에 표현이 다르면 놓칠 수 있고, 같은 단어가 다른 의미로 쓰여도 잘못 잡을 수 있다. 다음 버전에서는 학생 확인을 거친 구조화 경험과 임베딩을 결합할 수 있다.

## 실행

Python 3 표준 라이브러리만 사용한다. 이 환경에서는 Codex 번들 Python을 사용했다.

```powershell
& 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' '.\work\major-recommendation-demo\recommend.py' --output results.json
& 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' '.\work\major-recommendation-demo\recommend.py' --include-unconfirmed --output results_with_provisional_p3.json
```

## 이번 실행의 요약

기본 실행에서는 학생이 확인한 `p1 상점 접근성 개선`, `p2 학교 공간 개선`만 사용했다. `p3 지역 쓰레기 지도`는 아직 확인되지 않은 경험이므로 제외했다.

| 순위 | 학과 후보 | 포트폴리오 지수 | 연결 근거의 예 |
|---:|---|---:|---|
| 1 | 산업디자인학과 | 75.0 | 사용자 조사, 시각 시안, 정보 안내 설계 |
| 2 | 도시계획학과 | 66.7 | 공간·동선 분석, 현장 조사, 지도·위치 표시 |
| 3 | 실내디자인학과 | 61.5 | 공간·동선 분석, 시각 시안, 현장 조사 |
| 4 | 시각디자인학과 | 58.3 | 정보 안내 설계, 시각 시안, 지도·위치 표시 |
| 5 | 지리학과 | 58.3 | 지도·위치 표시, 현장 조사, 지역 문제 |

프로젝트별로 보면 상점 접근성 개선은 산업디자인(75.0), 시각디자인(58.3), 지리학(50.0)이 상위권이고, 학교 공간 개선은 산업디자인(75.0), 실내디자인(61.5), 시각디자인(50.0)이 상위권이다. 같은 산업디자인 후보라도 연결된 기록과 신호가 다르다.

확인 전 `p3`을 단독으로 보면 환경공학 계열(54.5), 지리학(50.0), 도시계획학(41.7)이 앞선다. 이것은 **가상 미리보기**이며 학생이 경험 내용을 확인하기 전에는 실제 추천에 반영하지 않는 편이 안전하다. p3을 기존 포트폴리오에 추가해도 상위 5개 학과는 바뀌지 않았다. 새 프로젝트가 하나 늘어났다는 이유만으로 추천 순위가 자동으로 바뀌는 구조는 아니다.

## 다음 단계

이 추천 결과를 실제 서비스에 연결할 때는 다음이 필요하다.

1. 경험 확인 화면에서 신호를 수정·삭제할 수 있게 한다.
2. 추천 노드의 간선에 프로젝트 ID, 기록 ID, 일치 신호, 데이터 출처를 저장한다.
3. 학과 유형별 프로필의 신호와 가중치를 진로 담당자가 검토한다.
4. 이후 개별 대학 학과와 최신 전형 정보는 별도 데이터로 연결한다.

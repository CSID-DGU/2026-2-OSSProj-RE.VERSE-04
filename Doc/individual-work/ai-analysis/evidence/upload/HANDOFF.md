# 1. RE:Cord 파일 업로드 기능 개선

기준 코드: GitHub `main` `10f5474` (2026-12-01 확인)  
상태: 로컬 코드·단위 테스트·TypeScript·빌드 완료, 개발용 Supabase 통합 검증 필요  
GitHub 커밋·푸시, 운영 DB 적용, 배포: 없음

## 적용 방법

이 ZIP은 **기능 개선만** 담았습니다. 담당자는 기준 코드에 `features.patch`를 한 번 적용하거나 `files/`의 변경 파일을 병합합니다. 패치와 파일 복사를 동시에 하지 않습니다. **이후 별도 `RE-Cord_upload_bugfixes_2026-12-01.zip`의 패치를 반드시 이어 적용**해야 합니다. 이 기능 패치만 적용하면 사용자 테스트에서 발견한 목록·결과 확인 버그가 남습니다.

## 1) 여러 PDF 선택

- 프로젝트 안의 파일 올리기는 기존에도 다중 선택이 가능했습니다. 파일별 전송률·상태 표시를 보강했습니다.
- 거캠 회고록 가져오기는 여러 PDF를 한 번에 선택하거나 끌어놓을 수 있도록 변경했습니다.
- 파일은 순서대로 전송하고 각 파일에 별도 `imports.id`를 만들어 기존 OCR·분류·저장 경로를 사용합니다. 화면에는 파일별 전송·읽기·저장·실패 상태를 표시합니다.

## 2) 파일 크기 줄이기와 150MiB 파일 수용 준비

- 2MiB 초과 이미지는 브라우저에서 축소를 시도합니다. JPEG/WebP는 품질 0.82, 긴 변 최대 2400px을 사용합니다. PNG는 투명도를 유지합니다.
- 10~80MiB PDF는 글자 층을 보존하는 구조 최적화를 시도합니다. 결과가 10% 이상 작지 않으면 원본을 사용합니다. 80MiB 초과 PDF는 원본을 사용합니다. **150MiB가 30MiB로 줄어든다는 보장은 없습니다.**
- 화면의 파일당 제한과 `records` Storage 버킷 제한을 200MiB로 바꿨습니다. 새 `supabase/migrations/0016_upload_limit.sql`은 **개발 DB에서 먼저** 적용합니다.
- Supabase 프로젝트의 Global file size limit도 200MiB 이상이어야 합니다. 무료 플랜의 파일당 전체 상한은 50MB입니다. 요금제와 설정은 별도 확인이 필요합니다.
- 파일 크기와 별개로 일반 프로젝트 PDF는 50쪽, 거캠 회고록은 120쪽 제한이 유지됩니다.

## 3) 큰 파일 전송·처리 개선

- 한 번의 `PUT`을 Supabase TUS 재개형 업로드로 변경했습니다. 6MiB 청크, 자동 재시도, 전송률 표시를 사용합니다. 기존 서명된 Storage 경로와 토큰을 유지합니다.
- 회고록 OCR은 서버 실행당 PDF 원본 다운로드를 한 번으로, 24쪽 묶음당 PDF 파싱을 한 번으로 줄였습니다.
- 일반 프로젝트 `addFile`은 업로드 뒤 파일 전체를 서버에 다시 내려받아 분석합니다. 150MiB 파일의 분석 시간·서버 메모리는 아직 실제로 측정하지 못했습니다.

## 확인과 남은 작업

- 로컬 단위 테스트 **188/188**, `tsc --noEmit`, `next build`, `git diff --check` 통과.
- 실제 Supabase Storage·DB·OpenAI, 150MiB 실제 작업물, 다중 OCR 동시 처리 비용은 미검증입니다.
- 개발 환경에서 Storage 전체 한도 설정 → `0016` 적용 → 합성 150MiB 파일·회고록 PDF 2개로 저장·OCR·결과 확인 → Vercel 메모리·시간 및 OpenAI 사용량 확인 순서로 검증하세요.
- 이어 적용할 버그 패치는 별도 ZIP의 `BUGFIX_README.md`를 따릅니다.

참고: [Supabase 재개형 업로드](https://supabase.com/docs/guides/storage/uploads/resumable-uploads), [Supabase 파일 크기 제한](https://supabase.com/docs/guides/storage/uploads/file-limits).

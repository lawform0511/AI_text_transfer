# AGENTS.md

## Project Name

AI_text_transfer

## Project Overview

AI_text_transfer는 음성 파일, 녹음 파일, 영상 파일 또는 화상회의 녹화 파일을 업로드하면 AI가 텍스트로 변환하고, 요약, 결정사항, 할 일, 담당자를 추출한 뒤 문서로 다운로드할 수 있는 웹 기반 서비스입니다.

## Development Rules

* 프론트엔드는 Next.js + TypeScript + Tailwind CSS를 사용한다.
* 백엔드는 Python FastAPI를 사용한다.
* AI API 키는 절대 프론트엔드에 노출하지 않는다.
* 음성 텍스트 변환, 요약, 문서 생성은 백엔드에서 처리한다.
* 모든 기능은 작은 단위로 나누어 개발한다.
* 기능 개발 후 TODO.md를 업데이트한다.
* 중요한 진행 내용은 DEVELOPMENT_LOG.md에 기록한다.
* 포트폴리오에 활용할 내용은 PORTFOLIO.md에 정리한다.
* 초보자도 이해할 수 있도록 코드와 주석을 명확하게 작성한다.

## MVP Scope

1차 MVP에서 구현할 기능:

* 음성 파일 업로드
* 음성 파일 텍스트 변환
* AI 요약
* 결정사항 추출
* 할 일 추출
* 담당자 추출
* DOCX 다운로드
* PPTX 다운로드

## Out of Scope for MVP

1차 MVP에서 제외할 기능:

* 실시간 화상회의 연동
* Zoom, Google Meet, Teams 직접 연동
* HWP 완전 지원 (비Windows·한컴 미설치 환경)
* 결제 시스템
* 팀 권한 관리
* 모바일 앱

## Architecture Direction

초기 구조는 다음과 같이 구성한다.

* frontend: 사용자가 보는 웹 화면
* backend: 파일 업로드, 음성 변환, 요약, 문서 생성 처리
* storage: 업로드·변환 결과 파일 (`backend/storage/` — uploads, transcripts, summaries, documents, audio)
* database: SQLite 작업 이력 (`backend/storage/jobs.db`, 설계: `docs/DATABASE.md`)
* deploy: Render (`render.yaml`, `docs/CLOUD_DEPLOY.md`)
* docs: 프로젝트 기획 및 개발 문서 보관
* 인수인계: [`HANDOVER.md`](HANDOVER.md) (루트) — 개인 GitHub/Render 미이관, 로컬 코드 + 회사 계정 신규 셋업

## Data / DB Rules (설계)

* Job 1건 = 변환 1번. 입력은 `file_upload`(첨부) vs `browser_record`(앱 녹음)로 구분한다.
* 변환 산출물(transcript, summary 등)은 DB에 **종류당 1행**만 유지한다.
* **다운로드**는 사용자 PC 로컬 저장만 한다. 클릭마다 DB/서버에 문서를 중복 저장하지 않는다.
* 큰 바이너리(음성·문서)는 `backend/storage/`에 두고, DB에는 경로·텍스트·메타만 둔다.

# Development Log

## 2026-06-23

### 진행 단계

Phase 0 - 프로젝트 폴더 생성 및 기록 체계 구축

### 오늘 진행한 작업

- 프로젝트 이름을 AI_text_transfer로 확정
- 웹 기반 AI 텍스트 변환 및 문서 생성 프로그램으로 개발 방향 결정
- 초기 MVP 기능 범위 정의
- 프로젝트 기본 폴더 구조 설계
- README.md, TODO.md, DEVELOPMENT_LOG.md, PORTFOLIO.md, AGENTS.md 파일 관리 방식 결정

### 프로젝트 목표

음성 파일을 업로드하면 AI가 텍스트로 변환하고, 요약, 결정사항, 할 일, 담당자를 추출한 뒤 DOCX, PPTX, 향후 HWPX/HWP 문서로 다운로드할 수 있는 웹 기반 프로그램을 개발한다.

### 현재 결정한 기술 방향

- 프론트엔드: Next.js + TypeScript + Tailwind CSS
- 백엔드: Python FastAPI
- 음성 텍스트 변환: Speech-to-Text API
- 요약 및 정보 추출: AI 요약 모델
- 문서 생성: python-docx, python-pptx
- HWPX/HWP는 후속 단계에서 검토

### 추가 작업

* AI_text_transfer 프로젝트의 Phase 0 작업을 완료했다.
* README.md, TODO.md, DEVELOPMENT_LOG.md, PORTFOLIO.md, AGENTS.md 파일을 생성하고 초기 내용을 작성했다.
* 프론트엔드 개발을 위해 Next.js 프로젝트를 frontend 폴더에 생성했다.
* TypeScript, Tailwind CSS, ESLint, App Router 기반으로 프론트엔드 환경을 구성했다.
* `npm run dev` 명령어로 프론트엔드 개발 서버 실행을 확인했다.
* 루트 `.gitignore` 파일을 생성하여 환경변수, node_modules, 빌드 파일, 로컬 저장 파일이 Git에 올라가지 않도록 설정했다.


### FastAPI 백엔드 기본 서버 생성

* `backend` 폴더를 생성했다.
* Python 가상환경 `.venv`를 생성했다.
* FastAPI와 실행에 필요한 표준 패키지를 설치했다.
* `requirements.txt` 파일을 생성하여 백엔드 의존성을 기록했다.
* `app/main.py` 파일을 생성하고 기본 FastAPI 앱을 작성했다.
* Next.js 프론트엔드와 통신할 수 있도록 CORS 설정을 추가했다.
* `/` API와 `/health` API를 생성했다.
* `fastapi dev app/main.py` 명령어로 백엔드 서버 실행을 확인했다.
* `http://localhost:8000`에서 기본 응답을 확인했다.
* `http://localhost:8000/docs`에서 FastAPI 자동 문서 페이지를 확인했다.

### 프론트엔드-백엔드 연결 테스트

- `frontend/.env.local` 파일을 생성하고 `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` 환경변수를 설정했다.
- Next.js 메인 페이지에서 FastAPI 백엔드의 `/health` API를 호출하는 테스트 버튼을 구현했다.
- 백엔드 연결 성공 시 `status`와 `service` 값을 화면에 표시하도록 구성했다.

### 프론트엔드 환경변수 인식 문제 해결

프론트엔드에서 백엔드 `/health` API를 호출하는 과정에서 `NEXT_PUBLIC_API_BASE_URL` 환경변수가 인식되지 않는 문제가 발생했다.

원인 확인 항목:
- `.env.local` 파일이 `frontend` 폴더 내부에 있는지 확인
- 파일명이 `.env.local.txt`로 저장되지 않았는지 확인
- 환경변수명에 `NEXT_PUBLIC_` 접두사가 있는지 확인
- `.env.local` 생성 후 Next.js 개발 서버를 재시작했는지 확인

해결 방향:
- `frontend/.env.local` 파일을 정확한 위치에 생성
- `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` 설정
- 프론트엔드 개발 서버를 재시작하여 환경변수 반영


### Phase 1 완료

- Next.js 프론트엔드 프로젝트를 생성했다.
- Windows 환경에서 Turbopack native binding 차단 문제가 발생하여 Webpack 모드로 변경했다.
- FastAPI 백엔드 기본 서버를 생성했다.
- `/`와 `/health` API를 구현했다.
- 프론트엔드에서 백엔드 `/health` API를 호출하여 연결을 확인했다.
- 환경변수 `NEXT_PUBLIC_API_BASE_URL`을 설정했다.

### 다음 작업

Phase 2에서는 메인 화면, 파일 업로드 UI, 요약 방식 선택 UI, 결과 화면 구조를 구현한다.

### Phase 2 — 프론트엔드 기본 화면

- `frontend/src/app/page.tsx`에 대시보드 형태의 메인 화면을 구현했다.
- 음성 파일 선택 UI, 요약 방식 4종, 다운로드 형식(DOCX/PPTX/HWPX·HWP 준비중) 선택 UI를 추가했다.
- 변환 진행 상태 5단계, 결과 미리보기(전체 텍스트·요약·결정사항·할 일·담당자) 영역을 구성했다.
- 백엔드 `/health` 연결 테스트는 화면 하단 개발자 확인 영역으로 축소 유지했다.
- 실제 파일 업로드·변환 API는 아직 연결하지 않았다.


### Phase 2-1 프론트엔드 기본 화면 구현

- AI_text_transfer 메인 화면을 구성했다.
- 음성 파일을 선택할 수 있는 파일 업로드 UI를 구현했다.
- 요약 방식 선택 UI를 구현했다.
  - 기본 요약
  - 회의록 형식
  - 결정사항/할일 중심
  - 발표자료 형식
- 다운로드 형식 선택 UI를 구현했다.
  - DOCX
  - PPTX
  - HWPX 준비중
  - HWP 준비중
- 변환 진행 상태 영역을 구성했다.
- 결과 미리보기 영역을 구성했다.
  - 전체 텍스트
  - 요약
  - 결정사항
  - 할 일
  - 담당자
- 기존 백엔드 `/health` 연결 테스트 기능을 개발자 확인 영역으로 유지했다.
- localhost:3000 화면에서 백엔드 `/health` API 연결 성공을 확인했다.

### Phase 3-1 파일 업로드 API 구현

- FastAPI 백엔드에 `app/routers` 구조를 추가했다.
- `upload.py` 라우터 파일을 생성했다.
- `POST /api/upload` API를 구현했다.
- 업로드 가능한 파일 형식을 mp3, wav, m4a, mp4, webm으로 제한했다.
- 업로드 파일 최대 크기를 200MB로 제한했다.
- 업로드된 파일을 `backend/storage/uploads` 폴더에 저장하도록 구성했다.
- FastAPI `/docs` 화면에서 파일 업로드 테스트를 진행했다.
- 업로드 성공 시 원본 파일명, 저장 파일명, 파일 크기, 저장 경로를 JSON으로 반환하도록 구현했다.

### Phase 3-3 작업 상태 관리 구조 생성 완료

- 업로드된 파일마다 고유한 `job_id`가 생성되는 것을 확인했다.
- 파일 업로드 성공 시 작업 상태가 `uploaded`로 저장되는 것을 확인했다.
- `GET /api/jobs/{job_id}` API를 통해 작업 상태 조회가 정상적으로 되는 것을 확인했다.
- 테스트 파일 `메트라이프.m4a`를 업로드하여 작업 정보가 정상 생성되는 것을 확인했다.
- 생성된 작업 정보에는 원본 파일명, 저장 파일명, 저장 경로, 확장자, 파일 크기, 생성일, 수정일, 오류 메시지가 포함된다.
- 현재 작업 상태 관리 방식은 MVP 단계에 맞춰 메모리 기반 `JOB_STORE`를 사용한다.
- 서버를 재시작하면 기존 작업 정보는 사라지며, 추후 DB 연동 단계에서 영구 저장 구조로 변경할 예정이다.

### 현재 상태

- 파일 업로드 기능 완료
- 업로드 파일 저장 기능 완료
- 작업 ID 생성 기능 완료
- 작업 상태 조회 기능 완료
- 다음 작업은 음성 파일 텍스트 변환 기능 구현이다.


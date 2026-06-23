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

### 현재 상태

* Phase 0 완료
* Phase 1 진행 중
* 프론트엔드 기본 환경 구성 완료
* 다음 작업은 FastAPI 백엔드 기본 서버 생성이다.



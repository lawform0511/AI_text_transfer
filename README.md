# AI_text_transfer

## 1. 프로젝트 소개

AI_text_transfer는 음성 파일, 녹음 파일, 영상 파일 또는 화상회의 녹화 파일을 업로드하면 AI가 대화 내용을 텍스트로 변환하고, 요약 및 주요 내용을 자동으로 정리해주는 웹 기반 프로그램입니다.

사용자는 변환된 텍스트를 바탕으로 다음 결과물을 확인하고 다운로드할 수 있습니다.

* 전체 대화 텍스트
* 핵심 요약
* 주요 결정사항
* 할 일 목록
* 담당자 정보
* DOCX 문서
* PPTX 발표자료
* 향후 HWPX/HWP 문서

## 2. 개발 목적

회의, 인터뷰, 상담, 녹음, 화상 미팅 내용을 사람이 직접 받아쓰고 정리하는 시간을 줄이는 것이 목적입니다.

특히 업무 현장에서 바로 사용할 수 있도록 회의록, 보고서, 발표자료 형태로 자동 변환하는 기능을 개발합니다.

## 3. 핵심 기능

### 1차 MVP 기능

* 음성 파일 업로드
* 음성 파일 텍스트 변환
* AI 요약
* 결정사항 추출
* 할 일 추출
* 담당자 추출
* DOCX 다운로드
* PPTX 다운로드

### 추후 개발 기능

* 영상 파일에서 오디오 추출
* HWPX/HWP 다운로드
* 화자 구분
* 회의록 템플릿 선택
* 작업 이력 저장
* Zoom, Google Meet, Teams 연동
* 회사별 문서 양식 적용

## 4. 기술 스택

### Frontend

* Next.js
* TypeScript
* Tailwind CSS

### Backend

* Python
* FastAPI

### AI

* Speech-to-Text API
* AI 요약 모델

### Document Generation

* python-docx
* python-pptx
* HWPX/HWP 변환 기능은 추후 검토

### Database / Storage

* PostgreSQL
* 로컬 Storage
* 향후 S3 또는 Object Storage 연동

## 5. 개발 관리 문서

이 프로젝트는 개발 과정 전체를 기록합니다.

* README.md: 프로젝트 전체 소개
* TODO.md: 단계별 개발 체크리스트
* DEVELOPMENT_LOG.md: 날짜별 개발 기록
* PORTFOLIO.md: 포트폴리오용 정리
* AGENTS.md: Cursor AI 작업 규칙

## 6. 현재 개발 단계

현재 단계: Phase 0 - 프로젝트 폴더 생성 및 기록 체계 구축



<!-- 백엔드 서버 시작
fastapi dev app/main.py
 -->

 <!-- 프론트엔드 서버 
 npm run dev
  -->
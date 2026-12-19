#!/usr/bin/env python3
"""Render domain-owned Agent Skill entrypoints from the catalog."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from dataclasses import asdict
from functools import cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kgov_runtime.contracts import (  # noqa: E402
    ContractId,
    ContractError,
    OperationId,
    RuntimeContract,
    parse_contracts,
)
from kgov_runtime.json_adapter import strict_json_loads  # noqa: E402

GENERATED_MARKER = "<!-- generated from catalog/domain-skills.json; do not edit -->"
BINDING_START = "<!-- kgov-runtime-binding:start -->"
BINDING_END = "<!-- kgov-runtime-binding:end -->"


# Skill-specific cues distinguish similar requests. Keep shared limits with the capability.
ROUTING_COPY = {
    "agriculture-administrative-document-review": "농지 이용 실태 보고서",
    "agriculture-official-source-evidence-review": "농업경영체 등록",
    "agriculture-policy-evidence-brief": "농가 소득 보전",
    "agriculture-statistics-evidence-brief": "작물별 재배면적·수확량",
    "agriculture-weather-statistics": "기상 여건별 농작물 생산량",
    "ai-product-procurement-readiness-check": "AI 제품 도입 준비",
    "architecture-procedure-evidence-review": "건축 절차별 적용 기준과 증빙 목록",
    "architecture-statistics-evidence-brief": "건축물 용도별 허가·착공 면적",
    "arts-culture-administrative-document-review": "예술인 지원 공고 관련 공문",
    "arts-culture-official-source-evidence-review": "공연장 등록",
    "arts-culture-policy-evidence-brief": "창작 활동 지원",
    "arts-culture-statistics-evidence-brief": "공연 횟수·전시 관람객 수",
    "assembly-bill-vote-lookup": "국회 의안 심사",
    "audit-action-plan-evidence-review": "감사 후속 조치계획서",
    "audit-evidence-cross-check": "감사 증빙의 발급 출처",
    "audit-finding-response-draft-review": "감사 지적사항에 대한 소명 답변서",
    "audit-legal-basis-citation-review": "감사 지적사항에 인용한",
    "audit-records-disclosure-redaction-review": "감사보고서의 제보자·피감사자 정보",
    "bill-comparison-impact-brief": "법안별 영향 비교",
    "budget-settlement-comparison": "회계연도별 예산액·결산액",
    "building-code-citation-check": "건축기준 적용 근거로 든",
    "building-permit-document-precheck": "신청서·첨부도면 등 제출 서류",
    "business-tax-status-lookup": "사업자등록·체납 증명",
    "civil-facility-project-review": "공사 구간·시설점검 위치",
    "civilian-military-regulation-search": "군무원 복무 규정",
    "coast-guard-administrative-document-review": "연안 안전사고 보고서",
    "coast-guard-official-source-evidence-review": "연안 순찰 예정지",
    "coast-guard-policy-evidence-brief": "수상레저 안전관리 대책",
    "coast-guard-statistics-evidence-brief": "해상 조난·구조 인원",
    "committee-minutes-evidence-pack": "상임위원회 회의록 근거 확인",
    "construction-standard-bim-compliance-precheck": "설계도서의 건설기준 조항과 BIM 모델 속성",
    "corporate-industry-information": "기업 공시·산업 동향",
    "corrections-administrative-document-review": "접견·영치금 안내문에 인용한",
    "corrections-official-source-evidence-review": "수용증명서 발급",
    "corrections-policy-evidence-brief": "출소자 사회복귀 지원",
    "corrections-regulation-search": "교정시설 운영 규정 확인",
    "corrections-statistics-evidence-brief": "수용자 수·교정시설 수용률",
    "court-statistics-evidence-brief": "법원 사건 접수·처리 통계",
    "cultural-heritage-administrative-document-review": "유산 보수계획 보고서",
    "cultural-heritage-official-source-evidence-review": "국가유산 현상변경 허가",
    "cultural-heritage-policy-evidence-brief": "전통 건축물 보존 지원",
    "cultural-heritage-source-search": "문화유산 등록 정보",
    "cultural-heritage-statistics-evidence-brief": "유형별 국가유산 지정 건수",
    "customs-civil-complaint-triage-draft": "해외 직구 통관 지연·관세 부과",
    "customs-law-citation-evidence-review": "수입 신고나 관세 부과에 인용한",
    "customs-origin-document-precheck": "협정별 원산지 기준과 품목별 증빙",
    "customs-trade-statistics-brief": "품목별 수출입 실적",
    "cyber-incident-response-plan-evidence-review": "침해사고 대응계획",
    "cybersecurity-procedure-evidence-review": "정보화사업 보안성 검토 단계와 보안 산출물",
    "cybersecurity-statistics-evidence-brief": "침해사고 신고 건수·정보보호 투자액",
    "defense-administrative-document-review": "장병 복지사업 보고서",
    "defense-official-source-evidence-review": "병역 관련 증명",
    "defense-policy-evidence-brief": "병영생활 개선 대책",
    "defense-procurement-notice-search": "국방 분야 공개 조달",
    "defense-statistics-evidence-brief": "병력 규모·국방비 지출",
    "diplomatic-policy-evidence-pack": "대상국별 외교 현안과 조약 관련 정부 입장",
    "diplomatic-treaty-law-citation-review": "조약 이행 검토서에 인용한",
    "disaster-law-citation-evidence-review": "재난 대응·대피 명령의 근거로 든",
    "disaster-public-message-draft-review": "주민 대피 안내문에 넣을 대상 지역",
    "disaster-records-disclosure-redaction-review": "재난 피해조사서의 이재민 정보",
    "disaster-response-plan-evidence-review": "재난 대응계획서",
    "disaster-situation-brief": "재난 상황보고 대상 지역",
    "dmz-policy-source-brief": "비무장지대 보전·이용",
    "education-administrative-document-draft-review": "교육청의 학교 대상 시행 공문",
    "education-civil-complaint-triage-draft": "학교생활·학사 운영",
    "education-policy-evidence-pack": "교육과정 개편이나 학교 교육 정책",
    "education-procurement-notice-search": "학교 물품 구매 계획",
    "education-public-data-search": "장학금 신청·교육 증명",
    "education-records-disclosure-redaction-review": "학생부의 학생·보호자 정보",
    "education-records-lifecycle-review": "학교·교육청 기록물 보존",
    "education-statistics-brief": "학교급별 학생 수·교원 수",
    "election-law-citation-verification": "선거운동 제한 안내에 인용한",
    "election-law-procedure-evidence-review": "선거 절차와 선거법 적용",
    "election-records-disclosure-redaction-review": "선거인명부의 개인 식별정보",
    "election-result-statistics-evidence-brief": "선거구별 득표·투표율",
    "energy-administrative-document-review": "에너지 절약 추진 공문",
    "energy-official-source-evidence-review": "전기공사업 등록",
    "energy-policy-evidence-brief": "재생에너지 보급",
    "energy-statistics-evidence-brief": "발전원별 발전량·전력 소비량",
    "environment-administrative-document-review": "대기오염 저감사업 보고서",
    "environment-air-water-waste": "대기·수질 관측 지점",
    "environment-official-source-evidence-review": "환경 보고서에 인용한 관측 지점",
    "environment-policy-evidence-brief": "노후 차량 배출가스 저감",
    "environment-statistics-evidence-brief": "폐기물 발생량·재활용률",
    "fire-emergency-resource-brief": "구급대 출동·이송 예정지",
    "fire-law-citation-evidence-review": "소방시설 설치·화재 예방 기준에 인용한",
    "fire-records-disclosure-redaction-review": "구급활동일지의 환자 정보",
    "fire-response-statistics-brief": "화재 출동 건수·현장 도착 시간",
    "fire-safety-standard-evidence-pack": "소방시설 안전기준",
    "fiscal-budget-execution-evidence-pack": "세목별 예산 집행",
    "fiscal-law-citation-evidence-review": "예산 집행·결산의 근거로 든",
    "fisheries-weather-statistics": "어업별 어획량·양식 생산량",
    "food-drug-labeling-guidance-evidence-review": "식품·의약품 표시기준",
    "food-drug-public-notice-multilingual-review": "식품·의약품 관련 공지",
    "food-drug-recall-evidence-brief": "식품·의약품 회수 공지",
    "food-drug-safety-check": "식품·의약품 안전정보",
    "forest-recreation-weather": "자연휴양림 방문 예정지",
    "forestry-administrative-document-review": "산불 예방 안내문",
    "forestry-official-source-evidence-review": "임업경영체 등록",
    "forestry-policy-evidence-brief": "산주 조림비",
    "forestry-statistics-evidence-brief": "임목 축적량·산림 면적",
    "fuel-energy-statistics": "유종별 판매가격·에너지 소비량",
    "government-document-hwpx-review": "기관 시행 공문 등 공공문서",
    "healthcare-civil-complaint-triage-draft": "의료기관 이용·진료 불편",
    "healthcare-facility-search": "응급실·검진·장기요양기관",
    "healthcare-policy-statistics-brief": "지역별 병상 수·의료인 수",
    "healthcare-public-notice-multilingual-review": "진료·검진 등 보건의료 공지",
    "hometax-official-guidance-search": "홈택스 세금 신고 절차",
    "ict-administrative-document-review": "정보통신 사업 행정문서의 절차·근거",
    "ict-official-source-evidence-review": "정보통신공사업 등록",
    "ict-policy-domain-research": "도메인 등록·정보통신 정책",
    "ict-policy-evidence-brief": "통신 소외지역 해소",
    "ict-statistics-evidence-brief": "통신망 가입 회선 수·인터넷 보급률",
    "immigration-civil-complaint-triage-draft": "비자·체류 연장 처리 지연",
    "immigration-law-citation-evidence-review": "체류 자격·입국 심사에 인용한",
    "immigration-procedure-search": "체류기간 연장·비자 신청",
    "immigration-records-disclosure-redaction-review": "체류 심사기록의 외국인 식별정보",
    "immigration-statistics-policy-brief": "출입국 인원과 체류 정책",
    "industrial-accident-statistics-brief": "업종별 산업재해율",
    "industry-administrative-document-review": "산업단지 운영 보고서",
    "industry-official-source-evidence-review": "공장등록증명",
    "industry-policy-evidence-brief": "제조업 경쟁력 강화",
    "industry-statistics-evidence-brief": "제조업 생산지수·공장 가동률",
    "infrastructure-maintenance-evidence-review": "교량·도로 유지보수 계획서",
    "infrastructure-procedure-evidence-review": "교량·도로 점검 결과보고서",
    "infrastructure-statistics-evidence-brief": "교량·터널 수와 노후 시설 비율",
    "inter-korean-policy-timeline-evidence-pack": "남북관계 정책 변화 연표",
    "ip-policy-statistics-evidence-brief": "지식재산 지원사업 성과 지표",
    "judgment-citation-evidence-pack": "판결문에 인용한",
    "judicial-records-disclosure-redaction-review": "판결문·사건기록의 당사자 정보",
    "judicial-records-lifecycle-review": "재판기록 이관·폐기",
    "kma-weather-forecast": "읍면동별 강수·기온 예보 대상지",
    "korean-patent-lookup": "선행기술 문헌의 공개번호·공개일 등 근거 자료",
    "kosis-statistics-lookup": "국가통계표의 지역별 지표",
    "labor-civil-complaint-triage-draft": "임금 체불·근로시간",
    "labor-job-law-research": "채용공고·근로기준",
    "labor-law-citation-evidence-review": "근로조건·임금 산정 근거로 든",
    "land-building-housing-research": "토지·등기·공공주택 현황",
    "land-transport-procedure-evidence-review": "교통시설 사업 협의 공문",
    "land-transport-statistics-evidence-brief": "교통수단별 이용객 수·여객 수송량",
    "law-court-registry-research": "법원 공고·등기 절차 조사",
    "legislative-enacted-law-citation-review": "법령 제·개정 검토서에 인용한",
    "legislative-records-disclosure-redaction-review": "법안 심사자료의 진술인 정보",
    "library-administrative-document-review": "장서 점검 공문·독서문화 행사 안내문",
    "library-official-source-evidence-review": "사립도서관 등록·도서 납본",
    "library-policy-evidence-brief": "작은도서관 운영 지원",
    "library-statistics-evidence-brief": "장서 수·자료 대출 건수",
    "livestock-administrative-document-review": "가축 방역 안내 공문",
    "livestock-disease-statistics": "가축질병 발생 건수·사육 마릿수",
    "livestock-official-source-evidence-review": "축산업 허가",
    "livestock-policy-evidence-brief": "축사 방역비",
    "livestock-statistics-evidence-brief": "축종별 사육 마릿수·축산 농가 수",
    "local-council-agenda-draft-review": "지방의회 상정 의안",
    "local-council-budget-bill-comparison": "지방의회 심의용 예산안 비교",
    "local-council-minutes-ordinance": "지방의회 회의록·조례안 검토",
    "local-council-procedure-evidence-review": "의안 심사·상정 절차를 담은 회의자료",
    "local-council-statistics-evidence-brief": "회기별 발의·의결 건수",
    "local-election-candidate-lookup": "지방선거 후보자 등록",
    "local-finance-evidence-pack": "지방재정 예산·결산",
    "local-government-administrative-document-draft-review": "시군구 사업 추진 공문",
    "local-government-business-status": "지역 영업 인허가·생활정보",
    "local-government-civil-complaint-triage-draft": "시군구 생활 불편이나 주민센터 업무",
    "local-government-public-policy-evidence-pack": "시군구 주민참여 사업이나 자치단체 시책",
    "local-ordinance-draft-review": "조례안 등 자치법규안의 상위법 위임 근거와 조문 구성",
    "local-tax-ordinance-search": "지방세 조례·세율 검토",
    "marine-fisheries-administrative-document-review": "어항 정비사업 보고서",
    "marine-fisheries-official-source-evidence-review": "어업 면허",
    "marine-fisheries-policy-evidence-brief": "어가 경영 안정",
    "marine-fisheries-statistics-evidence-brief": "어종별 어획량·양식 생산량",
    "maritime-safety-brief": "연안 구조 활동 예정지",
    "medical-benefit-criteria-evidence-pack": "의료 급여 적용 기준",
    "meteorology-administrative-document-review": "기상특보 안내문",
    "meteorology-official-source-evidence-review": "기상 보고서에 인용한 예보 지점",
    "meteorology-policy-evidence-brief": "기상 재해 피해 복구",
    "meteorology-statistics-evidence-brief": "월별 강수량·폭염 일수",
    "military-civil-service-administrative-document-review": "군무원 인사발령 공문",
    "military-civil-service-official-source-evidence-review": "군무원 경력증명",
    "military-civil-service-policy-evidence-brief": "군무원 처우 개선",
    "military-civil-service-statistics-evidence-brief": "군무원 직렬별 정원·현원",
    "museum-object-provenance-research": "박물관 소장품 출처",
    "museum-research-administrative-document-review": "소장품 대여 공문",
    "museum-research-official-source-evidence-review": "박물관 등록",
    "museum-research-policy-evidence-brief": "박물관 유물 수집 원칙",
    "museum-research-statistics-evidence-brief": "박물관 소장품 수·전시 실적",
    "national-rd-program-evidence-brief": "국가 연구개발 사업",
    "national-subsidy-project-evidence-review": "국고보조사업 지원 근거",
    "national-tax-statistics-lookup": "세목별 국세 징수액",
    "official-country-brief": "국가별 외교 현황 브리프",
    "official-notice-multilingual-translation-review": "민원 안내문 등 공공안내문",
    "official-research-brief": "연구보고서 출처 검토",
    "official-statistics-methodology-evidence-review": "통계 조사 설계·추정 방법",
    "overseas-safety-country-brief": "국가별 여행경보·해외 안전",
    "patent-claim-citation-evidence-review": "청구항 요소별 인용 문헌과 인용 위치",
    "patent-procedure-evidence-review": "특허 절차별 적용 기준과 증빙",
    "patent-statistics-evidence-brief": "기술 분야별 출원·등록 건수",
    "performance-arts-search": "공연 일정·공연시설",
    "police-civil-complaint-triage-draft": "지구대 대응·신고 처리",
    "police-crime-statistics-brief": "범죄 유형별 발생·검거 건수",
    "police-law-citation-evidence-review": "경찰관 직무집행·수사 절차에 인용한",
    "police-lost-property-lookup": "유실물 신고·반환",
    "police-records-disclosure-redaction-review": "신고·수사기록의 신고인 정보",
    "postal-administrative-document-review": "우편 취급 안내문",
    "postal-code-delivery-tracking": "우편번호·배송 절차",
    "postal-official-source-evidence-review": "우편물 관련 증명",
    "postal-policy-evidence-brief": "도서산간 우편 서비스",
    "postal-statistics-evidence-brief": "우편물 종류별 접수·배달 물량",
    "privacy-impact-evidence-review": "개인정보 영향평가",
    "privacy-security-baseline-review": "개인정보 보호 기준",
    "probation-administrative-document-review": "수강명령 안내문·준수사항 통지서에 명시한",
    "probation-compliance-search": "보호관찰 처분·준수사항 확인",
    "probation-official-source-evidence-review": "사회봉사명령 이행",
    "probation-policy-evidence-brief": "재범 방지 프로그램",
    "probation-statistics-evidence-brief": "보호관찰 대상자·사회봉사명령 집행 건수",
    "procurement-law-citation-evidence-review": "입찰 참가 자격·계약 기준으로 제시한",
    "procurement-records-disclosure-redaction-review": "입찰 평가표의 업체 정보와 영업비밀",
    "procurement-specification-hwpx-review": "입찰 규격서",
    "property-tax-land-housing-research": "재산세 산정용 토지·주택 공시자료",
    "prosecution-administrative-document-review": "사건 처분 안내문에 기재한",
    "prosecution-legal-basis-research": "검찰의 사건 처리 근거 조사",
    "prosecution-official-source-evidence-review": "사건사고 사실증명",
    "prosecution-policy-evidence-brief": "형사조정·피해자 지원 제도",
    "prosecution-statistics-evidence-brief": "사건 접수·기소·불기소 건수",
    "public-administration-administrative-document-draft-review": "중앙부처 업무계획서",
    "public-administration-civil-complaint-triage-draft": "중앙부처 소관이나 부처 간 이송",
    "public-administration-legal-citation-verification": "행정처분 근거로 제시한",
    "public-administration-public-policy-evidence-pack": "중앙부처 간 행정제도 개선안",
    "public-ai-impact-assessment-draft-review": "AI 영향평가서의 권리·안전 영향과 완화조치",
    "public-ai-risk-management-plan-review": "AI 위험관리계획의 사고대응·중단 조건",
    "public-event-security-review": "공개행사 안전점검",
    "public-it-operations-check": "공공시스템 운영 점검",
    "public-it-procedure-evidence-review": "정보화사업 단계별 산출물과 인수인계",
    "public-it-project-procedure-check": "공공 정보화사업 발주·검수 절차",
    "public-it-security-checklist-review": "정보시스템 보안 점검표의 항목별 증빙",
    "public-it-statistics-evidence-brief": "공공 정보시스템 가동률·장애 건수",
    "public-library-holdings-search": "공공도서관 소장자료 이용 절차",
    "public-procurement-plan-check": "나라장터 물품·용역·공사",
    "public-record-disclosure-redaction-review": "공공기록물의 개인정보와 비공개 항목",
    "public-tourism-information": "관광지 이용",
    "public-transit-map-research": "대중교통 노선·환승 경로",
    "records-classification-hwpx": "기록물 분류표",
    "records-management-procedure-evidence-review": "기록물 평가·이관 절차",
    "records-management-statistics-evidence-brief": "기록물 이관·폐기 실적",
    "records-retention-schedule-review": "단위과제별 보존기간표",
    "regional-development-administrative-document-review": "지역 재생사업 회의자료",
    "regional-development-housing-land": "지역개발 사업지의 주택·토지 현황과 혼잡도",
    "regional-development-official-source-evidence-review": "개발행위 허가",
    "regional-development-policy-evidence-brief": "인구감소지역 정주 지원",
    "regional-development-statistics-evidence-brief": "지역별 정주 인구·개발사업 실적",
    "regulatory-notice-comparison-review": "식품·의약품 규제고시 개정 전후 차이",
    "research-administrative-document-review": "연구과제 결과보고서",
    "research-official-source-evidence-review": "학술연구 관련 증명",
    "research-policy-evidence-brief": "연구윤리 제도 개선",
    "research-statistics-evidence-brief": "학술논문 발표·인용 실적",
    "rural-extension-administrative-document-review": "영농 시범사업 결과보고서",
    "rural-extension-brief": "영농지도 교육 참여 농가 수",
    "rural-extension-official-source-evidence-review": "농업기술센터 교육 신청",
    "rural-extension-policy-evidence-brief": "농업기술 보급·현장지도 교육 지원",
    "rural-extension-statistics-evidence-brief": "영농 교육 참여 인원·지도 실적",
    "school-facility-safety-plan-review": "학교시설 안전점검 계획서",
    "school-policy-document-review": "학교 교육과정 운영계획서",
    "science-technology-procedure-evidence-review": "국가 연구개발 과제 심의자료",
    "science-technology-statistics-evidence-brief": "연구개발비·연구인력 규모",
    "science-technology-trend-search": "특허·기술 동향 보고서",
    "security-protection-administrative-document-review": "공개 행사 안전관리 보고서",
    "security-protection-official-source-evidence-review": "경호 관련 공개 지침",
    "security-protection-policy-evidence-brief": "공개 행사 경호 기준",
    "security-protection-statistics-evidence-brief": "공개된 행사 경호 지원 건수",
    "sme-administrative-document-review": "소상공인 지원사업 안내문",
    "sme-official-source-evidence-review": "중소기업 확인서",
    "sme-policy-evidence-brief": "소기업 정책자금",
    "sme-startup-due-diligence": "창업 지원 신청·사업자 확인",
    "sme-statistics-evidence-brief": "중소기업 종사자 수·창업률",
    "sports-administrative-document-review": "생활체육대회 운영 보고서",
    "sports-official-source-evidence-review": "체육시설업 신고",
    "sports-policy-evidence-brief": "공공 체육시설 이용료 감면",
    "sports-results-facility-search": "경기 결과·체육시설",
    "sports-statistics-evidence-brief": "생활체육 참여율·체육시설 수",
    "statistical-release-evidence-brief": "공표 통계의 기준시점별 값",
    "statistics-civil-complaint-triage-draft": "통계 공표 일정·자료 이용",
    "statistics-quality-evidence-pack": "국가통계 품질 진단",
    "tariff-hs-code-research": "수입물품 품목분류·관세율",
    "tax-administrative-document-draft-review": "세무서 납세 안내문",
    "tax-civil-complaint-triage-draft": "세금 신고·환급 지연",
    "tax-document-hwpx-review": "납세 고지서 등 세무 공문서",
    "tax-law-bill-research": "현행 세법 조사·개정안 검토",
    "tax-policy-evidence-pack": "납세 지원 제도",
    "technology-impact-evidence-pack": "신기술의 사회·경제적 영향",
    "tourism-administrative-document-review": "관광지 운영 보고서",
    "tourism-official-source-evidence-review": "관광사업 등록",
    "tourism-policy-evidence-brief": "지역 관광 활성화",
    "tourism-statistics-evidence-brief": "지역별 방문객 수·숙박 일수",
    "traffic-safety-statistics-brief": "교통사고 건수·사망자 수",
    "transport-policy-project-evidence-pack": "교통망 확충 사업",
    "treaty-diplomatic-document-source-check": "조약 원문·외교문서 출처",
    "unification-law-citation-evidence-review": "남북교류 정책의 근거로 든",
    "unification-policy-source-search": "남북교류 신청 절차",
    "unification-policy-statistics-brief": "남북 교류 인원·교역액",
    "urban-planning-administrative-document-review": "도시관리계획 변경 보고서",
    "urban-planning-density-land": "도시계획 구역별 혼잡도·토지·주택 현황",
    "urban-planning-official-source-evidence-review": "도시관리계획 고시 등 공식 공간자료",
    "urban-planning-policy-evidence-brief": "개발제한구역 조정",
    "urban-planning-statistics-evidence-brief": "용도지역별 면적·도시화율",
    "welfare-administrative-document-draft-review": "복지사업 신청 안내문",
    "welfare-civil-complaint-triage-draft": "복지급여 신청 지연·수급 문의",
    "welfare-eligibility-evidence-check": "복지사업 수급 요건",
    "welfare-pension-support-search": "복지급여·연금 신청",
    "welfare-policy-statistics-brief": "복지급여 수급 가구 수",
    "workplace-safety-policy-evidence-pack": "사업장 안전관리 대책",
}

ROUTING_TEMPLATES = {
    "kosis-official-statistics": (
        "{topic} 등 수치의 출처나 비교표가 필요할 때 사용합니다. "
        "자동 조회가 차단되어 담당자가 확보한 KOSIS 통계표에서 표 번호·기간·단위와 누락 항목을 정리합니다. "
        "인과관계는 판단하지 않습니다."
    ),
    "official-source-research": (
        "{topic} 등에 관한 정부24 공개 안내 페이지 한 건의 제목·메타데이터만 확인할 때 사용합니다. "
        "자동 조회가 차단되어 담당자가 확인할 항목을 정리합니다."
    ),
    "administrative-document-draft-review": (
        "비식별 처리한 {topic} 등 행정문서를 검토할 때 사용합니다. "
        "초안의 수치·인용·증빙 확인 항목을 정리하고 결재는 담당자에게 맡깁니다."
    ),
    "welfare-health-safety-research": (
        "{topic} 등에 관한 문의에는 실제 데이터 조회가 차단된 이유와 담당기관에 직접 확인할 항목을 안내합니다. "
        "자격이나 안전 여부는 판단하지 않습니다."
    ),
    "public-policy-evidence-pack": (
        "{topic} 등에 관한 정책·민원 근거가 필요할 때 주장별로 공식 출처와 상충·미확인 사항을 묶습니다. "
        "결정은 담당자에게 맡깁니다."
    ),
    "civil-complaint-triage-draft": (
        "{topic} 등 비식별 민원의 분류나 회신이 필요할 때 소관 검토와 답변 초안 작성 절차를 안내합니다. "
        "처분·발송은 하지 않습니다."
    ),
    "public-record-disclosure-redaction-review": (
        "{topic} 등의 공개 범위를 검토할 때 비식별 자료를 바탕으로 부분공개·마스킹 확인 항목을 정리합니다. "
        "공개 결정은 담당자가 합니다."
    ),
    "korean-legal-citation-verification": (
        "조문·판례 인용 검증 절차를 확인할 때 사용합니다. {topic} 조항 등이 대상입니다. "
        "공식 원문 조회가 차단되어 현재는 합성 예제만 검증할 수 있습니다. 법적 효력은 판단하지 않습니다."
    ),
    "public-it-project-procedure-review": (
        "{topic} 등 절차 점검에 사용합니다. 비식별 자료로 담당자가 확인할 절차·증빙 항목을 정리하며 "
        "승인은 하지 않습니다."
    ),
    "disaster-geospatial-brief": (
        "{topic} 등의 기상 근거가 필요할 때 사용합니다. "
        "자동 조회가 차단되어 담당자가 확보한 기상청 단기예보에서 기준시각·격자와 출처를 정리합니다. "
        "현장 안전 판단은 담당자에게 맡깁니다."
    ),
    "building-permit-document-precheck": (
        "건축 인허가 신청 전 {topic} 검토가 필요할 때 누락 서류와 확인할 근거를 정리합니다. "
        "허가 판단과 제출은 담당자에게 맡깁니다."
    ),
    "construction-standard-bim-compliance-precheck": (
        "{topic} 대조가 필요할 때 기준 버전과 증빙 누락을 점검할 목록을 만듭니다. "
        "설계 적합성·안전성은 판정하지 않습니다."
    ),
    "korean-law-bill-research": (
        "{topic}에 참고할 법령이 필요할 때 사용합니다. "
        "자동 검색이 차단되어 담당자가 확보한 검색 결과에서 법령명·ID·시행일만 정리합니다. "
        "조문 원문·개정 이력·의안·표결·회의록은 별도로 확인해야 합니다."
    ),
    "land-housing-geospatial-research": (
        "{topic} 조회 요청에 사용합니다. "
        "실제 데이터 조회가 차단되어 공식 출처와 담당자가 직접 확인할 기준일·대상 범위를 안내합니다."
    ),
    "local-ordinance-draft-review": (
        "{topic} 검토 요청에 사용합니다. "
        "초안에서 확인할 근거와 누락 항목을 정리하며 법률 해석과 확정은 담당자에게 맡깁니다."
    ),
    "official-notice-multilingual-translation-review": (
        "{topic} 번역을 검토할 때 원문과 대조할 공식 용어·숫자·날짜를 정리합니다. "
        "언어별 감수와 게시 승인은 담당자에게 맡깁니다."
    ),
    "patent-prior-art-evidence-pack": (
        "{topic} 검토를 위해 제공한 비식별 자료를 접수하고 근거 확인 항목을 정리합니다. "
        "특허 검색이나 신규성 판단은 하지 않습니다."
    ),
    "public-ai-governance-review": (
        "{topic} 등을 검토할 때 사용합니다. "
        "초안의 근거와 담당자 확인 항목을 정리하며 위험 등급·운영 승인 여부는 결정하지 않습니다."
    ),
    "public-document-hwpx": (
        "{topic} 검토 시 승인된 HWPX 파일에서 구역 수와 추출 글자 수를 정리합니다. "
        "원문을 출력하거나 원본을 변경하지 않습니다."
    ),
    "public-procurement-research": (
        "{topic} 관련 발주계획을 검토할 때 사용합니다. "
        "자동 조회가 차단되어 담당자가 확보한 발주계획에서 사업명·발주기관·예정금액·일정을 정리합니다. "
        "투찰·계약은 하지 않습니다."
    ),
    "public-records-lifecycle-review": (
        "{topic} 검토 시 분류 근거와 보존기간·이관·폐기 전 확인 항목을 정리합니다. "
        "보존기간을 확정하거나 기록물을 변경하지 않습니다."
    ),
    "regulated-trade-procedure-precheck": (
        "{topic} 사전점검 요청에 사용합니다. "
        "품목번호·유효기간과 미비 서류를 확인할 목록을 만들며 원산지 판정·신고는 하지 않습니다."
    ),
}


def load_catalog(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def fixture_receipt(
    module: str, argv: tuple[str, ...]
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-m", "scripts.offline_fixture", module, *argv],
        cwd=ROOT,
        check=False,
        capture_output=True,
        timeout=30,
        env=os.environ | {"PYTHONIOENCODING": "utf-8"},
    )


def render_domain_skill(
    domain: dict[str, Any],
    skill: dict[str, Any],
    capability: dict[str, Any],
    contract: RuntimeContract,
    example: dict[str, Any],
) -> str:
    name = skill["name"]
    capability_slug = skill["capability"]
    request = ROUTING_TEMPLATES[capability_slug].format(topic=ROUTING_COPY[name])
    boundary = skill["boundary"]
    if boundary == "manual-review-only":
        request += " 공개정보만 사용하며 담당자가 직접 검토합니다."
    elif capability_slug == "official-source-research":
        request += " 읽기 전용이며 실제 업무 데이터는 조회하지 않습니다." if boundary == "read-only" else " 검토 초안만 작성합니다."
    description = f"{domain['domain']} 업무 중 {request} ({boundary})"
    references = skill["reference_skills"]
    reference_line = (
        ", ".join(f"`{item}`" for item in references) if references else "없음"
    )
    task_checks = skill.get("task_checks", [])
    binding = skill["runtime_binding"]
    operation = next(
        item for item in contract.operations if item.id == binding["operation"]
    )
    fixed_input = binding["fixed_input"]
    fixture_argv = list(operation.fixture_argv or ())
    procedure_path = f"docs/capabilities/{capability_slug}/procedure.md"
    contract_path = f"docs/capabilities/{capability_slug}/runtime-contract.md"
    command = shlex.join(["python3", "-m", contract.module, *fixture_argv])
    machine_contract = {
        "binding": binding,
        "module": contract.module,
        "schema_status": operation.schema_status,
        "network_mode": contract.network_mode,
        "source_policy_ids": list(operation.source_policy_ids),
        "source_output_mode": operation.source_output_mode,
        "fixture_argv": fixture_argv,
        "input_schema": operation.input_schema.document(),
        "output_schema": operation.output_schema.document(),
        "exit_codes": asdict(contract.exit_codes),
        "example_result": example,
    }
    output_fields = ", ".join(
        f"`{name}`" for name, _ in operation.output_schema.properties
    )
    lines = [
        "---",
        f"name: {name}",
        f"description: {json.dumps(description, ensure_ascii=False)}",
        "metadata:",
        f"  domain: {json.dumps(domain['domain'], ensure_ascii=False)}",
        f"  capability: {json.dumps(capability_slug)}",
        f"  runtime_contract: {json.dumps(contract.id)}",
        f"  operation: {json.dumps(operation.id)}",
        f"  role: {json.dumps(skill['role'])}",
        "---",
        "",
        GENERATED_MARKER,
        "",
        f"# {skill['title']}",
        "",
        f"- Domain: **{domain['domain']}**",
        f"- 내부 capability: `{capability_slug}`",
        f"- 실행 상태: `{capability['execution_status']}` / live smoke `{capability['live_smoke']}`",
        f"- 실행 경계: `{skill['boundary']}`",
        f"- Reference Skill: {reference_line}",
        "",
        "## Runtime binding",
        "",
        f"- Contract: `{contract.id}`",
        f"- Operation: `{operation.id}`",
        f"- Fixed input: `{json.dumps(fixed_input, ensure_ascii=False, sort_keys=True)}`",
        f"- Output fields: {output_fields}",
        "",
        BINDING_START,
        "```json",
        json.dumps(machine_contract, ensure_ascii=False, indent=2, sort_keys=True),
        "```",
        BINDING_END,
        "",
    ]
    if task_checks:
        lines.extend(
            [
                "## 업무별 추가 체크",
                "",
                *(f"- {check}" for check in task_checks),
                "",
            ]
        )
    lines.extend(
        [
            "## 절차",
            "",
            f"1. 전체 저장소 checkout이 필요합니다. Skill 디렉터리만 복사해서 실행하지 않습니다. 클라이언트와 모든 명령은 `kgov_runtime/`, `docs/`, `tests/`가 있는 저장소 루트에서 실행하고, 루트 기준 `{procedure_path}`와 `{contract_path}`를 먼저 읽습니다.",
            f"2. `{command}`로 합성 fixture 계약을 검증합니다. 이는 사용자가 제공한 파일을 읽거나 검증한 결과가 아닙니다.",
            "3. 제공된 로컬 입력은 procedure의 실제 입력 절차와 제한에 따라 별도로 검사합니다. 파일이 없거나 읽을 수 없으면 차단 상태를 보고하고 fixture로 대신 검증했다고 주장하지 않습니다.",
            "4. live 실행은 capability manifest의 credential·proxy·허용 host 경계를 충족할 때만 수행합니다.",
            f"5. {capability['manual_handoff_gate']}",
            "6. fixture 성공, 로컬 입력 검사, URL 도달, live 검증을 서로 다른 증거로 보고합니다.",
            "",
        ]
    )
    if capability_slug in {
        "public-document-hwpx", "administrative-document-draft-review"
    }:
        lines.extend(
            [
                "## 실제 로컬 입력",
                "",
                f"저장소 루트에서 `python3 -m {contract.module} PATH`를 실행합니다. `PATH`는 사용자가 제공하고 읽기를 승인한 로컬 파일 경로로 바꾸고, 공백이 있으면 따옴표로 감쌉니다. `--fixture`와 함께 쓰지 않습니다. 입력 형식과 제한은 위 procedure를 따릅니다.",
                "위 Runtime binding의 `fixed_input`과 예시는 합성 fixture 전용 계약이며, 실제 파일 검사 결과가 아닙니다.",
                "",
            ]
        )
    lines.extend(
        [
            "## 금지",
            "",
            "- 이 Skill을 근거로 원본 변경·제출·결재·발송을 자동 수행하지 않습니다.",
            "- 비밀값이나 원문 개인정보를 로그·결과·fixture에 남기지 않습니다.",
            "- 내부 capability를 별도 top-level `skills/` 제품 표면으로 복제하지 않습니다.",
            "",
        ]
    )
    return "\n".join(lines)


def fixture_examples(
    data: dict[str, Any],
    contracts: tuple[RuntimeContract, ...],
) -> dict[OperationId, dict[str, Any]]:
    by_id = {contract.id: contract for contract in contracts}
    commands: dict[
        tuple[ContractId, OperationId],
        tuple[RuntimeContract, tuple[str, ...]],
    ] = {}
    for domain in data["domains"]:
        for skill in domain["skills"]:
            binding = skill["runtime_binding"]
            contract_id = ContractId(binding["contract_id"])
            operation_id = OperationId(binding["operation"])
            contract = by_id[contract_id]
            operation = next(
                item for item in contract.operations if item.id == operation_id
            )
            if operation.fixture_argv is None:
                raise ContractError("binding-without-fixture", operation_id)
            operation.input_schema.validate(binding["fixed_input"])
            fixed_argv = tuple(binding["fixed_input"]["argv"])
            if fixed_argv != operation.fixture_argv:
                raise ContractError("binding-fixture-mismatch", operation_id)
            commands[(contract_id, operation_id)] = (
                contract,
                operation.fixture_argv,
            )
    examples: dict[OperationId, dict[str, Any]] = {}
    for (_, operation_id), (contract, argv) in commands.items():
        receipt = fixture_receipt(contract.module, argv)
        if receipt.returncode != contract.exit_codes.success or receipt.stderr:
            raise subprocess.CalledProcessError(
                receipt.returncode,
                receipt.args,
                output=receipt.stdout,
                stderr=receipt.stderr,
            )
        output = strict_json_loads(receipt.stdout)
        if not isinstance(output, dict):
            raise TypeError(operation_id)
        contract.validate_output(operation_id, output)
        examples[operation_id] = output
    return examples


def expected_domain_skills(data: dict[str, Any], root: Path = ROOT) -> dict[Path, str]:
    capabilities = {item["slug"]: item for item in data["shared_capabilities"]}
    contracts = parse_contracts(data)
    contracts_by_id = {contract.id: contract for contract in contracts}
    examples = fixture_examples(data, contracts)
    expected: dict[Path, str] = {}
    for domain in data["domains"]:
        for skill in domain["skills"]:
            path = (
                root
                / "domains"
                / domain["domain"]
                / "skills"
                / skill["name"]
                / "SKILL.md"
            )
            binding = skill["runtime_binding"]
            contract = contracts_by_id[ContractId(binding["contract_id"])]
            operation_id = OperationId(binding["operation"])
            expected[path] = render_domain_skill(
                domain,
                skill,
                capabilities[skill["capability"]],
                contract,
                examples[operation_id],
            )
    return expected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail when generated Skill entrypoints are missing or stale",
    )
    args = parser.parse_args()
    data = load_catalog(ROOT / "catalog/domain-skills.json")
    expected = expected_domain_skills(data)
    stale = [
        path
        for path, content in expected.items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    ]
    if args.check:
        if stale:
            for path in stale:
                print(f"ERROR stale domain Skill: {path.relative_to(ROOT)}")
            return 1
        print(f"PASS domain_skills={len(expected)}")
        return 0
    for path, content in expected.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"rendered_domain_skills={len(expected)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

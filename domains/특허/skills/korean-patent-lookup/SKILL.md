---
name: korean-patent-lookup
description: "특허 업무 중 선행기술 문헌의 공개번호·공개일 등 근거 자료 검토를 위해 제공한 비식별 자료를 접수하고 근거 확인 항목을 정리합니다. 특허 검색이나 신규성 판단은 하지 않습니다. (read-only)"
metadata:
  domain: "특허"
  capability: "patent-prior-art-evidence-pack"
  runtime_contract: "kgov/patent-prior-art-evidence-pack/v1"
  operation: "kgov/patent-prior-art-evidence-pack/review-case/v1"
  role: "primary"
---

<!-- generated from catalog/domain-skills.json; do not edit -->

# 특허 선행기술 근거 입력 검토 접수

- Domain: **특허**
- 내부 capability: `patent-prior-art-evidence-pack`
- 실행 상태: `fixture-verified` / live smoke `not-run`
- 실행 경계: `read-only`
- Reference Skill: `korean-patent-search`

## Runtime binding

- Contract: `kgov/patent-prior-art-evidence-pack/v1`
- Operation: `kgov/patent-prior-art-evidence-pack/review-case/v1`
- Fixed input: `{"argv": ["--fixture"]}`
- Output fields: `manual_review_required`, `fact_count`, `source_ref_count`, `review_type`, `receipt_assurance`, `source_output_mode`, `basic_identifier_scan`, `manual_review_reasons`, `prohibited_decisions`, `required_checks`, `source_assurance_levels`, `accepted`, `status`, `permitted_output`

<!-- kgov-runtime-binding:start -->
```json
{
  "binding": {
    "contract_id": "kgov/patent-prior-art-evidence-pack/v1",
    "fixed_input": {
      "argv": [
        "--fixture"
      ]
    },
    "operation": "kgov/patent-prior-art-evidence-pack/review-case/v1"
  },
  "example_result": {
    "accepted": true,
    "basic_identifier_scan": "no-match-not-proof-of-redaction",
    "fact_count": 1,
    "manual_review_reasons": [
      "license-unverified",
      "policy-outcome-manual-review",
      "redistribution-link-only"
    ],
    "manual_review_required": true,
    "permitted_output": "prior-art-evidence-pack-draft-only",
    "prohibited_decisions": [
      "novelty-decision",
      "inventive-step-decision",
      "infringement-or-registration-opinion"
    ],
    "receipt_assurance": "policy-matched-not-cryptographic-authenticity-proof",
    "required_checks": [
      "publication-number-and-date",
      "claim-element-citation-map",
      "family-duplicate-and-gap-review"
    ],
    "review_type": "prior-art-evidence-pack",
    "source_assurance_levels": [
      "policy-verified-not-authenticity-proof"
    ],
    "source_output_mode": "link-only",
    "source_ref_count": 2,
    "status": "admitted-pending-human-review"
  },
  "exit_codes": {
    "input_error": 2,
    "policy_blocked": 3,
    "review_blocked": 1,
    "success": 0,
    "upstream_error": 4
  },
  "fixture_argv": [
    "--fixture"
  ],
  "input_schema": {
    "additionalProperties": false,
    "properties": {
      "argv": {
        "items": {
          "type": "string"
        },
        "type": "array"
      }
    },
    "required": [
      "argv"
    ],
    "type": "object"
  },
  "module": "kgov_runtime.capabilities.patent_prior_art_evidence_pack",
  "network_mode": "mixed",
  "output_schema": {
    "additionalProperties": false,
    "properties": {
      "accepted": {
        "const": true,
        "type": "boolean"
      },
      "basic_identifier_scan": {
        "const": "no-match-not-proof-of-redaction",
        "type": "string"
      },
      "fact_count": {
        "minimum": 0,
        "type": "integer"
      },
      "manual_review_reasons": {
        "items": {
          "enum": [
            "caller-declared-source",
            "policy-outcome-manual-review",
            "license-unverified",
            "redistribution-link-only"
          ],
          "type": "string"
        },
        "type": "array"
      },
      "manual_review_required": {
        "const": true,
        "type": "boolean"
      },
      "permitted_output": {
        "const": "prior-art-evidence-pack-draft-only",
        "type": "string"
      },
      "prohibited_decisions": {
        "items": {
          "type": "string"
        },
        "type": "array"
      },
      "receipt_assurance": {
        "enum": [
          "policy-matched-not-cryptographic-authenticity-proof",
          "caller-declared-not-live-retrieval-proof"
        ],
        "type": "string"
      },
      "required_checks": {
        "items": {
          "type": "string"
        },
        "type": "array"
      },
      "review_type": {
        "enum": [
          "claim-element-mapping",
          "prior-art-evidence-pack"
        ],
        "type": "string"
      },
      "source_assurance_levels": {
        "items": {
          "enum": [
            "caller-declared",
            "policy-verified-not-authenticity-proof"
          ],
          "type": "string"
        },
        "type": "array"
      },
      "source_output_mode": {
        "enum": [
          "projected-records",
          "link-only"
        ],
        "type": "string"
      },
      "source_ref_count": {
        "minimum": 0,
        "type": "integer"
      },
      "status": {
        "const": "admitted-pending-human-review",
        "type": "string"
      }
    },
    "required": [
      "manual_review_required",
      "fact_count",
      "source_ref_count",
      "review_type",
      "receipt_assurance",
      "source_output_mode",
      "basic_identifier_scan",
      "manual_review_reasons",
      "prohibited_decisions",
      "required_checks",
      "source_assurance_levels",
      "accepted",
      "status",
      "permitted_output"
    ],
    "type": "object"
  },
  "schema_status": "active",
  "source_output_mode": "none",
  "source_policy_ids": []
}
```
<!-- kgov-runtime-binding:end -->

## 업무별 추가 체크

- review-case는 사용자가 제공한 비식별 근거 입력의 로컬 admission이며 특허 검색·문헌 조회가 아님
- 공개번호·공개일·청구항별 인용 위치·문헌 누락은 반환된 required_checks에 따라 담당자가 별도 검토
- 별도 inspect-source도 URL 페이지 메타데이터 확인일 뿐 검색 엔진이 아니며 현재 KIPRIS/KIPO 정책 비활성으로 차단됨
- 신규성·진보성·침해 판단은 변리사 검토로 이관

## 절차

1. 전체 저장소 checkout이 필요합니다. Skill 디렉터리만 복사해서 실행하지 않습니다. 클라이언트와 모든 명령은 `kgov_runtime/`, `docs/`, `tests/`가 있는 저장소 루트에서 실행하고, 루트 기준 `docs/capabilities/patent-prior-art-evidence-pack/procedure.md`와 `docs/capabilities/patent-prior-art-evidence-pack/runtime-contract.md`를 먼저 읽습니다.
2. `python3 -m kgov_runtime.capabilities.patent_prior_art_evidence_pack --fixture`로 합성 fixture 계약을 검증합니다. 이는 사용자가 제공한 파일을 읽거나 검증한 결과가 아닙니다.
3. 제공된 로컬 입력은 procedure의 실제 입력 절차와 제한에 따라 별도로 검사합니다. 파일이 없거나 읽을 수 없으면 차단 상태를 보고하고 fixture로 대신 검증했다고 주장하지 않습니다.
4. live 실행은 capability manifest의 credential·proxy·허용 host 경계를 충족할 때만 수행합니다.
5. 신규성·진보성·침해·등록가능성 판단과 출원·심판 제출은 변리사 또는 담당자가 승인
6. fixture 성공, 로컬 입력 검사, URL 도달, live 검증을 서로 다른 증거로 보고합니다.

## 금지

- 이 Skill을 근거로 원본 변경·제출·결재·발송을 자동 수행하지 않습니다.
- 비밀값이나 원문 개인정보를 로그·결과·fixture에 남기지 않습니다.
- 내부 capability를 별도 top-level `skills/` 제품 표면으로 복제하지 않습니다.

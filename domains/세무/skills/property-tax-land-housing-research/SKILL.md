---
name: property-tax-land-housing-research
description: "세무 업무 중 재산세 산정용 토지·주택 공시자료 조회 요청에 사용합니다. 실제 데이터 조회가 차단되어 공식 출처와 담당자가 직접 확인할 기준일·대상 범위를 안내합니다. (read-only)"
metadata:
  domain: "세무"
  capability: "land-housing-geospatial-research"
  runtime_contract: "kgov/land-housing-geospatial-research/v1"
  operation: "kgov/land-housing-geospatial-research/blocked-dataset-query/v1"
  role: "additional"
---

<!-- generated from catalog/domain-skills.json; do not edit -->

# 재산세 토지·주택 조회 차단 안내

- Domain: **세무**
- 내부 capability: `land-housing-geospatial-research`
- 실행 상태: `fixture-verified` / live smoke `not-run`
- 실행 경계: `read-only`
- Reference Skill: 없음

## Runtime binding

- Contract: `kgov/land-housing-geospatial-research/v1`
- Operation: `kgov/land-housing-geospatial-research/blocked-dataset-query/v1`
- Fixed input: `{"argv": ["--fixture"]}`
- Output fields: `manual_review_required`, `contract_id`, `execution_mode`, `status`, `count`, `records`, `source_receipt`

<!-- kgov-runtime-binding:start -->
```json
{
  "binding": {
    "contract_id": "kgov/land-housing-geospatial-research/v1",
    "fixed_input": {
      "argv": [
        "--fixture"
      ]
    },
    "operation": "kgov/land-housing-geospatial-research/blocked-dataset-query/v1"
  },
  "example_result": {
    "contract_id": "kgov/land-housing-geospatial-research/v1",
    "count": 0,
    "execution_mode": "synthetic-fixture",
    "manual_review_required": true,
    "records": [],
    "source_receipt": {
      "endpoint": null,
      "operation_id": "kgov/land-housing-geospatial-research/blocked-dataset-query/v1",
      "policy_id": null
    },
    "status": "live-operation-blocked"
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
  "module": "kgov_runtime.capabilities.land_housing_geospatial_research",
  "network_mode": "blocked",
  "output_schema": {
    "additionalProperties": false,
    "properties": {
      "contract_id": {
        "const": "kgov/land-housing-geospatial-research/v1",
        "type": "string"
      },
      "count": {
        "const": 0,
        "type": "integer"
      },
      "execution_mode": {
        "const": "synthetic-fixture",
        "type": "string"
      },
      "manual_review_required": {
        "const": true,
        "type": "boolean"
      },
      "records": {
        "items": {
          "additionalProperties": false,
          "properties": {},
          "required": [],
          "type": "object"
        },
        "maxItems": 0,
        "type": "array"
      },
      "source_receipt": {
        "additionalProperties": false,
        "properties": {
          "endpoint": {
            "type": "null"
          },
          "operation_id": {
            "const": "kgov/land-housing-geospatial-research/blocked-dataset-query/v1",
            "type": "string"
          },
          "policy_id": {
            "type": "null"
          }
        },
        "required": [
          "operation_id",
          "policy_id",
          "endpoint"
        ],
        "type": "object"
      },
      "status": {
        "const": "live-operation-blocked",
        "type": "string"
      }
    },
    "required": [
      "manual_review_required",
      "contract_id",
      "execution_mode",
      "status",
      "count",
      "records",
      "source_receipt"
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

- exact dataset profile 미선언으로 토지·주택 자료 조회는 차단되며 빈 fixture records는 실제 검색 0건이 아님
- 재산세 기초자료·공시값·권리관계는 담당기관 수동 확인으로 이관하고 등기발급·청약·계약·감정평가를 자동 수행하지 않음

## 절차

1. 전체 저장소 checkout이 필요합니다. Skill 디렉터리만 복사해서 실행하지 않습니다. 클라이언트와 모든 명령은 `kgov_runtime/`, `docs/`, `tests/`가 있는 저장소 루트에서 실행하고, 루트 기준 `docs/capabilities/land-housing-geospatial-research/procedure.md`와 `docs/capabilities/land-housing-geospatial-research/runtime-contract.md`를 먼저 읽습니다.
2. `python3 -m kgov_runtime.capabilities.land_housing_geospatial_research --fixture`로 합성 fixture 계약을 검증합니다. 이는 사용자가 제공한 파일을 읽거나 검증한 결과가 아닙니다.
3. 제공된 로컬 입력은 procedure의 실제 입력 절차와 제한에 따라 별도로 검사합니다. 파일이 없거나 읽을 수 없으면 차단 상태를 보고하고 fixture로 대신 검증했다고 주장하지 않습니다.
4. live 실행은 capability manifest의 credential·proxy·허용 host 경계를 충족할 때만 수행합니다.
5. 등기발급·청약·계약·감정평가는 수동 전환
6. fixture 성공, 로컬 입력 검사, URL 도달, live 검증을 서로 다른 증거로 보고합니다.

## 금지

- 이 Skill을 근거로 원본 변경·제출·결재·발송을 자동 수행하지 않습니다.
- 비밀값이나 원문 개인정보를 로그·결과·fixture에 남기지 않습니다.
- 내부 capability를 별도 top-level `skills/` 제품 표면으로 복제하지 않습니다.

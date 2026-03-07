# Ontology MVP

팔란티어(Palantir) Foundry의 **온톨로지(Ontology)** 개념을 MVP 수준으로 재현한 프로젝트.
도메인은 **카페 주문 관리**로 고정한다.

레이어 분리(Semantic / Kinetic), Function-backed Action 패턴, OAG(Ontology-Augmented Generation) 등
핵심 **아키텍처 구조는 domain-agnostic**하게 설계되었다.
단, MVP 범위 내에서 구현 코드(모델·Function·Action) 자체는 카페 도메인에 하드코딩되어 있다.
실제 팔란티어 Foundry는 Object Type과 Link Type을 선언(no-code)만으로 등록하면
범용 엔진이 어떤 도메인이든 동일하게 처리하지만, 이 부분은 MVP에서 의도적으로 생략했다.

---

## 핵심 개념

팔란티어 온톨로지는 두 개의 레이어로 구성된다.

### Semantic Layer — "비즈니스가 무엇으로 이루어져 있는가"

- **Object Type** : 비즈니스 엔티티의 타입 정의 (Menu, Customer, Barista, Order)
- **Link Type** : 두 Object Type 사이의 관계 + 각 타입의 역할(Role) 정의

| Link Type     | Object Type A (Role)  | Object Type B (Role)   | 설명                     |
| ------------- | --------------------- | ---------------------- | ------------------------ |
| `places`      | Customer (Orderer)    | Order (PlacedOrder)    | 고객이 주문을 생성       |
| `contains`    | Order (Container)     | Menu (Item)            | 주문에 메뉴가 포함       |
| `assigned_to` | Order (Assignment)    | Barista (Assignee)     | 주문이 바리스타에게 배정 |

### Kinetic Layer — "비즈니스가 어떻게 움직이는가"

- **Function** : 순수 함수. Object를 입력받아 계산/판단하고 결과를 반환. 사이드 이펙트 없음
- **Action** : 사이드 이펙트를 동반하는 실행 단위. Object 상태 변경, 외부 호출 등
  - Action 안에서 Function을 호출하는 **Function-backed Action** 패턴 사용

---

## 기술 스택

| 역할        | 선택                                          |
| ----------- | --------------------------------------------- |
| API 서버    | FastAPI 0.115 (Python 3.11+)                  |
| DB          | PostgreSQL 16 (Docker)                        |
| ORM         | SQLAlchemy 2.0 (async)                        |
| LLM         | OpenAI / Anthropic (환경변수로 전환)          |
| UI          | Streamlit                                     |
| 패키지 관리 | uv                                            |

---

## 실행 방법

### 사전 요구사항

- Docker Desktop
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (`pip install uv`)

### 1. 저장소 클론 및 의존성 설치

```bash
git clone <repo-url>
cd ontology-mvp
uv sync
```

### 2. 환경변수 설정

```bash
cp .env.example .env
# .env 파일을 열어 API 키 입력
```

### 3. PostgreSQL 시작

```bash
docker compose up -d
```

> 로컬 5432 포트 충돌 방지를 위해 Docker는 **5433** 포트를 사용한다.

### 4. 샘플 데이터 삽입

```bash
uv run python -m db.seed
```

### 5. API 서버 시작

```bash
uv run uvicorn api.main:app --reload
```

서버 실행 후 http://localhost:8000/docs 에서 Swagger UI 확인 가능.

---

## 프로젝트 구조

```
ontology-mvp/
├── ontology/
│   ├── models/          # Object Type 정의 (SQLAlchemy)
│   ├── functions/       # Function 구현 (순수 로직)
│   └── actions/         # Action 구현 (사이드 이펙트)
├── llm/                 # LLM 추상화 레이어 (OAG 패턴)
├── api/
│   ├── routes/          # FastAPI 라우터
│   └── schemas/         # Pydantic 스키마
├── db/
│   ├── session.py       # 비동기 DB 세션
│   └── seed.py          # 샘플 데이터
└── ui/                  # Streamlit UI
```

---

## 구현 단계

- [x] 1단계: 환경 세팅 + DB 스키마 + seed 데이터
- [x] 2단계: Object CRUD API
- [ ] 3단계: Function 구현 (순수 로직)
- [ ] 4단계: Action 구현 + Function-backed Action
- [ ] 5단계: LLM 추상화 레이어 + OAG Tool calling
- [ ] 6단계: Streamlit UI

---

## 참고 문서

- [Palantir Ontology Core Concepts](https://www.palantir.com/docs/foundry/ontology/core-concepts/)
- [Object & Link Types](https://www.palantir.com/docs/foundry/object-link-types/object-types-overview/)
- [Action Types Overview](https://www.palantir.com/docs/foundry/action-types/overview/)
- [Function-backed Actions](https://www.palantir.com/docs/foundry/action-types/function-actions-overview/)

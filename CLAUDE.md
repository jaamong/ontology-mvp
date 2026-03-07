# CLAUDE.md — Palantir-inspired Ontology MVP

## 프로젝트 개요

팔란티어(Palantir) Foundry의 핵심 개념인 **온톨로지(Ontology)**를 MVP 수준으로 재현하는 프로젝트.
도메인은 **카페 주문 관리**로 고정하되, 내부 구조는 domain-agnostic하게 설계한다.

---

## 핵심 개념 (구현의 기준점)

팔란티어 온톨로지는 두 개의 레이어로 구성된다.

### Semantic Layer — "비즈니스가 무엇으로 이루어져 있는가"

- **Object** : 비즈니스 엔티티의 단일 인스턴스 (예: 특정 주문 1건)
- **Object Type** : Object의 타입 정의 (예: Order, Menu, Barista, Customer)
- **Property** : Object가 가진 속성 (예: Order의 status, created_at)
- **Link** : 두 Object 사이의 단일 관계 인스턴스
- **Link Type** : 두 Object Type 사이의 관계 + 각 타입의 역할(Role) 정의
  - 예: `Order → Menu` 관계에서 Order는 "Purchaser", Menu는 "Item" 역할

### Kinetic Layer — "비즈니스가 어떻게 움직이는가"

- **Function** : 순수 함수. Object를 입력받아 계산/판단/변환하고 결과를 반환. 사이드 이펙트 없음
- **Action** : 사이드 이펙트를 동반하는 실행 단위. Object 상태 변경, 외부 호출 등
  - Action 안에서 Function을 호출할 수 있음 → **Function-backed Action** 패턴
  - 실제 팔란티어에서는 Action에 거버넌스(권한, 감사 로그)가 내장되지만, MVP에서는 생략

### LLM 연동 — OAG(Ontology-Augmented Generation)

- 일반 RAG와 달리 텍스트 청크가 아닌 **온톨로지 Object 자체를 LLM 컨텍스트에 주입**
- LLM의 non-deterministic한 특성을 온톨로지(deterministic한 비즈니스 컨텍스트)로 제어
- LLM은 Tool calling을 통해 Object 조회 / Action 실행을 도구로 사용

---

## 도메인 모델 (카페 주문 관리)

### Object Types

| Object Type | 주요 Properties                                     | 설명           |
| ----------- | --------------------------------------------------- | -------------- |
| `Menu`      | id, name, price, category, is_available             | 음료/푸드 메뉴 |
| `Customer`  | id, name, grade                                     | 고객           |
| `Barista`   | id, name, is_available                              | 바리스타       |
| `Order`     | id, status, total_price, created_at, priority_score | 주문           |

### Link Types

| Link Type     | Object Type A (Role) | Object Type B (Role) | 설명                     |
| ------------- | -------------------- | -------------------- | ------------------------ |
| `places`      | Customer (Orderer)   | Order (PlacedOrder)  | 고객이 주문을 생성       |
| `contains`    | Order (Container)    | Menu (Item)          | 주문에 메뉴가 포함       |
| `assigned_to` | Order (Assignment)   | Barista (Assignee)   | 주문이 바리스타에게 배정 |

### Functions (순수 로직)

| Function                   | 입력  | 출력          | 설명                                                         |
| -------------------------- | ----- | ------------- | ------------------------------------------------------------ |
| `calculate_priority_score` | Order | float         | 대기시간, 고객 등급, 메뉴 복잡도를 종합해 우선순위 점수 계산 |
| `get_available_baristas`   | -     | List[Barista] | 현재 가용 가능한 바리스타 목록 반환                          |
| `get_risky_orders`         | -     | List[Order]   | 대기 시간이 임계값을 초과한 주문 목록 반환                   |

### Actions (사이드 이펙트)

| Action           | 내부 동작                                                   | 설명               |
| ---------------- | ----------------------------------------------------------- | ------------------ |
| `approve_order`  | Order.status → "approved"                                   | 주문 승인          |
| `assign_barista` | Function-backed: `get_available_baristas` 호출 후 Link 생성 | 바리스타 자동 배정 |
| `complete_order` | Order.status → "completed"                                  | 주문 완료 처리     |
| `cancel_order`   | Order.status → "cancelled"                                  | 주문 취소          |

---

## 기술 스택

| 역할        | 선택                                          | 비고              |
| ----------- | --------------------------------------------- | ----------------- |
| API 서버    | FastAPI (Python 3.11+)                        |                   |
| DB          | PostgreSQL                                    | Docker로 실행     |
| ORM         | SQLAlchemy 2.0                                | async 지원        |
| LLM 연동    | 추상화 레이어로 OpenAI / Anthropic 둘 다 지원 | 환경변수로 전환   |
| UI          | Streamlit                                     | 빠른 프로토타이핑 |
| 패키지 관리 | uv                                            | pip 대체, 빠름    |

### LLM 추상화 구조

```python
# llm/base.py
class BaseLLMClient(ABC):
    @abstractmethod
    def chat(self, messages: list, tools: list = None) -> str: ...

# llm/openai_client.py
class OpenAIClient(BaseLLMClient): ...

# llm/anthropic_client.py
class AnthropicClient(BaseLLMClient): ...
```

환경변수 `LLM_PROVIDER=openai` 또는 `LLM_PROVIDER=anthropic` 으로 전환.

---

## 프로젝트 구조

```
ontology-mvp/
├── CLAUDE.md
├── .env.example
├── docker-compose.yml          # PostgreSQL
├── pyproject.toml              # uv 패키지 관리
│
├── ontology/                   # 핵심 온톨로지 레이어
│   ├── models/                 # Object Type 정의 (SQLAlchemy models)
│   │   ├── base.py             # OntologyObject 추상 베이스
│   │   ├── menu.py
│   │   ├── customer.py
│   │   ├── barista.py
│   │   └── order.py
│   ├── links/                  # Link Type 정의
│   │   └── link_registry.py
│   ├── functions/              # Function 구현 (순수 로직)
│   │   └── order_functions.py
│   └── actions/                # Action 구현 (사이드 이펙트)
│       └── order_actions.py
│
├── llm/                        # LLM 추상화 레이어
│   ├── base.py
│   ├── openai_client.py
│   ├── anthropic_client.py
│   └── oag_engine.py           # OAG 패턴 구현 (Tool calling)
│
├── api/                        # FastAPI 라우터
│   ├── main.py
│   ├── routes/
│   │   ├── objects.py          # Object CRUD
│   │   ├── actions.py          # Action 실행
│   │   └── chat.py             # LLM 채팅 인터페이스
│   └── schemas/                # Pydantic 스키마
│
├── db/
│   ├── session.py
│   └── seed.py                 # 샘플 데이터
│
└── ui/
    └── app.py                  # Streamlit UI
```

---

## 구현 순서 (최단 기간 기준)

```
1단계 (1~2일) : 환경 세팅 + DB 스키마 + seed 데이터
2단계 (1~2일) : Object CRUD API (FastAPI + SQLAlchemy)
3단계 (1일)  : Function 구현 (순수 로직)
4단계 (1~2일) : Action 구현 + Function-backed Action 연결
5단계 (1~2일) : LLM 추상화 레이어 + OAG Tool calling 구현
6단계 (1일)  : Streamlit UI 연결
```

---

## MVP Expected Output

### UI 구성 (Streamlit)

1. **온톨로지 뷰어** — Objects(Menu/Customer/Barista/Order) 테이블 + Link 관계 시각화
2. **LLM 채팅 인터페이스** — 자연어 질의 → 온톨로지 조회/Action 실행

### Input / Output 예시

| 사용자 입력                   | 기대 출력                                                |
| ----------------------------- | -------------------------------------------------------- |
| "지금 대기 중인 주문 보여줘"  | status="pending"인 Order 목록                            |
| "가장 위험한 주문은?"         | `get_risky_orders` Function 실행 결과 + LLM 요약         |
| "주문 #3 승인해줘"            | `approve_order` Action 실행 → "주문 #3이 승인되었습니다" |
| "지금 가능한 바리스타 있어?"  | `get_available_baristas` Function 실행 결과              |
| "주문 #5에 바리스타 배정해줘" | `assign_barista` Action 실행 → Link 생성 → 결과 반환     |

---

## MVP에서 의도적으로 생략한 것 (2편 글감)

- 거버넌스 / 권한 관리 / 감사 로그 (Action에 내장되어야 하지만 생략)
- Interface (Object Type polymorphism) → 단순 추상 베이스 클래스로 근사
- 실시간 스트리밍 데이터 연동 → 정적 seed 데이터로 대체
- No-code Rule 기반 Action → 모든 Action을 코드로 명시적 작성
- 범용 엔진 (팔란티어는 어떤 도메인이든 선언만으로 동작하지만, MVP는 카페 도메인 하드코딩)

---

## 환경변수 (.env)

```
# DB
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/ontology_mvp

# LLM
LLM_PROVIDER=anthropic          # openai 또는 anthropic
ANTHROPIC_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
```

---

## 참고 문서

- [Palantir Ontology Core Concepts](https://www.palantir.com/docs/foundry/ontology/core-concepts/)
- [Object & Link Types](https://www.palantir.com/docs/foundry/object-link-types/object-types-overview/)
- [Action Types Overview](https://www.palantir.com/docs/foundry/action-types/overview/)
- [Function-backed Actions](https://www.palantir.com/docs/foundry/action-types/function-actions-overview/)
- [AIP Logic Overview](https://www.palantir.com/docs/foundry/logic/overview/)

---

## 2편 블로그에 담을 고찰 목록 (구현 완료 후 작성)

1. Link Type과 Role의 구분 — Object Type은 하나인데 관계에 따라 역할이 달라지는 구조
2. Function vs Action — 순수 함수 vs 사이드 이펙트, Function-backed Action 패턴
3. Action의 no-code 방식 — 팔란티어가 범용 엔진을 숨겨둔 구조 (Supabase/CMS/AWS Policy와의 유사성)
4. MVP에서 포기한 것들 — 팔란티어가 진짜로 해결한 문제들

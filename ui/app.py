"""Streamlit UI — 온톨로지 뷰어 + LLM 채팅 인터페이스."""
import json

import requests
import streamlit as st

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="Ontology MVP", page_icon="☕", layout="wide")

# ── 사이드바 ──────────────────────────────────────────────────────────────────

page = st.sidebar.radio(
    "페이지",
    ["온톨로지 뷰어", "LLM 채팅"],
    index=0,
)

st.sidebar.divider()
st.sidebar.caption("Palantir-inspired Ontology MVP")
st.sidebar.caption("카페 주문 관리 도메인")


# ── 공통 헬퍼 ─────────────────────────────────────────────────────────────────

def api_get(path: str, params: dict | None = None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("API 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인하세요.")
        return None
    except Exception as e:
        st.error(f"API 오류: {e}")
        return None


def api_post(path: str, body: dict):
    try:
        r = requests.post(f"{API_BASE}{path}", json=body, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("API 서버에 연결할 수 없습니다.")
        return None
    except Exception as e:
        st.error(f"API 오류: {e}")
        return None


# ── 페이지 1: 온톨로지 뷰어 ───────────────────────────────────────────────────

def render_viewer():
    st.title("☕ 온톨로지 뷰어")
    st.caption("Object Type 별 현재 상태를 확인합니다.")

    tab_order, tab_menu, tab_customer, tab_barista = st.tabs(
        ["주문 (Order)", "메뉴 (Menu)", "고객 (Customer)", "바리스타 (Barista)"]
    )

    # ── Order 탭
    with tab_order:
        st.subheader("주문 목록")

        col_filter, col_refresh = st.columns([3, 1])
        with col_filter:
            status_filter = st.selectbox(
                "상태 필터",
                ["전체", "pending", "approved", "completed", "cancelled"],
                key="order_status_filter",
            )
        with col_refresh:
            st.write("")
            refresh = st.button("새로고침", key="refresh_orders")

        params = {}
        if status_filter != "전체":
            params["status"] = status_filter

        orders = api_get("/api/objects/orders", params=params)
        if orders is None:
            return

        if not orders:
            st.info("해당하는 주문이 없습니다.")
        else:
            # 요약 테이블
            rows = []
            for o in orders:
                rows.append({
                    "ID": o["id"],
                    "상태": o["status"],
                    "총액(원)": f"{o['total_price']:,}",
                    "우선순위점수": round(o["priority_score"], 2) if o.get("priority_score") else "-",
                    "생성일시": o["created_at"][:19].replace("T", " "),
                })
            st.dataframe(rows, width='stretch', hide_index=True)

            # 상세 조회
            st.divider()
            st.subheader("주문 상세")
            order_ids = [o["id"] for o in orders]
            selected_id = st.selectbox(
                "주문 ID 선택", order_ids, key="order_detail_select")

            if selected_id:
                detail = api_get(f"/api/objects/orders/{selected_id}")
                if detail:
                    col_info, col_items = st.columns(2)
                    with col_info:
                        st.markdown("**기본 정보**")
                        st.json({
                            "id": detail["id"],
                            "status": detail["status"],
                            "total_price": detail["total_price"],
                            "priority_score": detail.get("priority_score"),
                            "created_at": detail["created_at"],
                        })
                        st.markdown("**고객 (places Link)**")
                        if detail.get("customer"):
                            st.json(detail["customer"])
                        st.markdown("**바리스타 (assigned_to Link)**")
                        if detail.get("barista"):
                            st.json(detail["barista"])
                        else:
                            st.caption("미배정")
                    with col_items:
                        st.markdown("**메뉴 (contains Link)**")
                        if detail.get("menu_links"):
                            menu_rows = [
                                {
                                    "메뉴명": link["menu"]["name"],
                                    "가격": f"{link['menu']['price']:,}원",
                                    "수량": link["quantity"],
                                }
                                for link in detail["menu_links"]
                            ]
                            st.dataframe(
                                menu_rows, width='stretch', hide_index=True)
                        else:
                            st.caption("메뉴 없음")

                    # Action 버튼
                    st.divider()
                    st.markdown("**Action 실행**")
                    col_a, col_b, col_c, col_d = st.columns(4)
                    with col_a:
                        if st.button("승인", key=f"approve_{selected_id}", type="primary"):
                            result = api_post(
                                f"/api/actions/orders/{selected_id}/approve", {})
                            if result:
                                st.success(
                                    f"주문 #{selected_id} 승인 완료 → {result['status']}")
                                st.rerun()
                    with col_b:
                        if st.button("완료", key=f"complete_{selected_id}"):
                            result = api_post(
                                f"/api/actions/orders/{selected_id}/complete", {})
                            if result:
                                st.success(
                                    f"주문 #{selected_id} 완료 처리 → {result['status']}")
                                st.rerun()
                    with col_c:
                        if st.button("취소", key=f"cancel_{selected_id}"):
                            result = api_post(
                                f"/api/actions/orders/{selected_id}/cancel", {})
                            if result:
                                st.warning(
                                    f"주문 #{selected_id} 취소 → {result['status']}")
                                st.rerun()
                    with col_d:
                        if st.button("바리스타 배정", key=f"assign_{selected_id}"):
                            result = api_post(
                                f"/api/actions/orders/{selected_id}/assign-barista", {})
                            if result:
                                barista_name = result.get("barista", {}).get(
                                    "name", "?") if result.get("barista") else "?"
                                st.success(
                                    f"주문 #{selected_id} → {barista_name} 배정 완료")
                                st.rerun()

    # ── Menu 탭
    with tab_menu:
        st.subheader("메뉴 목록")
        menus = api_get("/api/objects/menus")
        if menus:
            rows = [
                {
                    "ID": m["id"],
                    "이름": m["name"],
                    "가격(원)": f"{m['price']:,}",
                    "카테고리": m["category"],
                    "판매중": "✅" if m["is_available"] else "❌",
                }
                for m in menus
            ]
            st.dataframe(rows, width='stretch', hide_index=True)

    # ── Customer 탭
    with tab_customer:
        st.subheader("고객 목록")
        customers = api_get("/api/objects/customers")
        if customers:
            rows = [
                {
                    "ID": c["id"],
                    "이름": c["name"],
                    "등급": c["grade"],
                }
                for c in customers
            ]
            st.dataframe(rows, width='stretch', hide_index=True)

    # ── Barista 탭
    with tab_barista:
        st.subheader("바리스타 목록")
        baristas = api_get("/api/objects/baristas")
        if baristas:
            rows = [
                {
                    "ID": b["id"],
                    "이름": b["name"],
                    "가용": "✅" if b["is_available"] else "❌",
                }
                for b in baristas
            ]
            st.dataframe(rows, width='stretch', hide_index=True)


# ── 페이지 2: LLM 채팅 ────────────────────────────────────────────────────────

def render_chat():
    st.title("💬 LLM 채팅")
    st.caption("자연어로 질문하거나 Action을 요청하세요. (OAG — Ontology-Augmented Generation)")

    # 세션 상태 초기화
    if "messages" not in st.session_state:
        st.session_state.messages = []   # UI 표시용
    if "api_history" not in st.session_state:
        st.session_state.api_history = []  # API 전송용 (Anthropic messages 포맷)

    # 대화 초기화 버튼
    if st.button("대화 초기화"):
        st.session_state.messages = []
        st.session_state.api_history = []
        st.rerun()

    # 기존 대화 렌더링
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("tool_calls"):
                with st.expander(f"Tool 실행 내역 ({len(msg['tool_calls'])}회)"):
                    for tc in msg["tool_calls"]:
                        st.markdown(f"**`{tc['name']}`**")
                        st.markdown(
                            f"인자: `{json.dumps(tc.get('arguments', {}), ensure_ascii=False)}`")
                        try:
                            result_data = json.loads(tc.get("result", "{}"))
                            st.json(result_data)
                        except Exception:
                            st.code(tc.get("result", ""))

    # 입력
    user_input = st.chat_input("질문을 입력하세요 (예: 대기 중인 주문 보여줘)")
    if not user_input:
        return

    # 사용자 메시지 표시
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # API 호출
    with st.chat_message("assistant"):
        with st.spinner("생각 중..."):
            result = api_post(
                "/api/chat",
                {
                    "message": user_input,
                    "history": st.session_state.api_history,
                },
            )

        if result is None:
            return

        response_text = result.get("response", "")
        tool_calls = result.get("tool_calls", [])

        st.markdown(response_text)

        if tool_calls:
            with st.expander(f"Tool 실행 내역 ({len(tool_calls)}회)"):
                for tc in tool_calls:
                    st.markdown(f"**`{tc['name']}`**")
                    st.markdown(
                        f"인자: `{json.dumps(tc.get('arguments', {}), ensure_ascii=False)}`")
                    try:
                        result_data = json.loads(tc.get("result", "{}"))
                        st.json(result_data)
                    except Exception:
                        st.code(tc.get("result", ""))

    # 상태 업데이트
    st.session_state.messages.append({
        "role": "assistant",
        "content": response_text,
        "tool_calls": tool_calls,
    })

    # API history 업데이트 (다음 턴에 전달할 멀티턴 이력)
    st.session_state.api_history.append(
        {"role": "user", "content": user_input})
    st.session_state.api_history.append(
        {"role": "assistant", "content": response_text})


# ── 라우팅 ────────────────────────────────────────────────────────────────────

if page == "온톨로지 뷰어":
    render_viewer()
else:
    render_chat()

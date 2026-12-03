import streamlit as st
import requests
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="지하철 시간표 및 경로 찾기", layout="wide")

# API 엔드포인트 설정
SCHEDULE_URL = "http://apis.data.go.kr/B553766/smt-schedule/schedule"
ROUTE_URL = "http://apis.data.go.kr/B553766/smt-path/path"

WEEK_OPTIONS = {
    "평일": "DAY",
    "토요일": "SAT",
    "일요일/공휴일": "END"
}

# Secrets에서 인증키 불러오기
subway_key = st.secrets.get("seoul_subway", st.secrets.get("seoul_route", ""))
route_key = st.secrets.get("seoul_route", "")


def fetch_timetable(line_nm, station_nm, wknd_se, upbdnb_se, service_key):
    params = {
        "serviceKey": service_key,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "tmprTmtblYn": "N",
        "lineNm": line_nm,
        "stnNm": station_nm,
        "wkndSe": wknd_se,
        "upbdnbSe": upbdnb_se,
    }
    res = requests.get(SCHEDULE_URL, params=params, timeout=10)
    res.raise_for_status()
    raw_data = res.json()

    items = (
        raw_data.get("response", {})
        .get("body", {})
        .get("items", {})
        .get("item", [])
    )
    if isinstance(items, dict):
        items = [items]
    return raw_data, items


def build_timetable_dataframe(records):
    if not records:
        return pd.DataFrame()

    rows = []
    for item in records:
        # 응답 필드명 유연하게 매핑
        time_val = (
            item.get("trainDptreTm")
            or item.get("trainArvlTm")
            or item.get("dptreTm")
            or item.get("arvlTm")
            or ""
        )
        if not time_val:
            continue

        # HHMMSS 형태인 경우 HH:MM:SS로 변환
        time_str = str(time_val).strip()
        if len(time_str) == 6 and time_str.isdigit():
            time_str = f"{time_str[:2]}:{time_str[2:4]}:{time_str[4:6]}"
        elif len(time_str) == 4 and time_str.isdigit():
            time_str = f"{time_str[:2]}:{time_str[2:4]}"

        rows.append({
            "시간": time_str,
            "열차번호": item.get("trainNo", "-"),
            "출발역": item.get("dptreStnNm", item.get("orgnStnNm", "-")),
            "도착역": item.get("arvlStnNm", item.get("destStnNm", "-")),
            "호선": item.get("lineNm", "-"),
            "방향": item.get("upbdnbSe", "-"),
        })

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(by="시간").reset_index(drop=True)
    return df


def route_request(origin, destination, route_dt, route_type, service_key):
    search_type_map = {
        "duration": "DURATION",
        "distance": "DISTANCE",
        "transfer": "TRANSFER"
    }
    params = {
        "serviceKey": service_key,
        "dataType": "JSON",
        "dptreStnNm": origin,
        "arvlStnNm": destination,
        "searchDt": route_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "searchType": search_type_map.get(route_type, "DURATION"),
    }
    res = requests.get(ROUTE_URL, params=params, timeout=10)
    res.raise_for_status()
    return res.json()


def show_route_result(label, result):
    body = result.get("response", {}).get("body", {})
    if not body:
        st.warning("경로 데이터를 찾을 수 없습니다.")
        st.json(result)
        return

    total_time = body.get("totalreqHr") or body.get("totalTime")
    total_dist = body.get("totalDstc") or body.get("totalDistance")
    transfer_cnt = body.get("trsitNmtm") or body.get("transferCount")

    if total_time is not None:
        st.metric("소요 시간", f"{total_time}분" if str(total_time).isdigit() else str(total_time))
    if total_dist is not None:
        st.write(f"**총 거리:** {total_dist}m")
    if transfer_cnt is not None:
        st.write(f"**환승 횟수:** {transfer_cnt}회")

    with st.expander("상세 경로 원본 데이터 보기"):
        st.json(body)


# ---------------------------------------------------------
# 메인 UI 구성
# ---------------------------------------------------------
st.title("🚇 서울 지하철 시간표 및 경로 조회")

tab1, tab2 = st.tabs(["열차 시간표 조회", "경로 찾기"])

# ---------------------------------------------------------
# 탭 1: 열차 시간표 조회
# ---------------------------------------------------------
with tab1:
    st.header("열차 시간표 조회")

    col1, col2 = st.columns(2)
    with col1:
        selected_line = st.selectbox(
            "호선 선택",
            ["1호선", "2호선", "3호선", "4호선", "5호선", "6호선", "7호선", "8호선", "9호선"],
            key="timetable_line"
        )
        selected_station = st.text_input("역명 입력", placeholder="예: 서울역, 강남", key="timetable_station").strip()

    with col2:
        selected_week_label = st.selectbox("요일 구분", list(WEEK_OPTIONS.keys()), key="timetable_week")
        selected_direction = st.selectbox("상/하행 구분", ["상행", "하행", "내선", "외선"], key="timetable_dir")

    if st.button("시간표 조회하기", type="primary", key="search_timetable"):
        if not subway_key:
            st.error("인증키를 Streamlit Secrets에 등록하세요.")
        elif not selected_station:
            st.warning("역명을 입력해 주세요.")
        else:
            with st.spinner("시간표 데이터를 불러오는 중..."):
                try:
                    raw_data, records = fetch_timetable(
                        selected_line,
                        selected_station,
                        WEEK_OPTIONS[selected_week_label],
                        selected_direction,
                        subway_key
                    )
                    df = build_timetable_dataframe(records)

                    if df.empty:
                        st.warning("조회된 시간표가 없거나 응답의 시간 필드명을 확인할 수 없습니다.")
                        st.write("API 원본 응답")
                        st.json(raw_data)
                    else:
                        st.success(f"총 {len(df):,}개의 시간표 정보를 찾았습니다.")
                        st.subheader("시간대별 시간표")
                        df["시간대"] = df["시간"].astype(str).str.slice(0, 2) + "시"
                        for hour, group in df.groupby("시간대", sort=True):
                            with st.expander(hour, expanded=False):
                                st.dataframe(
                                    group[["시간", "열차번호", "출발역", "도착역"]],
                                    use_container_width=True,
                                    hide_index=True
                                )

                        st.subheader("전체 시간순 목록")
                        st.dataframe(
                            df[["시간", "열차번호", "출발역", "도착역", "호선", "방향"]],
                            use_container_width=True,
                            hide_index=True
                        )
                except requests.exceptions.HTTPError as e:
                    st.error(f"HTTP 오류: {e}")
                    st.caption("호출 주소 또는 API 이용 권한을 확인하세요.")
                except Exception as e:
                    st.error(f"시간표 조회 중 오류가 발생했습니다: {e}")
                    st.info(
                        "공공데이터포털의 열차시간표 상세기능 URL과 응답 필드명이 "
                        "현재 코드의 기본 가정과 다를 수 있습니다. 아래 API 명세의 호출 URL을 확인해 주세요."
                    )

    with st.expander("시간표 API 설정 확인"):
        st.code(SCHEDULE_URL)
        st.write("필수 요청 항목: tmprTmtblYn=N, upbdnbSe, wkndSe, lineNm")
        st.write("공식 명세: https://www.data.go.kr/data/15143847/openapi.do")


# ---------------------------------------------------------
# 탭 2: 경로 찾기
# ---------------------------------------------------------
with tab2:
    st.header("지하철 경로 찾기")
    st.write("최소 시간, 최단 거리, 최소 환승 경로를 각각 조회합니다.")

    now = datetime.now()
    c1, c2 = st.columns(2)
    with c1:
        origin = st.text_input("출발역", placeholder="예: 신도림", key="route_origin").strip()
    with c2:
        destination = st.text_input("도착역", placeholder="예: 서울역", key="route_destination").strip()

    c3, c4 = st.columns(2)
    with c3:
        selected_date = st.date_input("출발 날짜", value=now.date(), key="route_date")
    with c4:
        selected_time = st.time_input(
            "출발 시간",
            value=now.time().replace(second=0, microsecond=0),
            key="route_time"
        )

    route_dt = datetime.combine(selected_date, selected_time)
    st.caption(f"검색 기준: {route_dt.strftime('%Y년 %m월 %d일 %H:%M')}")

    if st.button("3가지 경로 비교하기", type="primary", key="search_routes"):
        if not route_key:
            st.error("seoul_route 인증키를 Secrets에 등록하세요.")
        elif not origin or not destination:
            st.warning("출발역과 도착역을 모두 입력해 주세요.")
        elif origin == destination:
            st.warning("출발역과 도착역을 서로 다르게 선택해 주세요.")
        else:
            route_types = [
                ("최소 시간 경로", "duration"),
                ("최단 거리 경로", "distance"),
                ("최소 환승 경로", "transfer"),
            ]
            cols = st.columns(3)
            for col, (label, route_type) in zip(cols, route_types):
                with col:
                    with st.spinner(f"{label} 검색 중..."):
                        try:
                            result = route_request(
                                origin, destination, route_dt, route_type, route_key
                            )
                            st.success(label)
                            show_route_result(label, result)
                        except Exception as e:
                            st.error(f"{label} 조회 실패: {e}")

    with st.expander("경로 API 설정 확인"):
        st.code(ROUTE_URL)
        st.write("공식 명세: https://www.data.go.kr/data/15143842/openapi.do")

st.divider()
st.caption(
    "안내: API에서 제공하는 데이터 범위와 갱신 시점에 따라 조회 결과가 달라질 수 있습니다. "
    "시간표는 실제 운행 상황과 차이가 있을 수 있습니다."
)

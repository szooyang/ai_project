import streamlit as st
import requests
from datetime import datetime
from urllib.parse import unquote

st.set_page_config(page_title="지하철 최단거리 찾기", layout="centered")

ROUTE_URL = "https://apis.data.go.kr/B553766/path2/getShtrmPath2"
route_key = st.secrets.get("seoul_route", "")


def clean_station_name(name):
    name = name.strip()
    if name != "서울역" and name.endswith("역"):
        return name[:-1]
    return name


def call_path_api(origin, destination, dt_str, service_key):
    params = {
        "serviceKey": unquote(service_key),
        "dataType": "JSON",
        "dptreStn": clean_station_name(origin),
        "arvlStn": clean_station_name(destination),
        "searchDt": dt_str,
        "searchType": "distance",
    }
    res = requests.get(ROUTE_URL, params=params, timeout=10)
    if not res.ok:
        safe_text = res.text.replace(service_key, "***").replace(unquote(service_key), "***")
        raise Exception(f"HTTP {res.status_code} 오류 | 서버 응답: {safe_text}")
    return res.json()


def get_shortest_route(origin, destination, service_key):
    now = datetime.now()
    # 1순위: 실제 현재 날짜 및 시간으로 요청
    current_dt_str = now.strftime("%Y-%m-%d %H:%M:%S")
    data = call_path_api(origin, destination, current_dt_str, service_key)

    header = data.get("header") or data.get("response", {}).get("header", {})
    # 만약 API 서버가 현재 연도(2026)를 지원하지 않아 99 에러를 내면, 현재 시각(시:분:초)은 유지하고 연도만 보정해 재요청
    if header.get("resultCode") == "99":
        fallback_dt_str = now.replace(year=2025).strftime("%Y-%m-%d %H:%M:%S")
        data = call_path_api(origin, destination, fallback_dt_str, service_key)
        return data, fallback_dt_str

    return data, current_dt_str


# ---------------------------------------------------------
# 화면 UI
# ---------------------------------------------------------
st.title("🚇 지하철 최단거리 경로 찾기")

col1, col2 = st.columns(2)
with col1:
    origin = st.text_input("출발역", value="신도림")
with col2:
    destination = st.text_input("도착역", value="서울역")

if st.button("최단거리 조회", type="primary", use_container_width=True):
    if not route_key:
        st.error("Streamlit Secrets에 'seoul_route' 인증키를 등록해 주세요.")
    elif not origin.strip() or not destination.strip():
        st.warning("출발역과 도착역을 모두 입력해 주세요.")
    elif clean_station_name(origin) == clean_station_name(destination):
        st.warning("출발역과 도착역을 다르게 입력해 주세요.")
    else:
        with st.spinner("실시간 최단거리 경로를 계산 중입니다..."):
            try:
                data, used_dt = get_shortest_route(origin, destination, route_key)
                header = data.get("header") or data.get("response", {}).get("header", {})
                body = data.get("body") or data.get("response", {}).get("body")

                if header.get("resultCode") != "00" or not body:
                    st.error(f"조회 실패: {header.get('resultMsg', '경로를 찾을 수 없습니다.')}")
                    st.json(data)
                else:
                    total_dist = body.get("totalDstc", 0)
                    total_sec = body.get("totalReqHr", 0)
                    total_fee = body.get("totalCardCrg", 0)
                    transfer_cnt = body.get("trsitNmtm", 0)
                    transfer_stations = body.get("trfstnNms", [])
                    paths = body.get("paths", [])

                    if total_dist == 0 and not paths:
                        st.warning("조회된 경로 데이터가 없습니다. 역 이름을 확인해 주세요.")
                    else:
                        st.success(f"**{clean_station_name(origin)}** → **{clean_station_name(destination)}** 최단거리 결과 (기준 시각: `{used_dt}`)")

                        if isinstance(total_sec, (int, float)) and total_sec >= 60:
                            mins, secs = divmod(int(total_sec), 60)
                            time_text = f"{mins}분 {secs}초" if secs else f"{mins}분"
                        else:
                            time_text = f"{total_sec}분"

                        if isinstance(total_dist, (int, float)) and total_dist >= 1000:
                            dist_text = f"{total_dist / 1000:.1f}km ({total_dist:,}m)"
                        else:
                            dist_text = f"{total_dist}m"

                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("총 거리", dist_text)
                        m2.metric("소요 시간", time_text)
                        m3.metric("환승 횟수", f"{transfer_cnt}회")
                        m4.metric("카드 요금", f"{total_fee:,}원" if isinstance(total_fee, (int, float)) else f"{total_fee}원")

                        if transfer_stations:
                            st.info(f"**환승역:** {' → '.join(transfer_stations)}")

                    with st.expander("상세 응답 데이터 보기"):
                        st.json(body)

            except Exception as e:
                st.error(f"오류가 발생했습니다: {e}")

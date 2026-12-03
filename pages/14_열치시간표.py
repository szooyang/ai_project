import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from urllib.parse import unquote

st.set_page_config(page_title="지하철 시간표 및 경로 찾기", layout="wide")

# API 엔드포인트 설정
SCHEDULE_URL = "https://apis.data.go.kr/B553766/schedule/getTrainSch"
ROUTE_URL = "https://apis.data.go.kr/B553766/path2/getShtrmPath2"

WEEK_OPTIONS = {
    "평일": "평일",
    "주말(토요일)": "주말",
    "일요일/공휴일": "공휴일"
}

# 서울 지하철 1~9호선 역 목록
LINE_STATIONS = {
    "1호선": [
        "소요산", "동두천", "보산", "동두천중앙", "지행", "덕정", "덕계", "양주", "녹양", "가능",
        "의정부", "회룡", "망월사", "도봉산", "도봉", "방학", "창동", "녹천", "월계", "광운대",
        "석계", "신이문", "외대앞", "회기", "청량리", "제기동", "신설동", "동묘앞", "동대문",
        "종로5가", "종로3가", "종각", "시청", "서울역", "남영", "용산", "노량진", "대방", "신길",
        "영등포", "신도림", "구로", "구일", "개봉", "오류동", "온수", "역곡", "소사", "부천",
        "중동", "송내", "부개", "부평", "백운", "동암", "간석", "주안", "도화", "제물포",
        "도원", "동인천", "인천", "가산디지털단지", "독산", "금천구청", "광명", "석수", "관악",
        "안양", "명학", "금정", "군포", "당정", "의왕", "성균관대", "화서", "수원", "세류",
        "병점", "서동탄", "세마", "오산대", "오산", "진위", "송탄", "서정리", "평택지제", "평택",
        "성환", "직산", "두정", "천안", "봉명", "쌍용", "아산", "탕정", "배방", "온양온천", "신창"
    ],
    "2호선": [
        "시청", "을지로입구", "을지로3가", "을지로4가", "동대문역사문화공원", "신당", "상왕십리",
        "왕십리", "한양대", "뚝섬", "성수", "건대입구", "구의", "강변", "잠실나루", "잠실",
        "잠실새내", "종합운동장", "삼성", "선릉", "역삼", "강남", "교대", "서초", "방배",
        "사당", "낙성대", "서울대입구", "봉천", "신림", "신대방", "구로디지털단지", "대림",
        "신도림", "문래", "영등포구청", "당산", "합정", "홍대입구", "신촌", "이대", "아현", "충정로",
        "용답", "신답", "용두", "신설동", "도림천", "양천구청", "신정네거리", "까치산"
    ],
    "3호선": [
        "대화", "주엽", "정발산", "마두", "백석", "대곡", "화정", "원당", "원흥", "삼송",
        "지축", "구파발", "연신내", "불광", "녹번", "홍제", "무악재", "독립문", "경복궁",
        "안국", "종로3가", "을지로3가", "충무로", "동대입구", "약수", "금호", "옥수", "압구정",
        "신사", "잠원", "고속터미널", "교대", "남부터미널", "양재", "매봉", "도곡", "대치",
        "학여울", "대청", "일원", "수서", "가락시장", "경찰병원", "오금"
    ],
    "4호선": [
        "진접", "오남", "별내별가람", "불암산", "상계", "노원", "창동", "쌍문", "수유", "미아",
        "미아사거리", "길음", "성신여대입구", "한성대입구", "혜화", "동대문", "동대문역사문화공원",
        "충무로", "명동", "회현", "서울역", "숙대입구", "삼각지", "신용산", "이촌", "동작",
        "총신대입구(이수)", "사당", "남태령", "선바위", "경마공원", "대공원", "과천", "정부과천청사",
        "인덕원", "평촌", "범계", "금정", "산본", "수리산", "대야미", "반월", "상록수", "한대앞",
        "중앙", "고잔", "초지", "안산", "신길온천", "정왕", "오이도"
    ],
    "5호선": [
        "방화", "개화산", "김포공항", "송정", "마곡", "발산", "우장산", "화곡", "까치산", "신정",
        "목동", "오목교", "양평", "영등포구청", "영등포시장", "신길", "여의도", "여의나루", "마포",
        "공덕", "애오개", "충정로", "서대문", "광화문", "종로3가", "을지로4가", "동대문역사문화공원",
        "청구", "신금호", "행당", "왕십리", "마장", "답십리", "장한평", "군자", "아차산", "광나루",
        "천호", "강동", "길동", "굽은다리", "명일", "고덕", "상일동", "강일", "미사", "하남풍산",
        "하남시청", "하남검단산", "둔촌동", "올림픽공원", "방이", "오금", "개롱", "거여", "마천"
    ],
    "6호선": [
        "응암", "역촌", "불광", "독바위", "연신내", "구산", "새절", "증산", "디지털미디어시티",
        "월드컵경기장", "마포구청", "망원", "합정", "상수", "광흥창", "대흥", "공덕", "효창공원앞",
        "삼각지", "녹사평", "이태원", "한강진", "버티고개", "약수", "청구", "신당", "동묘앞",
        "창신", "보문", "안암", "고려대", "월곡", "상월곡", "돌곶이", "석계", "태릉입구",
        "화랑대", "봉화산", "신내"
    ],
    "7호선": [
        "장암", "도봉산", "수락산", "마들", "노원", "중계", "하계", "공릉", "태릉입구", "먹골",
        "중화", "상봉", "면목", "사가정", "용마산", "중곡", "군자", "어린이대공원", "건대입구",
        "자양", "청담", "강남구청", "학동", "논현", "반포", "고속터미널", "내방", "이수",
        "남성", "숭실대입구", "상도", "장승배기", "신대방삼거리", "보라매", "신풍", "대림",
        "남구로", "가산디지털단지", "철산", "광명사거리", "천왕", "온수", "까치울", "부천종합운동장",
        "춘의", "신중동", "부천시청", "상동", "삼산체육관", "굴포천", "부평구청", "산곡", "석남"
    ],
    "8호선": [
        "별내", "다산", "동구릉", "구리", "장자호수공원", "암사역사공원", "암사", "천호", "강동구청",
        "몽촌토성", "잠실", "석촌", "송파", "가락시장", "문정", "장지", "복정", "남위례",
        "산성", "남한산성입구", "단대오거리", "신흥", "수진", "모란"
    ],
    "9호선": [
        "개화", "김포공항", "공항시장", "신방화", "마곡나루", "양천향교", "가양", "증미", "등촌",
        "염창", "신목동", "선유도", "당산", "국회의사당", "여의도", "샛강", "노량진", "노들",
        "흑석", "동작", "구반포", "신반포", "고속터미널", "사평", "신논현", "언주", "선정릉",
        "삼성중앙", "봉은사", "종합운동장", "삼전", "석촌고분", "석촌", "송파나루", "한성백제",
        "올림픽공원", "둔촌오륜", "중앙보훈병원"
    ]
}

# Secrets에서 인증키 불러오기
subway_key = st.secrets.get("seoul_subway", "")
route_key = st.secrets.get("seoul_route", "")


def clean_station_name(name):
    name = name.strip()
    # '서울역'은 그대로 두고, 그 외 '~역'으로 끝나면 '역' 제거 (예: 강남역 -> 강남)
    if name != "서울역" and name.endswith("역"):
        return name[:-1]
    return name


def fetch_timetable(line_nm, station_nm, wknd_se, upbdnb_se, service_key):
    params = {
        "serviceKey": unquote(service_key),
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "tmprTmtblYn": "N",
        "lineNm": line_nm,
        "stnNm": clean_station_name(station_nm),
        "wkndSe": wknd_se,
        "upbdnbSe": upbdnb_se,
    }
    res = requests.get(SCHEDULE_URL, params=params, timeout=10)
    if not res.ok:
        safe_text = res.text.replace(service_key, "***").replace(unquote(service_key), "***")
        raise Exception(f"HTTP {res.status_code} 오류 | 서버 응답: {safe_text}")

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
        time_val = (
            item.get("trainDptreTm")
            or item.get("trainArvlTm")
            or item.get("dptreTm")
            or item.get("arvlTm")
            or ""
        )
        if not time_val:
            continue

        time_str = str(time_val).strip()
        if len(time_str) == 6 and time_str.isdigit():
            time_str = f"{time_str[:2]}:{time_str[2:4]}:{time_str[4:6]}"
        elif len(time_str) == 4 and time_str.isdigit():
            time_str = f"{time_str[:2]}:{time_str[2:4]}"

        rows.append({
            "시간": time_str,
            "열차번호": item.get("trainno") or item.get("lnkgTrainno") or item.get("trainNo") or "-",
            "출발역": item.get("dptreStnNm") or item.get("orgnStnNm") or "-",
            "도착역": item.get("arvlStnNm") or item.get("destStnNm") or "-",
            "호선": item.get("lineNm") or "-",
            "방향": item.get("upbdnbSe") or "-",
        })

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(by="시간").reset_index(drop=True)
    return df


def route_request(origin, destination, route_dt, route_type, service_key):
    params = {
        "serviceKey": unquote(service_key),
        "dataType": "JSON",
        "dptreStn": clean_station_name(origin),
        "arvlStn": clean_station_name(destination),
        "searchDt": route_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "searchType": route_type,
    }
    res = requests.get(ROUTE_URL, params=params, timeout=10)
    if not res.ok:
        safe_text = res.text.replace(service_key, "***").replace(unquote(service_key), "***")
        raise Exception(f"HTTP {res.status_code} 오류 | 서버 응답: {safe_text}")

    return res.json()


def show_route_result(label, result):
    body = result.get("response", {}).get("body", {})
    if not body:
        st.warning("경로 데이터를 찾을 수 없습니다.")
        st.json(result)
        return

    target = body
    if isinstance(body.get("paths"), list) and body["paths"]:
        target = body["paths"][0]
    elif isinstance(body.get("items"), dict) and body["items"].get("item"):
        items = body["items"]["item"]
        target = items[0] if isinstance(items, list) else items

    total_time = target.get("totalreqHr") or target.get("totalTime") or target.get("reqHr")
    total_dist = target.get("totalDstc") or target.get("totalDistance") or target.get("dstc")
    transfer_cnt = target.get("trsitNmtm") or target.get("transferCount") or target.get("trsitCnt")

    if total_time is not None:
        st.metric("소요 시간", f"{total_time}분" if str(total_time).isdigit() else str(total_time))
    if total_dist is not None:
        st.write(f"**총 거리:** {total_dist}m")
    if transfer_cnt is not None:
        st.write(f"**환승 횟수:** {transfer_cnt}회")

    with st.expander("상세 경로 원본 데이터 보기"):
        st.json(target)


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
            list(LINE_STATIONS.keys()),
            key="timetable_line"
        )
        station_list = LINE_STATIONS.get(selected_line, [])
        selected_station = st.selectbox(
            "역 선택",
            station_list,
            key="timetable_station"
        )

    with col2:
        selected_week_label = st.selectbox("요일 구분", list(WEEK_OPTIONS.keys()), key="timetable_week")
        dir_options = ["내선", "외선", "상행", "하행"] if selected_line == "2호선" else ["상행", "하행", "내선", "외선"]
        selected_direction = st.selectbox("상/하행 구분", dir_options, key="timetable_dir")

    if st.button("시간표 조회하기", type="primary", key="search_timetable"):
        if not subway_key:
            st.error("seoul_subway 인증키를 Streamlit Secrets에 등록하세요.")
        elif not selected_station:
            st.warning("역을 선택해 주세요.")
        else:
            with st.spinner(f"{selected_line} {selected_station} 시간표 데이터를 불러오는 중..."):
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
                except Exception as e:
                    st.error(f"시간표 조회 중 오류가 발생했습니다: {e}")

    with st.expander("시간표 API 설정 확인"):
        st.code(SCHEDULE_URL)
        st.write("필수 요청 항목: tmprTmtblYn=N, upbdnbSe, wkndSe, lineNm, stnNm")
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
        selected_date = st.date_input("출발 날짜", value=datetime(2025, 6, 5).date(), key="route_date")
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

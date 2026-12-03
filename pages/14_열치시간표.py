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

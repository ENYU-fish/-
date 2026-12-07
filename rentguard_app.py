import streamlit as st

# ==========================================
# 0. 各區獨立套房參考平均租金（台灣常見行情）
# ==========================================
REGION_AVG_RENT = {
    "北部": {"avg": 12500, "range": "NT$10,000 ～ NT$15,000", "cities": "雙北、桃園、新竹"},
    "中部": {"avg": 8500, "range": "NT$7,500 ～ NT$10,000", "cities": "台中、彰化、南投"},
    "南部": {"avg": 7500, "range": "NT$6,500 ～ NT$9,000", "cities": "台南、高雄、屏東"},
}

# ==========================================
# 1. 函式：計算每月真實花費 + 避雷檢查 + 評分
# ==========================================
def check_rental(
    region, rent, mgmt_fee, water_fee, elec_rate,
    subsidy, pet, tenant_type, smoking, desc,
    budget, need_subsidy, has_pet, prefer_student, need_no_smoking
):
    # 假設一般套房一個月吹冷氣約用 200 度電
    elec_fee = round(elec_rate * 200)
    total_cost = rent + mgmt_fee + water_fee + elec_fee

    warnings = []  # 收集缺點與雷點
    pros = []      # 收集優點
    questions = [
        "請問租約是否使用內政部住宅租賃定型化契約？押金為幾個月？",
        "請問除了租金與水電之外，還有沒有網路、第四台或垃圾代收等其他雜費？",
        "請問冷氣、熱水器、洗衣機如果自然故障，修繕費用由誰負擔？",
    ]

    # 檢查 1：是否超出預算 & 與地區平均租金比較
    if total_cost > budget:
        warnings.append(f"真實月花費 NT${total_cost:,} 超出預算上限 NT${budget:,}（超支 NT${total_cost - budget:,}）")
    else:
        pros.append(f"含水電管理費後每月約 NT${total_cost:,}，符合你的預算上限")

    region_avg = REGION_AVG_RENT[region]["avg"]
    if rent > region_avg:
        warnings.append(f"表定月租 NT${rent:,} 高於{region}套房平均行情（約 NT${region_avg:,}，貴了 NT${rent - region_avg:,}）")
    else:
        pros.append(f"表定月租 NT${rent:,} 符合{region}套房平均行情（約 NT${region_avg:,}）")

    # 檢查 2：電費是否太貴
    if elec_rate > 5.0:
        warnings.append(f"電費一度 {elec_rate} 元偏高（建議 5 元以下或台電計費）")
    elif elec_rate <= 4.0:
        pros.append(f"電費一度 {elec_rate} 元相當合理（接近台電計費）")

    # 檢查 3：租屋補助與寵物條件
    if need_subsidy:
        if subsidy == "不可":
            warnings.append("你需要租屋補助，但這間標示「不可申請租補」")
        elif subsidy == "未知":
            warnings.append("未標示能否申請租屋補助，看房前需確認")
            questions.append("請問這間房子可以正常申請政府租金補貼嗎？")
        else:
            pros.append("可申請政府租屋補助，能減輕租金負擔")

    if has_pet:
        if pet == "不可":
            warnings.append("你有養寵物，但這間標示「不可養寵物」")
        elif pet == "未知":
            warnings.append("未標示能否養寵物，建議先詢問房東")
            questions.append("請問可以養小型安靜的寵物嗎？需要另外簽寵物條款嗎？")
        else:
            pros.append("可養寵物，對飼主較友善")

    # 檢查 4：房客學生為主 & 禁菸
    if prefer_student:
        if tenant_type == "學生為主":
            pros.append("房客以學生為主，出入較單純")
        elif tenant_type == "一般住戶":
            warnings.append("你希望房客以學生為主，但此物件為一般混合住戶")
        else:
            warnings.append("未標示房客組成，建議看房時詢問房東")
            questions.append("請問這棟目前其他房客大多是學生還是上班族？出入單純嗎？")

    if need_no_smoking:
        if smoking == "禁菸":
            pros.append("物件明文規定禁菸，較不用擔心二手菸問題")
        elif smoking == "可抽菸":
            warnings.append("你需要禁菸環境，但此物件標示「可抽菸」")
        else:
            warnings.append("未標示是否禁菸，看房時建議留意走廊與室內有無菸味")
            questions.append("請問這棟大樓或套房有規定全面禁菸嗎？")

    # 檢查 5：文案常見需留意關鍵字
    bad_words = ["頂加", "頂樓加蓋", "無對外窗", "地下室", "輕隔間", "木板隔間", "禁租補", "不能報稅", "無電梯"]
    for word in bad_words:
        if word in desc:
            warnings.append(f"需留意條件：「{word}」")

    # 計算綜合評分（滿分 10 分，基礎分 8 分，依雷點扣分、優點加分）
    score = 8 - len(warnings) * 2 + (1 if len(pros) >= 2 else 0)
    score = max(1, min(10, score))

    return elec_fee, total_cost, warnings, pros, questions, score


# ==========================================
# 2. 網頁介面（Streamlit）
# ==========================================
st.set_page_config(page_title="台灣租屋條件比對與避雷助理")
st.title("台灣租屋條件比對與避雷助理")
st.write("輸入租金、水電與租屋網描述，自動算出每個月真實花費、比對各地區平均行情，並整理看房必問清單。")

# --- 左側邊欄：個人條件 ---
with st.sidebar:
    st.header("我的租屋條件")
    budget = st.number_input("每月總預算上限（NT$）", min_value=3000, max_value=50000, value=10000, step=500)
    need_subsidy = st.checkbox("需要申請租屋補助", value=True)
    has_pet = st.checkbox("有養寵物需求", value=False)
    prefer_student = st.checkbox("學生宿舍", value=False)
    need_no_smoking = st.checkbox("禁菸", value=False)

# --- 快速載入範例（上台 Demo 用） ---
mode = st.selectbox(
    "選擇輸入方式",
    ["手動輸入", "範例 1(GOOD)", "範例 2(BAD)"],
)

if mode == "範例 1(GOOD)":
    d_region, d_rent, d_mgmt, d_water, d_elec = 2, 7100, 100, 200, 3.5
    d_sub, d_pet, d_tenant, d_smoke = 0, 0, 0, 0
    d_desc = "近捷運步行 6 分鐘，電梯大樓有獨立陽台與洗衣機，台電計費，房東合法報稅可申請租屋補助，全棟禁菸、房客以學生為主，可養安靜小寵。"
elif mode == "範例 2(BAD)":
    d_region, d_rent, d_mgmt, d_water, d_elec = 0, 9800, 800, 300, 6.5
    d_sub, d_pet, d_tenant, d_smoke = 1, 1, 1, 0
    d_desc = "公寓 6 樓頂加無電梯，木板隔間、無對外窗有抽風機。電費全年一度 6.5 元，不能報稅、禁租補，禁菸禁寵。"
else:
    d_region, d_rent, d_mgmt, d_water, d_elec = 2, 9000, 0, 100, 5.0
    d_sub, d_pet, d_tenant, d_smoke = 2, 2, 2, 2
    d_desc = ""

# --- 表單輸入區 ---
region = st.selectbox("所在地區", ["北部", "中部", "南部"], index=d_region, key=f"region_{mode}")

# 即時顯示所選地區的平均租金行情
reg_info = REGION_AVG_RENT[region]
st.info(
    f"**{region}（{reg_info['cities']}）** 獨立套房平均月租約 **NT${reg_info['avg']:,}**（常見區間：{reg_info['range']}）"
)

col1, col2, col3, col4 = st.columns(4)
with col1:
    rent = st.number_input("表定月租", min_value=0, value=d_rent, step=500, key=f"rent_{mode}")
with col2:
    mgmt_fee = st.number_input("管理費", min_value=0, value=d_mgmt, step=100, key=f"mgmt_{mode}")
with col3:
    water_fee = st.number_input("水費", min_value=0, value=d_water, step=50, key=f"water_{mode}")
with col4:
    elec_rate = st.number_input("電費(元/度)", min_value=1.0, max_value=10.0, value=d_elec, step=0.5, key=f"elec_{mode}")

col5, col6, col7, col8 = st.columns(4)
with col5:
    subsidy = st.selectbox("可否申請租補", ["可", "不可", "未知"], index=d_sub, key=f"sub_{mode}")
with col6:
    pet = st.selectbox("可否養寵物", ["可", "不可", "未知"], index=d_pet, key=f"pet_{mode}")
with col7:
    tenant_type = st.selectbox("房客組成", ["學生為主", "一般住戶", "未知"], index=d_tenant, key=f"tenant_{mode}")
with col8:
    smoking = st.selectbox("是否禁菸", ["禁菸", "可抽菸", "未知"], index=d_smoke, key=f"smoke_{mode}")

desc = st.text_area("房屋介紹(選填)", value=d_desc, height=120, key=f"desc_{mode}")

# --- 按下按鈕開始分析 ---
if st.button("開始分析", type="primary", use_container_width=True):
    elec_fee, total_cost, warnings, pros, questions, score = check_rental(
        region, rent, mgmt_fee, water_fee, elec_rate,
        subsidy, pet, tenant_type, smoking, desc,
        budget, need_subsidy, has_pet, prefer_student, need_no_smoking
    )

    # 1. 顯示費用與評分
    st.subheader("分析總覽")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("表定月租", f"NT${rent:,}")
    m2.metric(f"{region}平均月租", f"NT${reg_info['avg']:,}")
    m3.metric("預估真實月花費", f"NT${total_cost:,}", delta=f"含預估電費 NT${elec_fee}")
    m4.metric("綜合評分", f"{score} / 10 分")

    # 2. 顯示雷點
    st.subheader("需要注意的缺點或雷點")
    if warnings:
        for w in warnings:
            st.warning(w)
    else:
        st.success("初步檢查沒有發現明顯雷點。")

    # 3. 顯示優點
    st.subheader("物件優點")
    if pros:
        for p in pros:
            st.info(p)
    else:
        st.write("暫無特別突出的條件優點，建議現場看屋評估。")

    # 4. 顯示看房必問清單
    st.subheader("看房必問房東清單")
    for i, q in enumerate(questions, start=1):
        st.write(f"{i}. {q}")